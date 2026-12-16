"""tools/css_dedupe.py — 죽은 CSS 선언 제거 (v143)

game.html 에 55개 버전에 걸쳐 오버라이드가 누적됐다(규칙 1,370개 · !important 562개).
같은 선택자가 최대 6번 재정의되며, 앞선 선언 상당수는 **뒤에 완전히 덮여 죽어 있다.**

이 도구는 **증명 가능한 범위에서만** 제거한다.

  제거 조건 (전부 만족할 때만)
    · 같은 @media 컨텍스트
    · 선택자 문자열이 **완전히 동일**  → 특이도(specificity)가 같으므로 뒤가 무조건 이긴다
    · 같은 property
    · 뒤 선언의 중요도가 앞 선언 이상 (!important 없음→없음 / 없음→있음 / 있음→있음)

  이 조건에서 앞 선언은 브라우저가 절대 채택하지 않는다. 제거해도 렌더 결과가 바뀌지 않는다.
  선택자 문자열이 다르면(특이도가 다를 수 있으므로) 손대지 않는다.

검증: 제거 전후의 '유효 선언 맵'(컨텍스트+선택자+속성 → 최종 값)이 완전히 같아야 한다.

사용: python3 tools/css_dedupe.py [--apply]
"""
import re, sys, os, json, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'game.html')


def extract_css(html):
    i = html.index('<style>')
    j = html.rindex('</style>')
    return html[:i + len('<style>')], html[i + len('<style>'):j], html[j:]


def tokenize(css):
    """CSS 를 [(kind, text, ctx)] 로 자른다.
       kind: 'rule' | 'at' | 'comment' | 'ws'
       ctx : @media 중첩 경로 (최상위는 '')"""
    out, i, n = [], 0, len(css)
    ctx = []
    while i < n:
        # 주석
        if css.startswith('/*', i):
            k = css.find('*/', i + 2)
            k = n if k < 0 else k + 2
            out.append(('comment', css[i:k], '|'.join(ctx)))
            i = k
            continue
        # 공백
        m = re.match(r'\s+', css[i:])
        if m:
            out.append(('ws', m.group(0), '|'.join(ctx)))
            i += m.end()
            continue
        # 블록 닫기 (@media 종료)
        if css[i] == '}':
            if ctx:
                ctx.pop()
            out.append(('close', '}', '|'.join(ctx)))
            i += 1
            continue
        # 셀렉터/at-rule 프렐류드
        b = css.find('{', i)
        if b < 0:
            out.append(('ws', css[i:], '|'.join(ctx)))
            break
        prelude = css[i:b].strip()
        # 중첩을 여는 at-rule (@media / @supports)
        if re.match(r'@(media|supports)\b', prelude):
            ctx.append(re.sub(r'\s+', ' ', prelude))
            out.append(('open', prelude, '|'.join(ctx)))
            i = b + 1
            continue
        # 그 외 at-rule(@keyframes/@font-face)은 통째로 보존
        if prelude.startswith('@'):
            depth, k = 0, b
            while k < n:
                if css[k] == '{':
                    depth += 1
                elif css[k] == '}':
                    depth -= 1
                    if depth == 0:
                        break
                k += 1
            out.append(('at', css[i:k + 1], '|'.join(ctx)))
            i = k + 1
            continue
        # 일반 규칙
        e = css.find('}', b)
        e = n if e < 0 else e
        body = css[b + 1:e]
        out.append(('rule', (prelude, body), '|'.join(ctx)))
        i = e + 1
    return out


DECL_RE = re.compile(r'([-\w]+)\s*:\s*([^;]+?)\s*(!important)?\s*(?:;|$)')
COMMENT_RE = re.compile(r'/\*.*?\*/', re.S)


def mask_comments(body):
    """선언 사이에 낀 주석을 같은 길이의 공백으로 바꾼다.
       [v143 결함] 주석을 처리하지 않아 `/* ... position:fixed ... */` 안의 텍스트를
       선언으로 오인했고, 그 결과 실제 `padding` 선언이 유실됐다.
       위치(오프셋)를 보존해야 원본 문자열 수술이 가능하므로 길이를 유지한다."""
    return COMMENT_RE.sub(lambda m: ' ' * len(m.group(0)), body)


def parse_decls(body):
    """선언 목록 [(prop, value, important, start, end)] — 오프셋 포함"""
    masked = mask_comments(body)
    out = []
    for m in DECL_RE.finditer(masked):
        prop = m.group(1).strip().lower()
        val = m.group(2).strip()
        imp = bool(m.group(3))
        out.append((prop, val, imp, m.start(), m.end()))
    return out


def effective_map(tokens):
    """유효 선언 맵: (ctx, selector, prop) → (value, important). 뒤가 이긴다."""
    eff = {}
    for kind, text, ctx in tokens:
        if kind != 'rule':
            continue
        sel, body = text
        key_sel = re.sub(r'\s+', ' ', sel.strip())
        for prop, val, imp, _s, _e in parse_decls(body):
            k = (ctx, key_sel, prop)
            prev = eff.get(k)
            if prev is None or imp or not prev[1]:
                eff[k] = (val, imp)
    return eff


def dedupe(tokens):
    """뒤에 완전히 덮이는 선언을 제거한다."""
    # 1) 각 (ctx, sel, prop) 의 마지막 등장 인덱스와 중요도를 구한다
    last = {}
    for idx, (kind, text, ctx) in enumerate(tokens):
        if kind != 'rule':
            continue
        sel, body = text
        key_sel = re.sub(r'\s+', ' ', sel.strip())
        for prop, val, imp, _s, _e in parse_decls(body):
            last[(ctx, key_sel, prop)] = (idx, imp)

    removed = 0
    emptied = 0
    new_tokens = []
    for idx, (kind, text, ctx) in enumerate(tokens):
        if kind != 'rule':
            new_tokens.append((kind, text, ctx))
            continue
        sel, body = text
        key_sel = re.sub(r'\s+', ' ', sel.strip())
        decls = parse_decls(body)
        cuts = []
        alive = 0
        for prop, val, imp, s0, e0 in decls:
            li, limp = last[(ctx, key_sel, prop)]
            # 뒤에 같은 선택자·속성이 있고, 뒤의 중요도가 이상이면 이 선언은 죽었다
            if li > idx and (limp or not imp):
                cuts.append((s0, e0)); removed += 1
            else:
                alive += 1
        if alive == 0 and decls:
            emptied += 1
            continue  # 규칙 전체 제거
        # 원본 body 에서 죽은 구간만 제거 (주석·줄바꿈·서식은 그대로 남는다)
        newbody = body
        for s0, e0 in sorted(cuts, reverse=True):
            newbody = newbody[:s0] + newbody[e0:]
        new_tokens.append(('rule', (sel, newbody), ctx))
    return new_tokens, removed, emptied


def render(tokens):
    out = []
    for kind, text, ctx in tokens:
        if kind == 'rule':
            sel, body = text
            out.append(f'{sel.strip()}{{{body}}}\n')
        elif kind == 'open':
            out.append(f'{text.strip()}{{\n')
        elif kind == 'close':
            out.append('}\n')
        elif kind == 'at':
            out.append(text + '\n')
        elif kind == 'comment':
            out.append(text + '\n')
        # ws 는 재생성하므로 버린다
    return ''.join(out)


def main():
    html = open(HTML, encoding='utf-8').read()
    head, css, tail = extract_css(html)
    tokens = tokenize(css)

    before_eff = effective_map(tokens)
    new_tokens, removed, emptied = dedupe(tokens)
    after_eff = effective_map(new_tokens)

    # ── 정합성 증명 ──
    diff = []
    for k in set(before_eff) | set(after_eff):
        if before_eff.get(k) != after_eff.get(k):
            diff.append((k, before_eff.get(k), after_eff.get(k)))

    n_rules_before = sum(1 for t in tokens if t[0] == 'rule')
    n_rules_after = sum(1 for t in new_tokens if t[0] == 'rule')
    n_decl_before = len(before_eff)

    print(f'규칙       {n_rules_before} → {n_rules_after}  (빈 규칙 {emptied}개 제거)')
    print(f'죽은 선언  {removed}개 제거')
    print(f'유효 선언  {n_decl_before}개')
    print(f'유효 선언 맵 차이: {len(diff)}건  {"✅ 렌더 결과 동일" if not diff else "★ 불일치"}')
    if diff:
        for d in diff[:10]:
            print('   ', d)
        sys.exit(1)

    if '--apply' in sys.argv:
        newcss = render(new_tokens)
        open(HTML, 'w', encoding='utf-8').write(head + '\n' + newcss + tail)
        print(f'\ngame.html 갱신: CSS {len(css)} → {len(newcss)} 바이트 '
              f'({(1-len(newcss)/len(css))*100:.1f}% 감소)')
    else:
        print('\n(--apply 를 주면 실제로 반영한다)')


if __name__ == '__main__':
    main()

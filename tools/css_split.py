"""tools/css_split.py — game.html 의 CSS 를 styles/ 로 분리 (v143)

CSS 3,000줄이 game.html 한 파일에 들어 있어 "어디를 고쳐야 하는지" 찾기 어렵다.
파일을 나누되 **순서는 절대 바꾸지 않는다**(55개 버전 오버라이드가 순서에 의존한다).

  · 최상위 섹션 주석(`/* ══════ ... ══════ */` 또는 `/* ===== ... ===== */`)을 경계로 자른다
  · 조각 수가 너무 많으면 인접한 것을 묶어 8~12개로 만든다
  · **연결하면 원본과 바이트 단위로 동일**해야 한다(검증 실패 시 중단)
  · game.html 은 `<link rel="stylesheet">` 로 바꾸고, merge.py 가 다시 인라인한다

사용: python3 tools/css_split.py [--apply]
"""
import re, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, 'game.html')
OUT = os.path.join(ROOT, 'styles')
TARGET_FILES = 10

SECTION_RE = re.compile(r'/\*\s*(?:[═=─-]{4,}|\*+)?\s*([^\n*]{2,60}?)\s*(?:[═=─-]{4,}|\*+)?\s*\*/')


def slug(title, idx):
    t = title.strip()
    t = re.sub(r'^v\d+\s*[:：]?\s*', '', t)
    t = re.sub(r'[^\w가-힣 .-]', '', t)
    t = re.sub(r'\s+', '-', t.strip())[:34]
    return f'{idx:02d}-{t or "part"}.css'


def main():
    html = open(HTML, encoding='utf-8').read()
    i = html.index('<style>')
    j = html.rindex('</style>')
    head, css, tail = html[:i], html[i + len('<style>'):j], html[j + len('</style>'):]

    # 최상위(중괄호 깊이 0)에 있는 섹션 주석 위치만 경계로 삼는다
    bounds = []
    depth = 0
    k = 0
    n = len(css)
    while k < n:
        if css.startswith('/*', k):
            e = css.find('*/', k + 2)
            e = n if e < 0 else e + 2
            if depth == 0:
                m = SECTION_RE.match(css[k:e])
                title = m.group(1) if m else ''
                if len(css[k:e]) > 14 and title:
                    bounds.append((k, title))
            k = e
            continue
        if css[k] == '{':
            depth += 1
        elif css[k] == '}':
            depth -= 1
        k += 1

    if not bounds:
        print('섹션 주석을 찾지 못했다. 중단.')
        sys.exit(1)

    # 조각으로 자르고, 목표 개수에 맞춰 인접 병합
    cuts = [b[0] for b in bounds]
    if cuts[0] != 0:
        cuts.insert(0, 0)
        bounds.insert(0, (0, '기본'))
    pieces = []
    for idx, start in enumerate(cuts):
        end = cuts[idx + 1] if idx + 1 < len(cuts) else len(css)
        pieces.append((bounds[idx][1], css[start:end]))

    # 큰 조각 위주로 남기고 작은 것은 앞 조각에 붙인다
    merged = []
    per = max(1, len(pieces) // TARGET_FILES)
    buf_title, buf = None, ''
    for t, body in pieces:
        if buf_title is None:
            buf_title = t
        buf += body
        if len(buf) >= len(css) / TARGET_FILES:
            merged.append((buf_title, buf))
            buf_title, buf = None, ''
    if buf:
        if merged:
            merged[-1] = (merged[-1][0], merged[-1][1] + buf)
        else:
            merged.append((buf_title or '기타', buf))

    names = [slug(t, i + 1) for i, (t, _) in enumerate(merged)]

    # ── 검증: 연결하면 원본과 바이트 동일 ──
    joined = ''.join(b for _, b in merged)
    if joined != css:
        print(f'★ 연결 결과가 원본과 다르다 ({len(joined)} vs {len(css)}). 중단.')
        sys.exit(1)
    print(f'조각 {len(pieces)}개 → 파일 {len(merged)}개 · 연결 검증 ✅ 바이트 동일')
    for nm, (t, b) in zip(names, merged):
        print(f'   {nm:<44}{len(b):>8} 바이트   ({t[:30]})')

    if '--apply' not in sys.argv:
        print('\n(--apply 를 주면 실제로 분리한다)')
        return

    os.makedirs(OUT, exist_ok=True)
    for nm, (t, b) in zip(names, merged):
        open(os.path.join(OUT, nm), 'w', encoding='utf-8').write(b)
    links = '\n'.join(f'<link rel="stylesheet" href="styles/{nm}">' for nm in names)
    open(HTML, 'w', encoding='utf-8').write(head + links + tail)
    print(f'\nstyles/ 에 {len(names)}개 파일 생성 · game.html 은 <link> 로 교체')


if __name__ == '__main__':
    main()

"""v246 [사용자 지시 38차] embed/mlbpark-preview.html 의 판 선택 목록(c9-versions)을 납품 폴더에서 굽고 · 점검한다.

  굽기:  python tools/preview_versions.py bake  <preview.html> <release_dir> [--default vNNN --pin-old] [--min NNN]
  점검:  python tools/preview_versions.py check <preview.html> <release_dir>

목록 = release_dir 의 callup-nine-vNNN.html(이름 꼴 ^callup-nine-v([1-9]\\d*)\\.html$) 중 앞 512KB 안 <title> 이 '콜업나인 vNNN' 인 것(새 판이 위).
  · 저장 형식 하한(--min, 기본 239): 그보다 옛 판은 같은 저장 공간(localStorage)에 랭크 장부 없는 옛 형식으로 덮어써 새 판 기록을 지운다 — 목록에서 뺀다.
  · 기본 판 = 가장 새 판. 일부러 옛 판을 기본으로 둘 때만 --default vNNN --pin-old(목록에 "pinned": true 가 남는다).
  · 이름은 맞는데 제목이 안 맞는 판이 있으면 굽지 않는다(--allow-bad 로만 건너뜀).
미리보기 문서 안 <script type="application/json" id="c9-versions"> 의 내용과 iframe#game 의 기본 src 만 바꾼다 — 나머지 바이트(줄끝 포함)는 그대로.
점검: 목록의 파일이 모두 있고 제목이 맞는지 · 판이 겹치지 않는지 · 새 판 순인지 · 하한 이상인지 · 기본 판이 가장 새 판(또는 pinned)이고 iframe 기본 src 와 같은지 ·
      납품 폴더의 하한 이상 판이 하나도 빠지지 않았는지 · 이름은 맞는데 제목이 안 맞는 판이 없는지.
"""
import json
import re
import sys
from pathlib import Path

NAME = re.compile(r'^callup-nine-v([1-9]\d*)\.html$')
TITLE = re.compile(rb'<title>([^<]*)</title>')
BLOCK = re.compile(r'(<script type="application/json" id="c9-versions">)(.*?)(</script>)', re.S)
SRC = re.compile(r'(<iframe id="game" src=")([^"]*)(")')
MIN_SAVE_COMPAT = 239   # v239 부터 저장에 랭크 장부(rank)가 있다 — 그 전 판이 저장하면 장부가 지워진다
# 최근 판 한 줄 설명(사용자에게 보이는 글 — 한국어). 없는 판은 번호만.
NOTES = {
    246: '38차 · HUD 4차(연출 · 작전창 · 사기 판)',
    245: '37차 · HUD 3차(중계 화면 점수판)',
    244: '2차 + 번트 · 귀루',
    243: '1차 · 인계 패키지',
    242: '12/09 AI 시안 3단계',
    241: '신규 맵 확정',
    240: '눌린 네 맵 원본 비율',
    239: '랭크',
}


def title_of(p):
    with open(p, 'rb') as f:
        head = f.read(524288)
    m = TITLE.search(head)
    return m.group(1).decode('utf-8', 'replace').strip() if m else None


def scan(release, vmin=MIN_SAVE_COMPAT):
    """(목록, 제목 불일치, 하한 미만) — 목록은 새 판이 위."""
    out, bad, old = [], [], []
    for p in Path(release).iterdir():
        m = NAME.match(p.name)
        if not m or not p.is_file():
            continue
        n = int(m.group(1))
        t = title_of(p)
        if t != f'콜업나인 v{n}':
            bad.append((p.name, t))
            continue
        if n < vmin:
            old.append(p.name)
            continue
        out.append({'v': f'v{n}', 'file': p.name, 'note': NOTES.get(n, '')})
    out.sort(key=lambda e: -int(e['v'][1:]))
    return out, bad, old


def norm(v):
    v = str(v or '').strip().lower()
    if v and v[0] != 'v':
        v = 'v' + v
    return v if re.fullmatch(r'v[1-9]\d*', v) else ''


def read(preview):
    return Path(preview).read_bytes().decode('utf-8')   # 줄끝을 바꾸지 않는다


def bake(preview, release, default=None, pin=False, vmin=MIN_SAVE_COMPAT, allow_bad=False):
    s = read(preview)
    vers, bad, old = scan(release, vmin)
    for name, t in bad:
        print(f'[제목 불일치] {name}: {t!r}', file=sys.stderr)
    if bad and not allow_bad:
        sys.exit('이름은 판인데 제목이 안 맞는 파일이 있다 — 고치거나 --allow-bad 로 건너뛴다')
    if old:
        print(f'[저장 형식 하한 v{vmin} 미만 — 뺌] {len(old)}개: {", ".join(sorted(old))}', file=sys.stderr)
    if not vers:
        sys.exit('판이 하나도 없다')
    if default is None:
        default = vers[0]['v']
    if not any(e['v'] == default for e in vers):
        sys.exit(f'기본 판 {default} 파일이 {release} 에 없다(또는 하한 미만)')
    if default != vers[0]['v'] and not pin:
        sys.exit(f'기본 판 {default} 이(가) 가장 새 판 {vers[0]["v"]} 이 아니다 — 일부러면 --pin-old')
    bm = list(BLOCK.finditer(s))
    if len(bm) != 1 or len(SRC.findall(s)) != 1:
        sys.exit('미리보기 문서에서 c9-versions 블록 또는 iframe#game 을 하나로 찾지 못했다')
    nl = '\r\n' if bm[0].group(2).startswith('\r\n') else '\n'   # 블록 안 줄끝만 원래 꼴로
    head = {'schema': 'callup9.preview-versions/1', 'default': default, 'min': vmin}
    if default != vers[0]['v']:
        head['pinned'] = True
    rows = (',' + nl + ' ').join(json.dumps(e, ensure_ascii=False) for e in vers)   # 한 판 한 줄
    body = (nl + json.dumps(head, ensure_ascii=False)[:-1] + ', "versions": [' + nl + ' ' + rows + nl + ']}' + nl).replace('<', '\\u003c')
    s = s[:bm[0].start(2)] + body + s[bm[0].end(2):]
    dfile = next(e['file'] for e in vers if e['v'] == default)
    s = SRC.sub(lambda m: m.group(1) + dfile + m.group(3), s)
    Path(preview).write_bytes(s.encode('utf-8'))
    print(f'굽기 완료: {len(vers)}개 판 · 기본 {default} · 하한 v{vmin} · {preview}')


def check(preview, release):
    s = read(preview)
    errs = []
    m = BLOCK.findall(s)
    if len(m) != 1:
        print('FAIL: c9-versions 블록 수', len(m)); return 1
    try:
        data = json.loads(m[0][1])
    except ValueError as ex:
        print('FAIL: c9-versions JSON', ex); return 1
    vers = data.get('versions') or []
    vmin = int(data.get('min') or MIN_SAVE_COMPAT)
    if not vers:
        errs.append('목록이 비었다')
    if len({e['v'] for e in vers}) != len(vers) or len({e['file'] for e in vers}) != len(vers):
        errs.append('같은 판 · 같은 파일이 두 번 있다')
    names = {e['file'] for e in vers}
    for e in vers:
        p = Path(release) / e['file']
        mm = NAME.match(e['file'])
        if not mm or f'v{mm.group(1)}' != e['v']:
            errs.append(f'판 이름 ≠ 파일 이름: {e["v"]} / {e["file"]}')
        if int(e['v'][1:]) < vmin:
            errs.append(f'저장 형식 하한 v{vmin} 미만 판: {e["v"]}')
        if not p.is_file():
            errs.append(f'목록의 파일 없음: {e["file"]}')
        elif title_of(p) != f'콜업나인 {e["v"]}':
            errs.append(f'제목 불일치: {e["file"]} → {title_of(p)!r}')
    on_disk, bad, _old = scan(release, vmin)
    for e in on_disk:
        if e['file'] not in names:
            errs.append(f'목록에 빠진 판: {e["file"]}')
    for name, t in bad:
        errs.append(f'납품 폴더 판 제목 불일치: {name} → {t!r}')
    order = [int(e['v'][1:]) for e in vers]
    if order != sorted(order, reverse=True):
        errs.append('목록이 새 판 순이 아니다')
    d = data.get('default')
    dent = next((e for e in vers if e['v'] == d), None)
    if not dent:
        errs.append(f'기본 판 {d} 가 목록에 없다')
    elif vers and d != vers[0]['v'] and data.get('pinned') is not True:
        errs.append(f'기본 판 {d} ≠ 가장 새 판 {vers[0]["v"]}(일부러면 bake --pin-old)')
    src = SRC.findall(s)
    if len(src) != 1 or (dent and src[0][1] != dent['file']):
        errs.append(f'iframe 기본 src {src[0][1] if src else None} ≠ 기본 판 파일 {dent and dent["file"]}')
    for e in errs:
        print('FAIL:', e)
    print(f'{"PASS" if not errs else "FAIL"}: {len(vers)}개 판 · 기본 {d} · 하한 v{vmin}')
    return 1 if errs else 0


def _opt(a, k):
    if k not in a:
        return None
    i = a.index(k)
    if i + 1 >= len(a) or a[i + 1].startswith('--'):
        sys.exit(f'{k} 뒤에 값이 없다\n\n' + __doc__)
    return a[i + 1]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == 'bake':
        d = _opt(a, '--default')
        if d is not None and not norm(d):
            sys.exit(f'--default 값 {d!r} 이(가) 판 번호 꼴이 아니다(예: v246 또는 246)')
        mn = _opt(a, '--min')
        bake(a[1], a[2], norm(d) if d else None, '--pin-old' in a, int(mn) if mn else MIN_SAVE_COMPAT, '--allow-bad' in a)
    elif len(a) >= 3 and a[0] == 'check':
        sys.exit(check(a[1], a[2]))
    else:
        sys.exit(__doc__)

"""경기 UI 테마 빌더 — themes.json(가격 · 이름 · SKU 단일 기준)과 템플릿에서 게임 소스용 JS/CSS 를 만든다.
v263: `--sync <소스 루트>` 로 src/99-c9-themes.js · styles/99-c9-themes.css 를 다시 쓰고, 훅이 없으면 한 번만 넣는다.
      예) python -I tools/ui-themes/install.py --sync .   (그다음 npm run build)
원본 패키지의 v257 단일 파일 적용판(--input/--output)과 --export 는 그대로 둔다."""
import argparse
import base64
import difflib
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parent
V257 = '936b65325facdd9e712be4edaed9e541d4576a9dec120c749b8a6c3df75f38a7'
STATE, UI = '02-state.js', '03-ui.js'
GAME = 'game.html'
# (file, single anchor, insert before, insert after). Keep all original bytes intact.
HOOKS = (
 (STATE, 'Object.assign(G.player, d.player);', '', '\n      window.C9Themes.restore(d.player);'),
 (STATE, 'function goScreen(s, opts){', '', "\n  if(s==='game') window.C9Themes.sync();"),
 (STATE, 'else if(wrote !== null) deckMarkSaved(deckSigs);\n  }', '', '\n  return wrote;'),
 (UI, """+ '<div class="st-sec">데이터</div>'""", '+ window.C9Themes.settingsHTML()\n    ', ''),
 (UI, "{key:'stadium',label:'경기장'},", '', " {key:'uiTheme',label:'경기 UI'},"),
 (UI, 'function shopStateKey(cat){', '', "if(cat==='uiTheme') return window.C9Themes.shopKey();"),
 (UI, 'function buildShopBodyHTML(cat){', '', "\n  if(cat==='uiTheme') return window.C9Themes.shopHTML();"),
 (GAME, ('<link rel="stylesheet" href="styles/57-v258-motion.css">', '<link rel="stylesheet" href="styles/56-v255-shop.css">'), '',   # v263: 마지막 스타일 링크 뒤(v258+ → v257)
  '\n<link rel="stylesheet" href="styles/99-c9-themes.css">'),
 (GAME, '<script src="src/23-v252-faces.js"></script>', '',
  '\n<script src="src/99-c9-themes.js"></script>'),
)

def validate():
    cat = json.loads((ROOT/'themes.json').read_bytes())
    items = cat['themes']
    if cat['default'] != 'old' or cat['currency'] != 'P' or cat['schema'] != 1:
        raise ValueError('Unexpected theme configuration')
    keys = ['old','drive','oldnavy','heritage','classic','carbon','arcade']
    if [t['id'] for t in items] != keys or len({t['name'] for t in items}) != len(keys):
        raise ValueError('Wrong order, missing theme or duplicate name')
    for t,line in zip(items, ['free']*2+['standard']*2+['special']*3):
        k = t['id']
        if t['kit'] != {'old':'drive','oldnavy':'heritage'}.get(k,k) or t['line'] != line:
            raise ValueError('Incorrect controls or line '+k)
        price = t['price']
        if type(price) is not int or price < 0 or (price == 0) != (line == 'free'):
            raise ValueError('Incorrect price '+k)
        if t['sku'] != ('uiTheme:'+k if price else None):
            raise ValueError('Incorrect SKU '+k)
        if any(re.search(r'[<>&"\']', t[f]) for f in ('name','detail')):
            raise ValueError('Use plain text in theme names and descriptions')
    return cat

def compile_assets():
    cat = validate()
    def read(file):
        return (ROOT/file).read_text('utf-8')
    css = [read('engine/field.css'), read('theme.css')]
    for t in cat['themes']:
        k = t['id']
        raw = (ROOT/'screens'/(k+'.png')).read_bytes()
        if raw[:8] != b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',raw[16:24]) != (390,844):
            raise ValueError('Expected a 390x844 preview for '+k)
        css.append('.c9t-pic[data-view="'+k+'"]{background-image:url("data:image/png;base64,'
                   + base64.b64encode(raw).decode()+'")}')
    css = '\n'.join(css)
    data = json.dumps(cat,ensure_ascii=False,separators=(',',':'))
    js = read('theme.js').replace('/*CATALOG*/',data) + '\n' + read('engine/field.js')
    if any(v in js for v in ['/*CATALOG*/','</script>','dv-skins',".get('skin')"]) or '</style>' in css:
        raise ValueError('Bad script or stylesheet')
    # v263: 기기 '동작 줄이기'는 게임 안 '연출 효과'(src/00-motion.js · c9Reduced · html.c9-rm)로 대신하고, 개발용 주소 · 스위치는 출시 경로에 두지 않는다
    banned = ['prefers-reduced-motion','matchMedia(','URLSearchParams','location.search','dv-slow']
    bad = [v for v in banned if v in js or v in css]
    if bad:
        raise ValueError('Release build must not contain '+', '.join(bad))
    return css.encode(), js.encode()

def edits(raw, filename=None):
    changes = []
    for module, needle, before, after in HOOKS:
        if module == GAME and not filename:
            continue
        if filename and filename != module:
            continue
        for alt in (needle if isinstance(needle, tuple) else (needle,)):   # v263: 앵커 후보(새 트리 → 옛 트리 순)
            pattern = rb'\r?\n'.join(re.escape(s.encode()) for s in alt.split('\n'))
            matches = list(re.finditer(pattern,raw))
            if matches:
                break
        if len(matches) != 1:
            raise ValueError(f'Expected one {module} anchor for {needle}, found {len(matches)}')
        pos = matches[0].start() if before else matches[0].end()
        changes.append((pos,(before or after).encode()))
    return sorted(changes)

def stream(raw, changes, out):
    last = 0
    view = memoryview(raw)
    for pos, inserted in sorted(changes):
        out.write(view[last:pos])
        out.write(inserted)
        last = pos
    out.write(view[last:])

def build(source, target, css, js):
    raw = source.read_bytes()
    if sha256(raw).hexdigest() != V257:
        raise ValueError('Use pristine v257. For other revisions port the exported hooks manually.')
    changes = edits(raw)
    changes.append((raw.rindex(b'</body>'), b'<style id="c9t-styles">'+css+
                    b'</style>\n<script id="c9t-release">'+js+b'</script>\n'))
    if target.resolve() == source.resolve():
        raise ValueError('Supply a separate target path')
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as out:
        stream(raw,changes,out)
    print('Built',target,target.stat().st_size,'bytes')

def export(folder, source_tree, css, js):
    from io import BytesIO
    payloads = {'styles/99-c9-themes.css':css,'src/99-c9-themes.js':js}
    if source_tree:
        diff = []
        for fn in (STATE,UI,GAME):
            rel = fn if fn == GAME else 'src/'+fn
            raw = (source_tree/rel).read_bytes()
            if b'C9Themes.' in raw or b'99-c9-themes' in raw:
                raise ValueError('Hooks already present in '+fn)
            buf = BytesIO()
            stream(raw,edits(raw,fn),buf)
            def lines(data):
                return data.decode('utf8').replace('\r\n','\n').splitlines(keepends=True)
            diff.extend(difflib.unified_diff(lines(raw),lines(buf.getvalue()),'a/'+rel,'b/'+rel,n=2))
        payloads['hooks.patch'] = ''.join(diff).encode()
    folder.mkdir(parents=True,exist_ok=True)
    for name,data in payloads.items():
        (folder/name).parent.mkdir(parents=True,exist_ok=True)
        with (folder/name).open('xb') as fh:
            fh.write(data)
    print('Exported', ', '.join(payloads), 'to',folder)

def sync_tree(tree, css, js):
    """v263: 소스 루트의 테마 모듈을 다시 쓰고 훅이 없으면 넣는다(있으면 그대로). 원본 바이트는 삽입 말고는 건드리지 않는다."""
    tree = tree.resolve(strict=True)
    for fn in (STATE, UI, GAME):
        path = tree/(fn if fn == GAME else 'src/'+fn)
        raw = path.read_bytes()
        has = (b'99-c9-themes' in raw) if fn == GAME else (b'C9Themes.' in raw)
        if has:
            mine = [(b or a).strip().encode() for m, _, b, a in HOOKS if m == fn]
            want, got = len(mine), sum(1 for s in mine if raw.count(s) == 1)
            if got != want:
                raise ValueError(f'{fn}: hooks partly present ({got}/{want}) - check by hand')
            continue
        from io import BytesIO
        buf = BytesIO()
        stream(raw, edits(raw, fn), buf)
        tmp = path.with_name(path.name+'.tmp')
        tmp.write_bytes(buf.getvalue())
        tmp.replace(path)
        print('hooked', path.relative_to(tree))
    for rel, data in (('src/99-c9-themes.js', js), ('styles/99-c9-themes.css', css)):
        path = tree/rel
        if path.exists() and path.read_bytes() == data:
            print('same', rel, len(data), 'bytes')
            continue
        tmp = path.with_name(path.name+'.tmp')
        tmp.write_bytes(data)
        tmp.replace(path)
        print('wrote', rel, len(data), 'bytes')

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input', type=Path, default=Path('C:/CALLUP9/release/callup-nine-v257.html'))
    ap.add_argument('--output', type=Path, default=ROOT/'CALLUP9-Themes-v257.html')
    ap.add_argument('--export', type=Path, help='Output a CSS/JS pair instead of the reference HTML')
    ap.add_argument('--source', type=Path, help='Read a source tree and also export hooks.patch')
    ap.add_argument('--sync', type=Path, help='v263: rewrite the theme module in this source tree (adds hooks once)')
    args = ap.parse_args()
    if args.source and not args.export:
        ap.error('--source requires --export')
    css, js = compile_assets()
    if args.sync:
        sync_tree(args.sync, css, js)
    elif args.export:
        export(args.export,args.source,css,js)
    else:
        build(args.input,args.output,css,js)

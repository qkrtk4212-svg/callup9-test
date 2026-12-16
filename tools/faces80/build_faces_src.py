"""v252: CALLUP9_FACES_80 팩을 소스 트리에 연결한다(팩의 build_v251.py 를 단일 HTML 대신 src 에).
사용: python -I tools/faces80/build_faces_src.py   (작업 트리 루트에서, 한 번만)
 ① src/23-v252-faces.js — runtime.js + adapter.js + faces.json(atlasUrls = assets/faces80/*.png → merge.py 가 인라인) + c9CardCell
 ② roster_hook.patch 를 src 를 이어 붙인 문자열에 그대로 적용하고 파일별로 되돌려 쓴다(04-engine · 06-render)
 ③ drawSprite 의 그리기 직전에 카드 얼굴 셀로 교체(build_v251.py 와 같은 줄)"""
import io, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from roster_hook import patch
rd = lambda p: io.open(p, encoding='utf-8-sig', newline='').read()
d = json.loads(rd(os.path.join(HERE, 'faces.json')))
d.pop('players', None)   # 실행에 안 쓰는 메타데이터 — 초상화 경로가 있어 merge.py 가 초상화 80장을 한 번 더 인라인한다
d['atlasUrls'] = ['assets/faces80/' + os.path.basename(c['atlas']) for c in d['clubs']]
raw = json.dumps(d, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
js = '\n'.join(['/* v252: 선수별 얼굴(CALLUP9_FACES_80) — tools/faces80/build_faces_src.py 가 생성. 손으로 고치지 않는다. */',
  rd(os.path.join(HERE, 'runtime.js')), rd(os.path.join(HERE, 'adapter.js')),
  'let c9FaceKit=null;',
  'const c9FaceLoad=FieldFaces.load(' + raw + ').then(lib=>{c9FaceKit=LeagueFaces.bind(lib);return true}).catch(err=>{console.warn("CALLUP9 faces",err);return false});',
  'function c9CardCell(im,fr,pose,a,role){',
  ' if(!c9FaceKit)return null;',
  ' try{return c9FaceKit.cell(im,fr,pose.id,c9RosterId(a,role))}',
  ' catch(err){console.warn("CALLUP9 faces",err);c9FaceKit=null;return null}',
  '}', ''])
io.open(os.path.join(ROOT, 'src', '23-v252-faces.js'), 'w', encoding='utf-8', newline='\n').write(js)
names = sorted(n for n in os.listdir(os.path.join(ROOT, 'src')) if n.endswith('.js'))
M = '\n/*@@C9FILE@@*/\n'
parts = [rd(os.path.join(ROOT, 'src', n)) for n in names]
assert not any('/*@@C9FILE@@*/' in p for p in parts)
out = patch(M.join(parts)).split(M)
assert len(out) == len(parts)
before = 'c9DrawPlayerCell(ctx,im,fr,dx,dy,g,_lblView?.z || 1);'
after = 'const cardCell=c9CardCell(im,fr,pose,a,role);   // v252: 카드 얼굴(23-v252-faces.js)\n  c9DrawPlayerCell(ctx,cardCell?.image??im,cardCell?.frame??fr,dx,dy,g,_lblView?.z || 1);'
for n, old, new in zip(names, parts, out):
    if n == '06-render.js':
        assert new.count(before) == 1; new = new.replace(before, after)
    if new != old:
        io.open(os.path.join(ROOT, 'src', n), 'w', encoding='utf-8', newline='').write(new); print('patched', n)

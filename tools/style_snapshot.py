"""tools/style_snapshot.py — 계산 스타일 스냅샷 (CSS 리팩터링 안전 검증)

CSS 를 건드릴 때 "렌더 결과가 같다"를 **브라우저의 계산 스타일로** 증명한다.
자체 파서로 판단하면 파서가 틀렸을 때 전후가 똑같이 틀려서 통과해 버린다.

  사용
    python3 tools/style_snapshot.py save  before.json     # 리팩터링 전
    (CSS 수정)
    python3 tools/style_snapshot.py save  after.json      # 리팩터링 후
    python3 tools/style_snapshot.py diff  before.json after.json

  6개 뷰포트 × 7개 화면의 모든 표시 요소에서 레이아웃·색·타이포 관련
  40여 개 속성을 수집해 비교한다.
"""
import asyncio, json, sys, os, threading, functools, http.server, socketserver
from playwright.async_api import async_playwright

ROOT = os.environ.get('SNAP_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = int(os.environ.get('SNAP_PORT', '9410'))
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
VIEWPORTS = [(360, 780, 'm360'), (390, 844, 'm390'), (412, 915, 'm412'),
             (540, 1155, 'm540'), (768, 1024, 't768'), (1280, 900, 'pc1280')]
SCREENS = ['lobby', 'gacha', 'deck', 'col', 'shop', 'records', 'result']

socketserver.TCPServer.allow_reuse_address = True


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


threading.Thread(target=socketserver.TCPServer(
    ("127.0.0.1", PORT), functools.partial(Q, directory=ROOT)).serve_forever, daemon=True).start()

PROPS = """['display','position','width','height','margin-top','margin-right','margin-bottom','margin-left',
 'padding-top','padding-right','padding-bottom','padding-left','border-top-width','border-right-width',
 'border-bottom-width','border-left-width','border-radius','background-color','background-image','color',
 'font-size','font-weight','line-height','letter-spacing','text-align','flex-direction','justify-content',
 'align-items','flex-grow','flex-shrink','flex-basis','grid-template-columns','gap','opacity','overflow',
 'box-shadow','transform','z-index','white-space','text-overflow','min-width','max-width','object-fit']"""

COLLECT = """(screenId)=>{
  const scr=document.getElementById('s-'+screenId);
  if(!scr || !scr.classList.contains('on')) return null;
  const props=%s;
  const out={};
  const nodes=[...scr.querySelectorAll('*')].slice(0, 900);
  nodes.forEach((el,i)=>{
    const r=el.getBoundingClientRect();
    if(r.width<=0 && r.height<=0) return;
    const cs=getComputedStyle(el);
    const key=(el.tagName+'.'+(el.className||'').toString().trim().replace(/\\s+/g,'.')+'#'+(el.id||'')+'@'+i).slice(0,90);
    const v={};
    props.forEach(p=>{ v[p]=cs.getPropertyValue(p); });
    v._rect=[Math.round(r.x*10)/10,Math.round(r.y*10)/10,Math.round(r.width*10)/10,Math.round(r.height*10)/10];
    out[key]=v;
  });
  return out;
}""" % PROPS


async def collect():
    snap = {}
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        for w, h, lab in VIEWPORTS:
            pg = await br.new_page(viewport={'width': w, 'height': h})
            await pg.goto(f"http://127.0.0.1:{PORT}/game.html")
            await pg.wait_for_timeout(1300)
            await pg.evaluate("()=>{localStorage.clear();}")
            await pg.reload(); await pg.wait_for_timeout(1100)
            await pg.evaluate("()=>{ if(window.TapGate) TapGate.disable(); }")
            await pg.evaluate("()=>{ try{ startGame(); }catch(e){} }")
            await pg.wait_for_timeout(1300)
            await pg.evaluate("""()=>{ G.player.points=999999;
              G.collection=ALL_CARDS.map(c=>({cardId:c.id,count:1})); }""")
            # [중요] 폰트 로딩 전에 재면 텍스트 폭·높이가 흔들려 오검증한다.
            #   실제로 이 대기가 없어 CSS 리팩터링 검증에서 48건의 가짜 차이가 나왔다.
            await pg.evaluate("()=>document.fonts.ready")
            await pg.wait_for_timeout(400)
            for sid in SCREENS:
                try:
                    await pg.evaluate(f"()=>{{goScreen('{sid}');}}")
                except Exception:
                    pass
                await pg.wait_for_timeout(420)
                r = await pg.evaluate(COLLECT, sid)
                if r:
                    snap[f'{lab}/{sid}'] = r
            await pg.close()
        await br.close()
    return snap


def diff(a, b):
    keys = set(a) | set(b)
    total = 0
    changed = []
    for scr in sorted(keys):
        ea, eb = a.get(scr, {}), b.get(scr, {})
        for el in set(ea) | set(eb):
            va, vb = ea.get(el), eb.get(el)
            if va is None or vb is None:
                changed.append((scr, el, '요소 유무', str(va is None), str(vb is None)))
                continue
            for p in set(va) | set(vb):
                total += 1
                if va.get(p) != vb.get(p):
                    changed.append((scr, el, p, str(va.get(p))[:40], str(vb.get(p))[:40]))
    return total, changed


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'save'
    if cmd == 'save':
        out = sys.argv[2] if len(sys.argv) > 2 else 'snapshot.json'
        snap = asyncio.run(collect())
        json.dump(snap, open(out, 'w', encoding='utf-8'))
        n = sum(len(v) for v in snap.values())
        print(f'저장 {out} — 화면 {len(snap)}개 · 요소 {n}개')
    elif cmd == 'diff':
        a = json.load(open(sys.argv[2], encoding='utf-8'))
        b = json.load(open(sys.argv[3], encoding='utf-8'))
        total, changed = diff(a, b)
        print(f'비교 속성 {total}개 · 차이 {len(changed)}건')
        for c in changed[:25]:
            print(f'   {c[0]:<16}{c[1][:44]:<46}{c[2]:<20}{c[3]} → {c[4]}')
        if len(changed) > 25:
            print(f'   … 외 {len(changed)-25}건')
        sys.exit(1 if changed else 0)


if __name__ == '__main__':
    main()

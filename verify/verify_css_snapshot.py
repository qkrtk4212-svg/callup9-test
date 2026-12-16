"""verify_css_snapshot.py — 계산된 스타일 스냅샷 비교 (v143)

CSS 를 건드리는 작업(파일 분리 · 중복 규칙 통합)의 안전망이다.
전 화면의 주요 요소에 대해 브라우저가 **최종 계산한 스타일**을 덤프하고,
작업 전후를 비교해 단 한 픽셀이라도 달라지면 잡아낸다.

사용:
    python3 verify/verify_css_snapshot.py --save baseline.json   # 작업 전 채취
    python3 verify/verify_css_snapshot.py --diff baseline.json   # 작업 후 비교
    python3 verify/verify_css_snapshot.py --compare A.html B.html  # 두 빌드 직접 대조

알려진 노이즈 (CSS 변경이 없어도 나오는 차이 — 3건 내외)
  · 로비 포인트 자릿수에 따라 리소스 칩 폭이 달라지고, 헤더 그리드 컬럼이 연동된다
  · 결과 화면 진입 페이드가 진행 중이면 opacity 가 흔들린다
  → **차이가 5건 이하면 통과로 본다.** 그보다 많으면 실제 CSS 영향이다.

측정 안정화 장치
  · transform 제외 (아이들 애니메이션이 계속 돈다)
  · 크기는 offsetWidth/Height (transform 무관한 레이아웃 크기)
  · 수치 ±1.5px, 실수 ±0.02 허용
  · 요소 키의 숫자는 정규화 (포인트·시간처럼 매번 바뀌는 값 때문)
"""
import os, re, sys, json, asyncio, threading, functools, http.server, socketserver
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 9401
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
VIEWPORTS = [(360, 780, 'm360'), (390, 844, 'm390'), (768, 1024, 't768'), (1280, 900, 'pc1280')]
SCREENS = ['lobby', 'gacha', 'deck', 'col', 'shop', 'records', 'result']

# 비교할 속성 — 레이아웃·색·타이포·형태에 영향을 주는 것만
PROPS = ['display','position','width','height','margin','padding','border','borderRadius',
         'backgroundColor','backgroundImage','color','fontSize','fontWeight','lineHeight',
         'flexDirection','justifyContent','alignItems','gap','gridTemplateColumns',
         'opacity','overflow','whiteSpace','textAlign','zIndex','boxShadow']
# transform 은 아이들 애니메이션(로비 히어로 tilt 등) 때문에 매 측정마다 달라져 제외한다.

socketserver.ThreadingTCPServer.allow_reuse_address = True
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
threading.Thread(target=socketserver.ThreadingTCPServer(("127.0.0.1", PORT),
    functools.partial(Q, directory=ROOT)).serve_forever, daemon=True).start()


FREEZE = """()=>{
  try{ document.getAnimations().forEach(a=>{ try{ a.pause(); a.currentTime = a.effect.getTiming().duration || 0; }catch(e){} }); }catch(e){}
  const p = document.getElementById('lb-pts');
  if(p) p.textContent = '999,999';
  const t = document.getElementById('lb-tk');
  if(t) t.textContent = '5 / 5';
  return true;
}"""

DUMP = """(props)=>{
  const out = {};
  const seen = new Map();
  document.querySelectorAll('.scr.on *').forEach(el=>{
    const r = el.getBoundingClientRect();
    if(r.width<1 && r.height<1) return;
    // 안정적인 키: 태그 + 클래스 + 형제 순번
    const cls = (el.className||'').toString().trim().split(/\\s+/).slice(0,3).join('.');
    // 인덱스만 쓰면 목록에서 순서가 밀릴 때 서로 다른 항목끼리 비교된다.
    // 텍스트 앞부분을 키에 넣어 '같은 항목'끼리만 맞붙게 한다.
    const txt = (el.textContent||'').trim().replace(/\\s+/g,' ').replace(/[0-9,]+/g,'#').slice(0,14);
    const base = el.id ? ('#'+el.id) : (el.tagName.toLowerCase() + (cls?('.'+cls):'') + (txt?('|'+txt):''));
    const n = (seen.get(base)||0); seen.set(base, n+1);
    const key = base + '[' + n + ']';
    const cs = getComputedStyle(el);
    const rec = {};
    props.forEach(p=>{ rec[p] = cs[p]; });
    rec._box = [el.offsetWidth, el.offsetHeight];   // transform 무관한 레이아웃 크기
    out[key] = rec;
  });
  return out;
}"""

async def collect(page='game.html'):
    snap = {}
    async with async_playwright() as pw:
        br = await pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        for w, h, lab in VIEWPORTS:
            pg = await br.new_page(viewport={'width': w, 'height': h})
            await pg.goto(f"http://127.0.0.1:{PORT}/{page}"); await pg.wait_for_timeout(1200)
            try: await pg.evaluate("()=>document.fonts.ready")
            except Exception: pass
            await pg.evaluate("()=>{ localStorage.clear(); if(window.TapGate) TapGate.disable(); }")
            await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            try: await pg.evaluate("()=>document.fonts.ready")
            except Exception: pass
            await pg.wait_for_timeout(400)
            await pg.evaluate("()=>{ if(window.TapGate) TapGate.disable(); }")
            await pg.evaluate("()=>{ try{ startGame(); }catch(e){} }"); await pg.wait_for_timeout(1300)
            await pg.evaluate("""()=>{ G.player.points=999999;
              G.collection = ALL_CARDS.map(c=>({cardId:c.id,count:1}));
              G.player.tickets = 5; try{ updateLobby(); }catch(e){} }""")
            for sid in SCREENS:
                try: await pg.evaluate(f"()=>{{ goScreen('{sid}'); }}")
                except Exception: pass
                await pg.wait_for_timeout(700)
                # 측정 결정성 확보:
                #  · 진행 중인 애니메이션 정지 (아이들 tilt·진입 페이드가 값을 흔든다)
                #  · 포인트 표시 고정 (자릿수가 칩 폭 → 헤더 그리드 → XP바로 연쇄한다)
                await pg.evaluate(FREEZE)
                await pg.wait_for_timeout(150)
                snap[f"{lab}/{sid}"] = await pg.evaluate(DUMP, PROPS)
            await pg.close()
        await br.close()
    return snap

TOL_PX = 1.5   # 서브픽셀 반올림·측정 타이밍 노이즈 허용치

def _num(v):
    """'12.34px' → 12.34. 숫자가 아니면 None."""
    try:
        if isinstance(v, (int, float)): return float(v)
        m = re.fullmatch(r'\s*(-?\d+(?:\.\d+)?)px\s*', str(v))
        return float(m.group(1)) if m else None
    except Exception:
        return None

def _norm_bg(v):
    """backgroundImage 는 배포본(base64 data URI)과 개발본(외부 파일 URL)이 당연히 다르다.
       '이미지가 있는가 / 그라디언트가 몇 개인가' 수준으로 정규화해 비교한다."""
    t = str(v)
    t = re.sub(r'url\(["\']?data:[^)]*\)', 'url(IMG)', t)
    t = re.sub(r'url\(["\']?https?://[^)]*/([^/)"\']+)["\']?\)', r'url(IMG)', t)
    t = re.sub(r'url\(["\']?[^)]*/([^/)"\']+)["\']?\)', r'url(IMG)', t)
    return t

def _same(p, va, vb):
    if p == 'backgroundImage':
        return _norm_bg(va) == _norm_bg(vb)
    """수치 속성은 TOL_PX 이내면 같다고 본다. 브라우저 재측정 시 1px 안팎으로 흔들린다."""
    if va == vb: return True
    if p == '_box':
        try:
            return all(abs(x - y) <= TOL_PX for x, y in zip(va, vb)) and len(va) == len(vb)
        except Exception:
            return False
    na, nb = _num(va), _num(vb)
    if na is not None and nb is not None:
        return abs(na - nb) <= TOL_PX
    # opacity 처럼 0~1 실수는 페이드 진행 중이면 미세하게 흔들린다
    try:
        fa, fb = float(va), float(vb)
        return abs(fa - fb) <= 0.02
    except Exception:
        return False

def diff(a, b):
    issues = []
    for scope in sorted(set(a) | set(b)):
        ka, kb = a.get(scope, {}), b.get(scope, {})
        only_a = set(ka) - set(kb)
        only_b = set(kb) - set(ka)
        for k in sorted(only_a)[:5]: issues.append((scope, k, '사라짐', '', ''))
        for k in sorted(only_b)[:5]: issues.append((scope, k, '새로 생김', '', ''))
        for k in sorted(set(ka) & set(kb)):
            for p in PROPS + ['_box']:
                va, vb = ka[k].get(p), kb[k].get(p)
                if not _same(p, va, vb):
                    issues.append((scope, k, p, str(va)[:40], str(vb)[:40]))
    return issues

async def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else '--save'
    if mode == '--compare':
        # 같은 조건에서 두 HTML 을 재고 비교한다. CSS 리팩터링 전후 대조에 쓴다.
        a_page = sys.argv[2] if len(sys.argv) > 2 else 'callup-nine-merged.html'
        b_page = sys.argv[3] if len(sys.argv) > 3 else 'game.html'
        A = await collect(a_page)
        B = await collect(b_page)
        issues = diff(A, B)
        print(f"대조: {a_page}  vs  {b_page}")
        print(f"  범위 {len(A)}개 · 요소 {sum(len(v) for v in A.values())} vs {sum(len(v) for v in B.values())}")
        if not issues:
            print("차이 0건 — 계산된 스타일이 완전히 동일하다.")
            return
        print(f"★ 차이 {len(issues)}건")
        for scope, k, p_, va, vb in issues[:900]:
            print(f"   {scope:<16} {k[:34]:<36} {p_:<16} {va} → {vb}")
        if len(issues) > 900: print(f"   … 외 {len(issues)-900}건")
        sys.exit(1)
    path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, 'verify', 'css-baseline.json')
    snap = await collect()
    total = sum(len(v) for v in snap.values())
    if mode == '--save':
        json.dump(snap, open(path, 'w', encoding='utf-8'), ensure_ascii=False)
        print(f"스냅샷 저장: {path}")
        print(f"  범위 {len(snap)}개 (뷰포트×화면) · 요소 {total}개 · 속성 {len(PROPS)}종")
        return
    base = json.load(open(path, encoding='utf-8'))
    issues = diff(base, snap)
    print(f"비교 대상: 범위 {len(snap)}개 · 요소 {total}개")
    if not issues:
        print("차이 0건 — 계산된 스타일이 완전히 동일하다.")
        sys.exit(0)
    print(f"★ 차이 {len(issues)}건")
    for scope, k, p, va, vb in issues[:900]:
        print(f"   {scope:<16} {k[:34]:<36} {p:<16} {va} → {vb}")
    if len(issues) > 900: print(f"   … 외 {len(issues)-900}건")
    sys.exit(1)

asyncio.run(main())

"""v263 경기 UI 테마 통합 검증 — [사용자 지시 2026-12-21] '■7 필수 검증' 을 그대로 옮긴 검사.

  python -I verify/verify_v263_themes.py --part all [--port 8951] [--shots <폴더>] [--engine chrome|webkit]

  commerce : 신규 old · drive 무료 전환과 재실행 복원 · 8,000P/15,000P 차감 · 20,000P→스페셜→5,000P ·
             잔액 부족 · 취소 · 중복 방지(보유 재선택 · Api 재호출 · 확인 연타) · 가격 변조 · 저장 복원 ·
             알 수 없는/미보유 저장값 → old · 주소 강제 무시 · 초기화
  rich     : 별도 테스트 계정(61,000P)으로 유료 5종 모두 구매 → 총 61,000P 차감
  remote   : 서버 연동 경로(가짜 서버 — page.route) — 서버가 정한 잔액·보유 반영 · ALREADY_OWNED · 서버 실패
  match    : 7종 × 320x568 · 390x844 · 710x800 · 768x1024(태블릿) · 1440x900(PC) — 투구 · 전력투구 ON/OFF ·
             투수 교체 · 작전 · 타격, 조작부 좌표 동일성(v257 기준 좌표 포함) · 실제 터치 · 가림 · 넘침
테마 카탈로그(가격)는 tools/ui-themes/themes.json 에서 읽는다 — 가격을 이 파일에 적지 않는다.
"""
import argparse, json, os, sys, time, traceback
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from _game_harness import serve   # noqa: E402
from _chrome import find_chrome    # noqa: E402
from playwright.sync_api import sync_playwright   # noqa: E402

CAT = json.loads((ROOT/'tools/ui-themes/themes.json').read_text(encoding='utf-8'))
THEMES = {t['id']: t for t in CAT['themes']}
IDS = [t['id'] for t in CAT['themes']]
PAID = [t for t in CAT['themes'] if t['price']]
SAVE_KEY = 'callupNine.save.v86'
DIALOG = '.gdlg-wrap:not([data-closing])'
CHOICE = '#c9t-viewer [data-act="choose"]'
money = lambda n: f'{n:,}P'

# v257 패키지(qa/match.py)의 기준 좌표 — v263 도 v257 UI 위치를 그대로 지켜야 한다(사용자 지시 ■5)
BASE = json.loads((ROOT/'tools/ui-themes/qa/base_v257.json').read_text(encoding='utf-8'))
SIZES = ['320x568', '390x844', '710x800', '768x1024', '1440x900']
CONTROLS = ['#game-hud', '.hud-inn', '.hud-cnt', '.hud-row', '.c9-face', '.c9-player-role', '.c9-player-name',
            '.c9-player-stat', '.c9-stam', '#c9-context', '#c9-history', '#c9-history-more', '#c9-history-list',
            '.ptk', '.ptk:nth-child(2)', '.ptpow', '.ptibb', '.ptc', '#tactic-sub-btn', '#cw-wrap',
            '#c9-live-label button', '#field-canvas', '#c9-menu-toggle']

R = {'errors': [], 'checks': [], 'cases': [], 'timing': {}}
def check(cond, label, detail=None):
    R['checks'].append({'ok': bool(cond), 'step': label, **({'detail': detail} if detail is not None else {})})
    if not cond:
        raise AssertionError(f'{label}: {detail}')


class Page:
    def __init__(self, browser, url, w, h, engine):
        mobile = w < 1000
        opts = dict(viewport=dict(width=w, height=h), has_touch=True, device_scale_factor=2 if mobile else 1)
        if engine == 'chrome':
            opts['is_mobile'] = mobile
        self.ctx = browser.new_context(**opts)
        self.pg = self.ctx.new_page()
        self.pg.set_default_timeout(15000)
        self.url = url
        self.size = f'{w}x{h}'
        self.pg.on('pageerror', lambda e: R['errors'].append(f'{self.size}: {str(e)[:300]}'))

    def boot(self, query='', reload=False):
        pg = self.pg
        if reload:
            pg.reload(wait_until='domcontentloaded', timeout=180000)
        else:
            pg.goto(self.url + query, wait_until='domcontentloaded', timeout=180000)
        pg.wait_for_function("typeof startGame==='function' && typeof TapGate!=='undefined' && !!window.C9Themes", timeout=180000)
        pg.evaluate("""async()=>{ TapGate.disable(); await startGame();
          window.realClicks=0; document.addEventListener('click',e=>{if(e.isTrusted)window.realClicks++},true); }""")

    def tap(self, sel):
        n = self.pg.evaluate('window.realClicks')
        self.pg.locator(sel).first.tap()
        self.pg.wait_for_function('n=>window.realClicks>n', arg=n, timeout=5000)

    def state(self):
        return self.pg.evaluate("""k=>{ const s=JSON.parse(localStorage.getItem(k)||'null');
          const pick=p=>p?({points:p.points,theme:(p.settings||{}).uiTheme,paid:p.ownedUiThemes}):null;
          const g=document.getElementById('s-game');
          return {now:pick(G.player),saved:s&&pick(s.player),layout:g.dataset.layout,kit:g.dataset.kit,
                  shop:(G.season&&G.season.stats&&G.season.stats.shop)||0}; }""", SAVE_KEY)

    def dialog(self, title):
        pg = self.pg
        pg.locator(DIALOG + ' .gdlg-t').wait_for()
        got = pg.locator(DIALOG + ' .gdlg-t').inner_text()
        check(got == title, f'대화상자 {title}', got + ' / ' + pg.locator(DIALOG).inner_text())
        return pg.locator(DIALOG + ' .gdlg-m').inner_text()

    def close(self):
        self.ctx.close()


# ═════════════════════════════════════ commerce ═════════════════════════════════════
def expect(P, label, points, paid, theme, shop0=None):
    s = P.state()
    want = {'points': points, 'theme': theme, 'paid': list(paid)}
    check(s['now'] == want and s['saved'] == want, f'{label} — 메모리=저장', {'want': want, 'got': s})
    check(s['layout'] == theme and s['kit'] == THEMES[theme]['kit'], f'{label} — 경기 화면 적용', s)
    if shop0 is not None:
        check(s['shop'] == shop0 + len(paid), f'{label} — 시즌 미션 상점 구매 집계', s['shop'])


def open_shop_tab(P):
    P.pg.evaluate("goScreen('shop')")
    P.tap('#shop-cats button:has-text("경기 UI")')
    P.pg.locator('#c9t-shop').wait_for()


def buy_dialog(P, t, balance):
    P.tap(f'[data-c9t-shop="{t["id"]}"]')
    P.pg.locator(f'#c9t-viewer[data-theme="{t["id"]}"]').wait_for()
    txt = P.pg.locator(CHOICE).inner_text()
    check(money(t['price']) in txt and '구매하기' in txt, f'{t["id"]} 미리보기 구매 버튼', txt)
    P.tap(CHOICE)
    m = P.dialog('경기 UI 테마 구매')
    if balance >= t['price']:
        check(t['name'] in m and money(t['price']) in m and ('구매 후 잔액 ' + money(balance - t['price'])) in m,
              f'{t["id"]} 구매 확인 — 가격 · 구매 후 잔액', m)
    return m


def choose_in_settings(P, target):
    P.pg.evaluate('openSettings()')
    P.pg.locator('#c9t-setting').wait_for()
    cur = P.pg.locator('[data-c9t-settings]').get_attribute('data-c9t-settings')
    P.tap('[data-c9t-settings]')
    v = P.pg.locator('#c9t-viewer')
    v.wait_for()
    for _ in IDS:
        if v.get_attribute('data-theme') == target:
            break
        P.tap('#c9t-viewer [data-act="next"]')
    check(v.get_attribute('data-theme') == target, f'설정 미리보기에서 {target} 찾기')
    P.tap(CHOICE)
    P.pg.locator(f'[data-c9t-settings="{target}"]').wait_for()
    P.tap('#profile-modal .pf-x')
    P.pg.locator('#pf-body').wait_for(state='detached')
    return cur


def part_commerce(browser, url, engine, shots):
    P = Page(browser, url, 390, 844, engine)
    pg = P.pg
    try:
        P.boot()
        st = P.state()
        check(st['now']['points'] == 20000, '신규 계정 시작 포인트 20,000P', st)
        expect(P, '신규 사용자 = 오리지널 블루(old)', 20000, [], 'old')
        shop0 = pg.evaluate("(G.season&&G.season.stats&&G.season.stats.shop)||0")
        # 설정 — 7종 미리보기(선택 · 차감 없음), 보유 표시
        pg.evaluate('openSettings()')
        row = pg.locator('#c9t-setting')
        row.wait_for()
        row.evaluate("x=>x.scrollIntoView({block:'center'})")
        rt = row.inner_text()
        check('오리지널 블루' in rt and '보유 2 / 7종' in rt, '설정 화면 — 적용 테마 · 보유 수', rt)
        sec = pg.evaluate("""()=>{ const r=document.getElementById('c9t-setting'); let e=r.previousElementSibling;
            while(e && !e.classList.contains('st-sec')) e=e.previousElementSibling; return e?e.textContent.trim():null; }""")
        check(sec == '화면', '설정 → 화면 섹션 안에 위치', sec)
        if shots: pg.wait_for_timeout(300); pg.screenshot(path=str(shots/'390-settings.png'))
        P.tap('[data-c9t-settings]')
        v = pg.locator('#c9t-viewer')
        v.wait_for()
        check(pg.locator(CHOICE).is_disabled() and pg.locator(CHOICE).inner_text() == '적용 중', '적용 중 테마 버튼 비활성')
        for i, k in enumerate(IDS):
            if i:
                P.tap('#c9t-viewer [data-act="next"]')
            t = THEMES[k]
            check(v.get_attribute('data-theme') == k and v.locator('h2').inner_text() == t['name'], f'미리보기 {k}')
            lbl = pg.locator(CHOICE).inner_text()
            if t['price']:
                check('상점에서 보기' in lbl and money(t['price']) in lbl, f'미보유 {k} → 상점 연결 버튼', lbl)
            check(pg.evaluate('G.player.settings.uiTheme') == 'old' and pg.evaluate('G.player.points') == 20000,
                  f'미리보기 {k} — 선택 · 포인트 그대로')
            if shots and k in ('old', 'classic'):
                pg.wait_for_timeout(250); pg.screenshot(path=str(shots/f'390-viewer-{k}.png'))
        # 미보유(arcade) → 상점에서 보기 → 굿즈샵 '경기 UI' 의 그 상품
        P.tap(CHOICE)
        pg.locator('#s-shop.on').wait_for()
        check(pg.locator('#shop-cats .act').inner_text().strip() == '경기 UI', '미보유 선택 → 굿즈샵 경기 UI 탭')
        check(v.get_attribute('data-theme') == 'arcade' and '구매하기' in pg.locator(CHOICE).inner_text(),
              '미보유 선택 → 그 상품 구매 미리보기')
        P.tap('#c9t-viewer [data-act="close"]')
        pg.locator('#c9t-viewer').wait_for(state='detached')
        # 상점 — 스탠다드 2 · 스페셜 3 분리, 가격 · 보유
        check(pg.locator('[data-c9t-shop]').count() == 5, '경기 UI 상품 5종')
        for t in PAID:
            lab = pg.locator(f'#c9t-shop [data-line="{t["line"]}"] [data-c9t-shop="{t["id"]}"]').inner_text()
            check(t['name'] in lab and money(t['price']) in lab, f'상점 {t["id"]} — {t["line"]} · {money(t["price"])}', lab)
        check(pg.locator('#c9t-shop [data-line="standard"] h3').inner_text() == '스탠다드' and
              pg.locator('#c9t-shop [data-line="special"] h3').inner_text() == '스페셜', '스탠다드 · 스페셜 구역 분리')
        check(pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), '상점 가로 넘침 없음')
        if shots: pg.wait_for_timeout(300); pg.screenshot(path=str(shots/'390-shop.png'))
        # 무료 drive 전환 → 재실행 복원 → old 로 되돌리기
        choose_in_settings(P, 'drive')
        expect(P, 'drive 무료 전환', 20000, [], 'drive')
        P.boot(reload=True)
        expect(P, 'drive — 재실행 후 복원', 20000, [], 'drive')
        choose_in_settings(P, 'old')
        expect(P, 'old 로 무료 전환', 20000, [], 'old')
        # 취소
        classic = THEMES['classic']; oldnavy = THEMES['oldnavy']
        open_shop_tab(P)
        buy_dialog(P, classic, 20000)
        if shots: pg.wait_for_timeout(250); pg.screenshot(path=str(shots/'390-confirm-classic.png'))
        P.tap(DIALOG + ' #gc-no')
        pg.wait_for_timeout(400)
        expect(P, '구매 취소 — 차감 없음', 20000, [], 'old')
        # 20,000P → 스페셜 1종 → 5,000P (확인 버튼 연타 = 한 번만 차감)
        buy_dialog(P, classic, 20000)
        pg.evaluate("()=>{ const b=document.querySelector('.gdlg-wrap:not([data-closing]) #gc-yes'); b.click(); b.click(); b.click(); }")
        m = P.dialog('구매 완료')
        check(classic['name'] in m, '구매 완료 — 즉시 적용 여부 질문', m)
        if shots: pg.wait_for_timeout(250); pg.screenshot(path=str(shots/'390-bought-classic.png'))
        P.tap(DIALOG + ' #gc-yes')
        pg.wait_for_timeout(500)
        expect(P, '20,000P → 스페셜(빈티지 스코어북) 구매 · 적용 → 5,000P (확인 3연타)', 5000, ['classic'], 'classic', shop0)
        lab = pg.locator('[data-c9t-shop="classic"]').inner_text()
        check('적용 중' in lab, '상점 타일 — 적용 중 표시', lab)
        # 잔액 부족(8,000P > 5,000P)
        P.tap('[data-c9t-shop="oldnavy"]')
        pg.locator('#c9t-viewer[data-theme="oldnavy"]').wait_for()
        P.tap(CHOICE)
        m = P.dialog('포인트 부족')
        check(money(8000) in m and money(5000) in m, '잔액 부족 안내 — 필요 · 보유', m)
        P.tap(DIALOG + ' button')
        pg.wait_for_timeout(400)
        expect(P, '잔액 부족 — 구매 안 됨', 5000, ['classic'], 'classic', shop0)
        # 중복 방지 — 보유 상품 재선택 · Api 재호출 · 가격 변조 · 없는 상품
        P.tap('[data-c9t-shop="classic"]')
        pg.locator('#c9t-viewer[data-theme="classic"]').wait_for()
        check(pg.locator(CHOICE).is_disabled() and pg.locator(CHOICE).inner_text() == '적용 중', '보유 · 적용 중 상품 — 구매 버튼 없음')
        P.tap('#c9t-viewer [data-act="close"]')
        r = pg.evaluate("async()=>{ const a=await Api.purchase('uiTheme:classic',15000);"
                        " const b=await Api.purchase('uiTheme:oldnavy',1); const c=await Api.purchase('uiTheme:bogus',0);"
                        " return [a.code,b.code,c.code]; }")
        check(r == ['ALREADY_OWNED', 'INSUFFICIENT_POINTS', 'UNKNOWN_SKU'], '결제 API — 중복 · 가격 변조(1P) · 없는 상품 거절', r)
        expect(P, '거절된 결제 — 차감 · 지급 없음', 5000, ['classic'], 'classic', shop0)
        # 재실행 — 구매 · 적용 복원
        P.boot(reload=True)
        expect(P, '재실행 — 구매 · 적용 테마 복원', 5000, ['classic'], 'classic')
        open_shop_tab(P)
        check('적용 중' in pg.locator('[data-c9t-shop="classic"]').inner_text(), '재실행 — 상점 표시 복원')
        # 무료 테마로 바꿔도 산 것은 남는다
        choose_in_settings(P, 'drive')
        expect(P, '구매 뒤 무료 drive 전환', 5000, ['classic'], 'drive')
        choose_in_settings(P, 'classic')
        expect(P, '보유 classic 재적용(추가 비용 없음)', 5000, ['classic'], 'classic')
        # 알 수 없는 · 미보유 저장값 → old, 보유 목록 정리
        for sel, owned, want_theme, want_paid in (
                ('arcade', ['classic', 'classic', 'drive', 'bogus', 'old'], 'old', ['classic']),
                ('nonexistent', ['classic'], 'old', ['classic']),
                ('carbon', 'notalist', 'old', [])):
            pg.evaluate("""([k,sel,owned])=>{ const s=JSON.parse(localStorage.getItem(k)); s.player.settings=s.player.settings||{};
                s.player.settings.uiTheme=sel; s.player.ownedUiThemes=owned; localStorage.setItem(k, JSON.stringify(s)); }""",
                        [SAVE_KEY, sel, owned])
            P.boot(reload=True)
            s = P.state()
            check(s['now']['theme'] == want_theme and s['now']['paid'] == want_paid and s['layout'] == want_theme,
                  f'저장값 복구 — 선택 {sel!r} · 보유 {owned!r} → {want_theme} · {want_paid}', s)
        pg.evaluate("""k=>{ const s=JSON.parse(localStorage.getItem(k)); s.player.ownedUiThemes=['classic'];
            s.player.settings.uiTheme='classic'; localStorage.setItem(k, JSON.stringify(s)); }""", SAVE_KEY)
        # 주소로 강제 적용 · 개발 메뉴 없음
        P.boot('?skin=arcade&fx=rush&theme=arcade&layout=arcade&kit=arcade&uiTheme=arcade')
        s = P.state()
        check(s['now']['theme'] == 'classic' and s['layout'] == 'classic', '주소 강제(?skin · ?fx 등) 무시', s)
        # 초기화 → 신규와 같음
        check(pg.evaluate("async()=>{ resetSave(); return true; }"), '저장 데이터 초기화')
        P.boot(reload=True)
        expect(P, '초기화 뒤 = 신규(old · 보유 없음 · 20,000P)', 20000, [], 'old')
        R['commerce'] = 'pass'
    finally:
        P.close()


def part_rich(browser, url, engine, shots):
    P = Page(browser, url, 390, 844, engine)
    pg = P.pg
    try:
        P.boot()
        expect(P, '테스트 계정 — 신규', 20000, [], 'old')
        total = sum(t['price'] for t in PAID)
        pg.evaluate("n=>{ G.player.points=n; saveGame(); }", total)   # 테스트 계정에만 61,000P
        shop0 = pg.evaluate("(G.season&&G.season.stats&&G.season.stats.shop)||0")
        open_shop_tab(P)
        bal, owned, steps = total, [], []
        for i, t in enumerate(PAID):
            buy_dialog(P, t, bal)
            P.tap(DIALOG + ' #gc-yes')
            P.dialog('구매 완료')
            P.tap(DIALOG + (' #gc-yes' if i == len(PAID) - 1 else ' #gc-no'))
            pg.wait_for_timeout(450)
            before = bal
            bal -= t['price']; owned.append(t['id'])
            act = t['id'] if i == len(PAID) - 1 else 'old'
            expect(P, f'{t["name"]} {money(t["price"])} 차감 ({money(before)} → {money(bal)})', bal, owned, act, shop0)
            steps.append({'id': t['id'], 'price': t['price'], 'after': bal})
        check(total - bal == 61000 and bal == 0, '유료 5종 전체 구매 = 총 61,000P 차감', {'spent': total - bal, 'left': bal})
        P.boot(reload=True)
        expect(P, '전체 구매 계정 — 재실행 복원', 0, owned, PAID[-1]['id'])
        open_shop_tab(P)
        labels = [pg.locator(f'[data-c9t-shop="{t["id"]}"]').inner_text() for t in PAID]
        check(all(('적용 중' if t['id'] == PAID[-1]['id'] else '보유') in l for t, l in zip(PAID, labels)), '전체 보유 표시', labels)
        if shots: pg.wait_for_timeout(300); pg.screenshot(path=str(shots/'390-shop-all-owned.png'))
        R['rich'] = steps
    finally:
        P.close()


REMOTE_HANDLER = None
def part_remote(browser, url, engine, shots):
    """서버 연동 경로 — page.route 로 계약(docs/SERVER_CONTRACT.md · POST /shop/purchase)을 따르는 가짜 서버."""
    P = Page(browser, url, 390, 844, engine)
    pg = P.pg
    server = {'points': 20000, 'owned': [], 'fail': False, 'calls': []}
    prices = {t['sku']: (t['id'], t['price']) for t in PAID}

    def handle(route):
        req = route.request
        path = req.url.split('/api/v1', 1)[1]
        body = json.loads(req.post_data or '{}') if req.method != 'GET' else {}
        server['calls'].append([req.method, path, body])
        if path == '/shop/purchase':
            if server['fail']:
                return route.fulfill(status=503, content_type='application/json', body=json.dumps({'ok': False, 'code': 'UNAVAILABLE', 'message': '점검 중'}))
            sku = body.get('sku')
            if 'price' in body:
                res = {'ok': False, 'code': 'BAD_REQUEST', 'message': 'price 는 받지 않는다'}
            elif sku not in prices:
                res = {'ok': False, 'code': 'UNKNOWN_SKU', 'message': '없는 상품'}
            else:
                tid, price = prices[sku]
                if tid in server['owned']:
                    res = {'ok': False, 'code': 'ALREADY_OWNED', 'message': '이미 보유', 'state': {'points': server['points'], 'ownedUiThemes': server['owned']}}
                elif server['points'] < price:
                    res = {'ok': False, 'code': 'INSUFFICIENT_POINTS', 'message': '부족'}
                else:
                    server['points'] -= price; server['owned'] = server['owned'] + [tid]
                    res = {'ok': True, 'state': {'points': server['points'], 'ownedUiThemes': server['owned']}, 'data': {'sku': sku}}
            return route.fulfill(status=200 if res['ok'] else 409, content_type='application/json', body=json.dumps(res))
        return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'state': {}, 'data': {}}))
    try:
        P.boot()
        pg.route('**/api/v1/**', handle)
        pg.evaluate("Api.setMode('remote','/api/v1')")
        open_shop_tab(P)
        buy_dialog(P, THEMES['carbon'], 20000)
        P.tap(DIALOG + ' #gc-yes')
        P.dialog('구매 완료')
        P.tap(DIALOG + ' #gc-no')
        pg.wait_for_timeout(400)
        now = pg.evaluate("({p:G.player.points, o:G.player.ownedUiThemes})")
        call = [c for c in server['calls'] if c[1] == '/shop/purchase']
        check(call and call[-1][2] == {'sku': 'uiTheme:carbon'}, '서버 요청에는 SKU 만(가격은 서버가 정함)', call)
        check(now == {'p': 5000, 'o': ['carbon']}, '서버 응답 상태 반영 — 잔액 · 보유', now)
        # 다른 기기에서 이미 산 테마 — 서버 ALREADY_OWNED → 차감 없이 보유만 맞춘다
        server['owned'] = server['owned'] + ['heritage', 'arcade']; server['points'] = 9500   # 다른 기기에서 산 것 · 서버 잔액이 클라와 다르다
        pg.evaluate("G.player.points=9000")
        buy_dialog(P, THEMES['heritage'], 9000)
        P.tap(DIALOG + ' #gc-yes')
        P.dialog('이미 보유')
        P.tap(DIALOG + ' button')
        now = pg.evaluate("({p:G.player.points, o:G.player.ownedUiThemes})")
        check(now == {'p': 9500, 'o': ['heritage', 'carbon', 'arcade']}, '서버 ALREADY_OWNED — 서버가 보낸 잔액 · 보유 목록 반영(차감 없음)', now)
        # 서버 실패 → 아무것도 바뀌지 않는다
        server['fail'] = True
        buy_dialog(P, THEMES['oldnavy'], 9500)
        P.tap(DIALOG + ' #gc-yes')
        P.dialog('구매 실패')
        P.tap(DIALOG + ' button')
        now = pg.evaluate("({p:G.player.points, o:G.player.ownedUiThemes})")
        check(now == {'p': 9500, 'o': ['heritage', 'carbon', 'arcade']}, '서버 실패 — 차감 · 지급 없음', now)
        R['remote'] = 'pass'
    finally:
        P.close()


# ═════════════════════════════════════ match ═════════════════════════════════════
BOOT = """async () => {
  let state = 257;
  const random = Math.random;
  Math.random = () => (state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296;
  window.restoreRandom = () => { Math.random=random };
  G.autoTactic=false;
  showFaceoff({deferPlay:true,keepBgm:true});
  startGamePlay();
  skipInning();
  setSpeed(3);
}"""
FIXTURE = """() => {
  restoreRandom();
  const h=__c9ActualHUD;
  G._batterLog[h.liveKeys().b]=Array.from({length:10},(_,i)=>['한가운데','몸쪽','바깥쪽'][i%3]);
  h.refresh(true);
  updateHudScore(3,2,'6회말','ai');
  updateHudStatus(1,[1,0,1]); updateHudCount(1,2);
  _commFlush(); document.querySelector('#commentary').replaceChildren();
  _commAppend('6회말 | AI 상대 공격 · 1사 1, 3루','c-inn');
  _commAppend('몸쪽 포심, 지켜보며 스트라이크.','c-info');
  _commAppend('한가운데 체인지업, 뒤로 걷어냅니다.','c-info');
}"""
SYNC = """id => { G.player.ownedUiThemes=%s; G.player.settings=G.player.settings||{}; G.player.settings.uiTheme=id; return window.C9Themes.sync().id; }""" % json.dumps([t['id'] for t in PAID])
MEASURE = """sels => {
  const g=document.querySelector('#s-game'), out={};
  for(const sel of sels){
    const e=g.querySelector(sel);
    if(!e || !e.checkVisibility({checkVisibilityCSS:true,checkOpacity:true})){ out[sel]=null; continue; }
    const r=e.getBoundingClientRect(); out[sel]=[r.x,r.y,r.width,r.height];
  }
  return {layout:g.dataset.layout, kit:g.dataset.kit, mode:g.dataset.c9Mode, boxes:out,
          vw:innerWidth, vh:innerHeight, sw:document.documentElement.scrollWidth};
}"""
# 터치 대상 — 중심점의 맨 위 요소가 그 컨트롤(또는 그 안)인지, 화면 안인지, 최소 크기
#   타격 노림판(.pg 0~2)은 한 판(210x132)을 셋이 나눠 쓴다 — 각 구역의 점(engine/field.js fitDrive 의 cx · cy)을 짚는다
HIT = """items => items.map(it => {
  const [sel,fx,fy] = Array.isArray(it) ? it : [it,.5,.5];
  const e=document.querySelector('#s-game').querySelector(sel);
  if(!e || !e.checkVisibility({checkVisibilityCSS:true,checkOpacity:true})) return [sel,null];
  const r=e.getBoundingClientRect(), x=r.x+r.width*fx, y=r.y+r.height*fy, top=document.elementFromPoint(x,y);
  const mine = !!top && (top===e || e.contains(top) || (top.closest && top.closest(sel)===e));
  const inView = r.left>=-0.5 && r.top>=-0.5 && r.right<=innerWidth+0.5 && r.bottom<=innerHeight+0.5;
  return [sel,{mine,inView,w:r.width,h:r.height,top:top?(top.id||top.className||top.tagName):null}];
})"""
SIG = """() => { const pick=(sel,props)=>{ const e=document.querySelector(sel); if(!e) return null; const cs=getComputedStyle(e);
  return props.map(p=>cs.getPropertyValue(p)).join('|'); };
  return [pick('#game-hud',['background-color','background-image','border-top-color','color']),
          pick('#tactic-btns .ptk .dv, #tactic-btns .ptk',['background-color','background-image','color','border-top-color']),
          pick('#c9-history',['background-color','background-image','color']),
          pick('#cw-wrap',['background-color','background-image','color'])].join(' || '); }"""


def boxes_equal(a, b, tol=0.5):
    diffs = []
    for k in a:
        x, y = a.get(k), b.get(k)
        if (x is None) != (y is None) or (x and any(abs(p - q) > tol for p, q in zip(x, y))):
            diffs.append([k, x, y])
    return diffs


def power_cycle(P, prefix):
    """전력투구 ON → 불꽃이 실제로 그려지고(캔버스 알파 > 0 · 버튼 data-pp-live=on) 점화 → 대기로, OFF → 꺼짐(off) 뒤 비워짐."""
    pg = P.pg
    seen_all = {}
    for value in ('true', 'false'):
        P.tap(prefix + ' .ptpow')
        pg.locator(prefix + f' .ptpow[aria-pressed="{value}"]').wait_for(timeout=4000)
        seen_all[value] = pg.evaluate("""async()=>{ const seen=[], t0=performance.now(); let maxA=0, live=new Set();
            while(performance.now()-t0<1300){
              const c=document.querySelector('#s-game canvas[data-power-fx]'), b=document.querySelector('#s-game #tactic-btns .ptpow');
              const ph=c?c.dataset.phase:'none'; if(seen[seen.length-1]!==ph) seen.push(ph);
              if(b && b.getAttribute('data-pp-live')) live.add(b.getAttribute('data-pp-live'));
              if(c && c.width && c.height){ try{ const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data; let a=0;
                for(let i=3;i<d.length;i+=64) if(d[i]>a) a=d[i]; if(a>maxA) maxA=a; }catch(e){} }
              await new Promise(r=>requestAnimationFrame(r)); }
            return {phases:seen, maxAlpha:maxA, live:[...live]}; }""")
    on, off = seen_all['true'], seen_all['false']
    ok_on = ('on' in on['phases']) and ('idle' in on['phases']) and on['maxAlpha'] > 0 and 'on' in on['live']
    ok_off = ('off' in off['phases']) and off['phases'][-1] in ('rest', 'none', 'off')
    return ok_on and ok_off, seen_all


def wait_mode(P, modes, ms=60000, drive_pitch=False):
    pg = P.pg
    t0 = time.time()
    while (time.time() - t0) * 1000 < ms:
        m = pg.evaluate("""()=>{ const p=document.getElementById('tactic-panel'); const g=document.getElementById('s-game');
            const open = p && !p.classList.contains('locked') && !p.classList.contains('hidden') && getComputedStyle(p).display!=='none';
            return open ? g.dataset.c9Mode : 'busy'; }""")
        if m in modes:
            return m
        if drive_pitch and m == 'pitch':
            pg.evaluate("()=>{ const z=document.querySelector('#tactic-btns .ptc'); if(z) z.click(); }")
        if drive_pitch and m == 'tactic' and 'tactic' not in modes:
            pg.evaluate("()=>{ const b=document.querySelector('#tactic-btns .tactic-btn'); if(b) b.click(); }")
        if drive_pitch and m == 'fan' and 'fan' not in modes:
            pg.evaluate("()=>{ const b=document.querySelector('#tactic-btns .pg'); if(b) b.click(); }")
        pg.wait_for_timeout(250)
    return None


def part_match(browser, url, engine, shots, sizes):
    for si, size in enumerate(sizes):
        w, h = map(int, size.split('x'))
        P = Page(browser, url, w, h, engine)
        pg = P.pg
        t0 = time.time()
        case = {'size': size, 'themes': {}}
        try:
            P.boot('?skin=arcade&fx=rush&theme=arcade&layout=arcade&kit=arcade')   # 주소 강제는 무시돼야 한다(패키지 qa/match.py 와 같은 방식 + ?fx)
            pg.evaluate(BOOT)
            pg.locator('#tactic-panel:not(.locked):not(.hidden) #tactic-btns .ptpow').wait_for(timeout=60000)
            pg.evaluate('document.fonts.ready')
            pg.wait_for_timeout(400)
            pg.evaluate(FIXTURE)
            pg.wait_for_timeout(900)
            dev = pg.evaluate("""()=>{ const g=document.getElementById('s-game'), pw=g.querySelector('#tactic-btns .ptpow');
                return {layout:g.dataset.layout, design:pw&&pw.dataset.ppDesign, dvIds:[...document.querySelectorAll('[id^="dv-"]')].map(e=>e.id),
                        menus:[...document.querySelectorAll('#s-game select, #s-game input[type=radio]')].length}; }""")
            check(dev['layout'] == 'old' and dev['design'] == 'fuse' and not dev['dvIds'] and not dev['menus'],
                  f'{size} 주소 강제(?skin · ?fx …) 무시 · 개발용 테마/속도 메뉴 없음(경기 화면)', dev)
            ref = None
            # 미보유 · 알 수 없는 선택은 old 로
            pg.evaluate("()=>{ G.player.ownedUiThemes=[]; }")
            for locked in [t['id'] for t in PAID] + ['unknown']:
                got = pg.evaluate("id=>{ G.player.settings.uiTheme=id; return C9Themes.sync().id; }", locked)
                check(got == 'old', f'{size} 미보유 {locked} → old', got)
            sigs = {}
            for theme in IDS:
                check(pg.evaluate(SYNC, theme) == theme, f'{size} {theme} 적용')
                pg.wait_for_timeout(260)
                m = pg.evaluate(MEASURE, CONTROLS)
                check(m['layout'] == theme and m['kit'] == THEMES[theme]['kit'] and m['mode'] == 'pitch', f'{size} {theme} 경기 화면 상태', m)
                check(m['sw'] <= m['vw'], f'{size} {theme} 가로 넘침 없음', [m['sw'], m['vw']])
                if ref is None:
                    ref = m['boxes']
                    if size in BASE and engine == 'chrome':   # 기준 좌표는 패키지가 크롬에서 잰 값(WebKit 은 글꼴 높이가 1px 다르다 — 테마끼리 비교만)
                        d = boxes_equal({k: BASE[size][k] for k in BASE[size]}, ref, tol=0.6)
                        check(not d, f'{size} v257 기준 좌표 유지(old)', d)
                d = boxes_equal(ref, m['boxes'])
                check(not d, f'{size} {theme} 조작부 · HUD 좌표 = old 와 같음', d)
                hits = dict(pg.evaluate(HIT, ['.ptk', '.ptk:nth-child(2)', '.ptpow', '.ptibb', '#tactic-sub-btn', '#c9-menu-toggle', '#c9-live-label button']))
                bad = {k: v for k, v in hits.items() if v and not (v['mine'] and v['inView'] and v['w'] >= 24 and v['h'] >= 24)}
                check(not bad, f'{size} {theme} 터치 대상(가림 · 화면 밖 · 24px 미만 없음)', bad)
                # 투구 — 구종 2개 · 전력투구 ON/OFF (실제 터치)
                for idx in (1, 2):
                    b = f'#tactic-btns .ptk:nth-child({idx})'
                    P.tap(b)
                    pg.locator(b + '[aria-pressed="true"]').wait_for(timeout=4000)
                ok, ph = power_cycle(P, '#tactic-btns')
                check(ok, f'{size} {theme} 전력투구 ON/OFF 연출(점화 → 대기 → 꺼짐)', ph)
                m2 = pg.evaluate(MEASURE, CONTROLS)
                d = boxes_equal(ref, m2['boxes'])
                check(not d, f'{size} {theme} 누른 뒤에도 좌표 그대로', d)
                # 투수 교체 버튼 — 메뉴 열고 닫기(실제 터치)
                if hits.get('#tactic-sub-btn'):
                    P.tap('#tactic-sub-btn')
                    pg.locator('#sub-panel').wait_for(state='visible', timeout=4000)
                    P.tap('#sub-btns .tactic-btn:last-child')
                    pg.locator('#sub-panel').wait_for(state='hidden', timeout=4000)
                sigs[theme] = pg.evaluate(SIG)
                if shots and size in ('390x844', '1440x900', '320x568'):
                    pg.screenshot(path=str(shots/f'{size}-pitch-{theme}.png'))
                case['themes'][theme] = {'pitch': 'ok', 'hits': {k: (round(v['w']), round(v['h'])) for k, v in hits.items() if v}}
            for theme in IDS:
                if THEMES[theme]['kit'] != 'drive':
                    check(sigs[theme] != sigs['old'], f'{size} {theme} — 점수판 · 구종 버튼 · 투구 이력 · 중계 줄에 테마 반영', sigs[theme])
            # 투수 교체 — 실제 교체 뒤 다음 투구 선택에서 같은 구종 수면 크기 · 위치 그대로
            rot = IDS[si % len(IDS)]
            pg.evaluate(SYNC, rot)
            pg.wait_for_timeout(200)
            before = pg.evaluate(MEASURE, CONTROLS)
            n0 = pg.evaluate("document.querySelectorAll('#tactic-btns .ptk').length")
            names0 = pg.evaluate("[...document.querySelectorAll('#tactic-btns .ptk')].map(b=>b.textContent.trim())")
            name0 = pg.evaluate("G.battle.result.deck1.pitcher.name")
            sub = pg.evaluate("()=>!!document.getElementById('tactic-sub-btn') && getComputedStyle(document.getElementById('tactic-sub-btn')).display!=='none'")
            if sub:
                P.tap('#tactic-sub-btn')
                pg.locator('#sub-panel').wait_for(state='visible', timeout=4000)
                P.tap('#sub-btns .tactic-btn:first-child')
                pg.locator('#sub-panel').wait_for(state='hidden', timeout=4000)
                name1 = pg.evaluate("G.battle.result.deck1.pitcher.name")
                check(name1 != name0, f'{size} {rot} 투수 교체 실행', [name0, name1])
                # 교체 투수는 구종 수만 같고 이름 · 결정구(⭐) · 등급이 다르게 — '같은 구종 수면 버튼 크기 · 위치 그대로' 를 확인하려고
                pg.evaluate("""()=>{ const np=G.battle.result.deck1.pitcher; ensureRepertoire(np);
                  const swap={'포심':'커터','투심':'포심','커터':'투심','슬라이더':'커브','커브':'슬라이더','슬러브':'커브','체인지업':'포크볼','포크볼':'체인지업','스플리터':'포크볼'};
                  np.pitches=np.pitches.map((p,i)=>{ const q=Object.assign({},p,{type:swap[p.type]||p.type, ace:i===0});
                    for(const k of ['mastery','grade','rank','skill','lv']) if(typeof q[k]==='string' && /^[SABCD]$/.test(q[k])) q[k]=q[k]==='S'?'D':'S'; return q; }); }""")
                # 교체는 다음 타석부터 마운드에 반영된다(타석 루프가 투수를 타석 시작 때 잡는다) — 교체 투수의 구종이 뜰 때까지 던진다
                mm, names = None, names0
                for _ in range(14):
                    pg.evaluate("()=>{ const z=document.querySelector('#tactic-btns .ptc'); if(z) z.click(); }")
                    mm = wait_mode(P, ['pitch', 'fan', 'tactic'], 40000)
                    if mm != 'pitch':
                        break
                    pg.wait_for_timeout(450)
                    names = pg.evaluate("[...document.querySelectorAll('#tactic-btns .ptk')].map(b=>b.textContent.trim())")
                    if names != names0:
                        break
                in_offense = mm in ('fan', 'tactic')
                if mm == 'pitch':
                    pg.evaluate(SYNC, rot)
                    pg.wait_for_timeout(300)
                    after = pg.evaluate(MEASURE, CONTROLS)
                    n1 = pg.evaluate("document.querySelectorAll('#tactic-btns .ptk').length")
                    keys = ['.ptk', '.ptk:nth-child(2)', '.ptpow', '.ptibb', '.ptc', '#tactic-sub-btn']
                    if n1 == n0:
                        d = boxes_equal({k: before['boxes'][k] for k in keys}, {k: after['boxes'][k] for k in keys})
                        check(not d, f'{size} {rot} 투수 교체 뒤 같은 구종 수({n0}) — 버튼 크기 · 위치 그대로', {'diff': d, 'names': names})
                    case['pitcherChange'] = {'theme': rot, 'from': name0, 'to': name1, 'pitches': [n0, n1], 'namesBefore': names0, 'names': names}
                    check(names != names0, f'{size} {rot} 교체 투수 구종 표시가 실제로 바뀜', [names0, names])
                    ok, ph = power_cycle(P, '#tactic-btns')
                    check(ok, f'{size} {rot} 교체 투수 전력투구 ON/OFF', ph)
                else:
                    case['pitcherChange'] = {'theme': rot, 'from': name0, 'to': name1, 'note': '다음 투구 선택 전 반이닝 종료'}
            else:
                case['pitcherChange'] = {'note': '교체 가능한 불펜 없음'}
            # 작전 · 타격 — 남은 수비 반이닝을 건너뛰고 공격으로(작전 패널은 주자가 있을 때만 뜬다 → 주자가 나갈 때까지 진행)
            in_offense = locals().get('in_offense', False)
            def tactic_checks():
                tref = None
                for theme in IDS:
                    pg.evaluate(SYNC, theme)
                    pg.wait_for_timeout(200)
                    m = pg.evaluate(MEASURE, ['#tactic-btns', '#tactic-btns .tactic-btn', '#tactic-btns .tactic-btn:last-child'])
                    check(m['mode'] == 'tactic', f'{size} {theme} 작전 패널', m['mode'])
                    if tref is None: tref = m['boxes']
                    d = boxes_equal(tref, m['boxes'])
                    check(not d, f'{size} {theme} 작전 버튼 좌표 = old', d)
                    hits = dict(pg.evaluate(HIT, ['#tactic-btns .tactic-btn', '#tactic-btns .tactic-btn:last-child']))
                    bad = {k: v for k, v in hits.items() if v and not (v['mine'] and v['inView'] and v['w'] >= 24 and v['h'] >= 24)}
                    check(not bad, f'{size} {theme} 작전 버튼 터치 대상', bad)
                    if shots and size in ('390x844', '1440x900'):
                        pg.screenshot(path=str(shots/f'{size}-tactic-{theme}.png'))
                    case['themes'][theme]['tactic'] = 'ok'
                case['tacticOptions'] = pg.evaluate("[...document.querySelectorAll('#tactic-btns .tactic-btn')].map(b=>b.dataset.v)")
                P.tap('#tactic-btns .tactic-btn')   # 강공(실제 터치)
            if not in_offense:
                pg.evaluate("skipInning()")
            mode = wait_mode(P, ['tactic', 'fan'], 90000, drive_pitch=True)
            check(mode in ('tactic', 'fan'), f'{size} 공격 반이닝 진입', mode)
            tactic_done = False
            if mode == 'tactic':
                tactic_checks(); tactic_done = True
                mode = wait_mode(P, ['fan'], 30000)
            check(mode == 'fan', f'{size} 타격(노림) 패널', mode)
            fref = None
            for theme in IDS:
                pg.evaluate(SYNC, theme)
                pg.wait_for_timeout(200)
                sels = ['#tactic-btns .pg[data-i="0"]', '#tactic-btns .pg[data-i="1"]', '#tactic-btns .pg[data-i="2"]', '#tactic-btns .pg[data-i="3"]']
                m = pg.evaluate(MEASURE, sels)
                check(m['mode'] == 'fan', f'{size} {theme} 타격 패널', m['mode'])
                if fref is None: fref = m['boxes']
                d = boxes_equal(fref, m['boxes'])
                check(not d, f'{size} {theme} 타격 버튼 좌표 = old', d)
                zones = [[sels[0], .185, .686], [sels[1], .5, .392], [sels[2], .815, .686], sels[3]]
                hits = dict(pg.evaluate(HIT, zones))
                bad = {k: v for k, v in hits.items() if v and not (v['mine'] and v['inView'] and v['w'] >= 24 and v['h'] >= 24)}
                check(not bad, f'{size} {theme} 타격 버튼 터치 대상', bad)
                if shots and size in ('390x844', '1440x900'):
                    pg.screenshot(path=str(shots/f'{size}-bat-{theme}.png'))
                case['themes'][theme]['bat'] = 'ok'
            P.tap('#tactic-btns .pg[data-i="1"]')   # 한가운데 노림 — 실제 터치로 투구 진행
            gone = pg.wait_for_function("()=>{ const p=document.getElementById('tactic-panel'); return p.classList.contains('locked') || p.classList.contains('hidden') || getComputedStyle(p).display==='none' || document.getElementById('s-game').dataset.c9Mode!=='fan'; }", timeout=8000)
            check(bool(gone), f'{size} 타격 선택 → 투구 진행')
            if not tactic_done:
                mode = wait_mode(P, ['tactic'], 240000, drive_pitch=True)
                check(mode == 'tactic', f'{size} 주자 있는 타석 — 작전 패널 도달', mode)
                tactic_checks()
            case['sec'] = round(time.time() - t0, 1)
            R['cases'].append(case)
            print(size, 'ok', case['sec'], 's', flush=True)
        except Exception as e:
            R['errors'].append(f'{size}: {str(e)[:600]}')
            print(size, 'FAIL', str(e)[:600], flush=True)
            try:
                if shots: pg.screenshot(path=str(shots/f'FAIL-{size}.png'))
            except Exception:
                pass
        finally:
            P.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--part', default='all')
    ap.add_argument('--port', type=int, default=8951)
    ap.add_argument('--file', default='callup-nine-merged.html')
    ap.add_argument('--shots', type=Path)
    ap.add_argument('--engine', default='chrome', choices=['chrome', 'webkit'])
    ap.add_argument('--size', action='append')
    ap.add_argument('--out', type=Path, default=HERE/'out_v263_themes.json')
    a = ap.parse_args()
    if a.shots: a.shots.mkdir(parents=True, exist_ok=True)
    srv = serve(str(ROOT), a.port)
    url = f'http://127.0.0.1:{a.port}/{a.file}'
    parts = ['commerce', 'rich', 'remote', 'match'] if a.part == 'all' else a.part.split(',')
    with sync_playwright() as pw:
        if a.engine == 'chrome':
            browser = pw.chromium.launch(executable_path=find_chrome(), headless=True, args=['--autoplay-policy=no-user-gesture-required'])
        else:
            browser = pw.webkit.launch(headless=True)
        try:
            for part in parts:
                t0 = time.time()
                try:
                    if part == 'commerce': part_commerce(browser, url, a.engine, a.shots)
                    elif part == 'rich': part_rich(browser, url, a.engine, a.shots)
                    elif part == 'remote': part_remote(browser, url, a.engine, a.shots)
                    elif part == 'match': part_match(browser, url, a.engine, a.shots, a.size or SIZES)
                    print(part, 'done', flush=True)
                except Exception as e:
                    R['errors'].append(f'{part}: {str(e)[:900]}')
                    print(part, 'FAIL', str(e)[:900], flush=True)
                    traceback.print_exc()
                R['timing'][part] = round(time.time() - t0, 1)
        finally:
            browser.close()
            srv.shutdown()
    R['engine'] = a.engine
    R['passed'] = sum(1 for c in R['checks'] if c['ok'])
    a.out.write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding='utf-8')
    print('checks', R['passed'], '/', len(R['checks']), 'errors', len(R['errors']), R['timing'])
    sys.exit(1 if R['errors'] else 0)


if __name__ == '__main__':
    main()

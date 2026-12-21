"""Run the local shop exercise in a disposable Chrome profile.
Usage: python -B qa/commerce.py [CALLUP9-Themes-v257.html]
Requires Chrome and Python Playwright. Nothing connects to a real account.
"""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
CAT = json.loads((ROOT.parent / 'themes.json').read_text(encoding='utf-8'))
THEMES = {t['id']:t for t in CAT['themes']}
PAID = [t for t in CAT['themes'] if t['price']]
CHOICE = '#c9t-viewer [data-act="choose"]'
DIALOG = '.gdlg-wrap:not([data-closing])'
READ = """() => {
  const saved = JSON.parse(localStorage.getItem(SAVE_KEY))
  const pick = p=>({points:p.points,theme:p.settings.uiTheme,paid:p.ownedUiThemes})
  return {now:pick(G.player),saved:pick(saved.player),layout:$('s-game').dataset.layout,
          kit:$('s-game').dataset.kit,shop:G.season?.stats?.shop||0,version:saved.v}
}"""


def run(browser, game, result):
    ctx = browser.new_context(offline=True,has_touch=True,is_mobile=True,
                              device_scale_factor=2,viewport=dict(width=390,height=844))
    page = ctx.new_page()
    page.set_default_timeout(30000)
    page.set_default_navigation_timeout(90000)
    page.on('pageerror',lambda err:result['errors'].append(str(err)[:350]))

    def tap(selector):
        before = page.evaluate('window.realClicks')
        page.locator(selector).tap()
        page.wait_for_function('before => window.realClicks > before',arg=before)
        result['taps'] += 1

    def start(reload=False):
        if reload:
            page.reload(wait_until='domcontentloaded')
        else:
            page.goto(game.as_uri(),wait_until='domcontentloaded')
        page.evaluate("""async () => {
          if(Api.mode!=='local') throw Error('Expected the offline demo')
          TapGate.disable()
          await startGame()
          goScreen('shop')
          window.realClicks=0
          document.addEventListener('click',e=>{if(e.isTrusted)window.realClicks++},true)
        }""")
        tap('#shop-cats button:has-text("경기 UI")')
        page.locator('#c9t-shop').wait_for()
        assert page.locator('[data-c9t-shop]').count()==5

    def money(n):
        return f'{n:,}P'

    def state(label):
        data=page.evaluate(READ)
        expected={'points':balance,'paid':list(owned),'theme':active}
        assert data['now']==data['saved']==expected, (label,expected,data)
        assert data['layout']==active and data['kit']==THEMES[active]['kit'] and data['version']==111,data
        if initial_shop is not None:
            assert data['shop']==initial_shop+len(owned),data
        result['checks'].append(dict(step=label,**expected))

    def tile(t):
        return '[data-c9t-shop="'+t['id']+'"]'

    def button(theme,owned=False):
        page.locator('#c9t-viewer[data-theme="'+theme+'"]').wait_for()
        assert page.locator('#c9t-heading').inner_text()==THEMES[theme]['name']
        assert page.locator(CHOICE).get_attribute('data-buy')==('false' if owned else 'true')

    def checkout(t):
        tap(tile(t))
        button(t['id'])
        assert money(t['price']) in page.locator(CHOICE).inner_text()
        tap(CHOICE)

    def dialog(title):
        page.locator(DIALOG+' .gdlg-t').wait_for()
        assert page.locator(DIALOG+' .gdlg-t').inner_text()==title, page.locator(DIALOG).inner_text()
        return page.locator(DIALOG+' .gdlg-m').inner_text()

    def select_free(target):
        page.evaluate("openSettings()")
        tap('[data-c9t-settings="'+active+'"]')
        for _ in THEMES:
            if page.locator('#c9t-viewer').get_attribute('data-theme')==target:
                break
            tap('#c9t-viewer [data-act="next"]')
        button(target,True)
        tap(CHOICE)
        page.locator('[data-c9t-settings="'+target+'"]').wait_for()
        tap('#profile-modal .pf-x')
        # v257 closeModalFx keeps #pf-body during its exit transition.
        page.locator('#pf-body').wait_for(state='detached')

    try:
        start()
        balance,owned,active=20000,[],'old'
        initial_shop = page.evaluate("Season.current()?.status==='active'?Season.state().stats.shop:null")
        state('fresh')
        # v263: 5종 합계(61,000P)가 신규 지급 20,000P 보다 크다 — 이 흐름은 별도 테스트 계정(합계만큼)으로 돈다
        balance=sum(t['price'] for t in PAID)
        page.evaluate('n=>{G.player.points=n;saveGame()}',balance)
        state('test account')
        for t in PAID:
            sel='#c9t-shop [data-line="'+t['line']+'"] '+tile(t)
            label=page.locator(sel).inner_text()
            assert t['name'] in label and money(t['price']) in label,label

        first=PAID[0]
        checkout(first)
        dialog('경기 UI 테마 구매')
        tap(DIALOG+' #gc-no')
        state('cancelled')

        # Simulate a shortfall without touching any player's real profile.
        page.evaluate('n=>G.player.points=n',first['price']-1)
        checkout(first)
        text=dialog('포인트 부족')
        assert money(first['price']) in text and money(first['price']-1) in text,text
        assert page.evaluate('G.player.points')==first['price']-1
        tap(DIALOG+' button')
        page.evaluate('n=>G.player.points=n',balance)
        state('insufficient funds')

        for i,t in enumerate(PAID):
            key=t['id']
            checkout(t)
            text=dialog('경기 UI 테마 구매')
            assert t['name'] in text and money(t['price']) in text and money(balance-t['price']) in text,text
            tap(DIALOG+' #gc-yes')
            assert t['name'] in dialog('구매 완료')
            balance -= t['price']
            owned.append(key)
            state('purchased '+key)
            if i==0:
                tap(DIALOG+' #gc-no')
                state('declined immediate application')
                tap(tile(t))
                button(key,True)
                assert page.locator(CHOICE).inner_text()=='테마 적용'
                tap(CHOICE)
            else:
                tap(DIALOG+' #gc-yes')
            active=key
            state('applied '+key)
            tap(tile(t))
            button(key,True)
            assert page.locator(CHOICE).is_disabled()
            tap('#c9t-viewer [data-act="close"]')
            state('reopened '+key)
            print(t['name'],money(balance),flush=True)

        start(reload=True)
        state('restored purchases')
        for t in PAID:
            assert ('적용 중' if t['id']==active else '보유') in page.locator(tile(t)).inner_text()
        for key in ('drive','old'):
            select_free(key)
            active=key
            state('free '+key)
        result['purchases']=len(owned)
        result['finalPoints']=balance
        result['missionChecks']=initial_shop is not None
        assert balance==0
        # Reset only the in-memory browser context used here.
        assert page.evaluate("async()=>Api.mode==='local' && (await Api.resetProfile()).ok")
        start(reload=True)
        balance,owned,active=20000,[],'old'
        state('reset')
    finally:
        ctx.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game',nargs='?',type=Path,default=ROOT.parent/'CALLUP9-Themes-v257.html')
    args=parser.parse_args()
    game=args.game.resolve(strict=True)
    result=dict(bytes=game.stat().st_size,sha256=hashlib.sha256(game.read_bytes()).hexdigest(),
                size='390x844',taps=0,errors=[],checks=[])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        try:
            run(browser, game, result)
        finally:
            browser.close()
    if result['errors']:
        raise AssertionError(result['errors'])
    (ROOT/'commerce.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print('PASS',result['purchases'],'purchases,',result['taps'],'trusted taps,',len(result['checks']),'checks')


if __name__=='__main__':
    main()

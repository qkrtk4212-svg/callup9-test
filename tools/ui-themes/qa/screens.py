"""Offline settings, preview and deep-link checks with a new profile per viewport."""
from pathlib import Path
from hashlib import sha256
import json,sys
from playwright.sync_api import sync_playwright

HERE=Path(__file__).resolve().parent
target=HERE.parent/'CALLUP9-Themes-v257.html'
catalog=json.loads((HERE.parent/'themes.json').read_bytes())
names={t['id']:t['name'] for t in catalog['themes']}
def scene(browser,w,h):
    page=browser.new_page(viewport={'width':w,'height':h},offline=True,is_mobile=w<1000,has_touch=True)
    page.set_default_timeout(5000)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    def tap(sel):
        page.locator(sel).tap()
        page.wait_for_timeout(140)
    def capture(label):
        page.wait_for_timeout(260)
        page.screenshot(path=HERE/f'{w}-{label}.png',scale='css',timeout=15000)
    try:
        page.goto(target.as_uri(),wait_until='domcontentloaded',timeout=65000)
        page.evaluate("async()=>{TapGate.disable();await startGame();goScreen('lobby');openSettings()}")
        page.wait_for_timeout(480)
        page.locator('#c9t-setting').evaluate("x=>x.scrollIntoView({block:'center'})")
        capture('settings')
        assert page.locator('[data-c9t-settings]').get_attribute('data-c9t-settings')=='old'
        tap('[data-c9t-settings]')
        capture('viewer')
        viewer=page.locator('#c9t-viewer')
        assert viewer.evaluate('(e)=>e.scrollWidth<=e.clientWidth+1 && e.scrollHeight<=e.clientHeight+2')
        assert page.locator('[data-act=choose]').is_disabled()
        for idx,k in enumerate(names):
            if idx:tap('[data-act=next]')
            assert viewer.get_attribute('data-theme')==k
            assert viewer.locator('h2').inner_text()==names[k]
            assert page.evaluate("G.player.settings.uiTheme")=='old'
        tap('[data-act=next]')
        tap('[data-act=next]')
        tap('[data-act=choose]')
        assert page.evaluate("G.player.settings.uiTheme")=='drive'
        assert page.locator('[data-c9t-settings]').get_attribute('data-c9t-settings')=='drive'
        tap('[data-c9t-settings]')
        tap('[data-act=next]')
        tap('[data-act=choose]')
        capture('shop-preview')
        assert page.locator('#s-shop.on').count()
        assert viewer.get_attribute('data-theme')=='oldnavy'
        assert viewer.locator('[data-act=choose]').inner_text()=='구매하기 · '+format(catalog['themes'][2]['price'],',')+'P'
        assert page.evaluate("G.player.settings.uiTheme")=='drive'
        tap('[data-act=close]')
        capture('shop')
        assert page.locator('[data-c9t-shop]').count()==5
        assert page.locator('#shop-cats .act').inner_text()=='경기 UI'
        assert page.locator('#c9t-shop').evaluate("e=>e.scrollWidth<=e.clientWidth+1")
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        tap('[data-c9t-shop="arcade"]')
        assert viewer.get_attribute('data-theme')=='arcade'
        page.keyboard.press('Escape')
        viewer.wait_for(state='detached')
        tap('#shop-cats button:first-child')
        assert page.locator('#shop-body').get_attribute('data-shop-cat')=='stadium'
        assert not errors,errors
        return dict(size=f'{w}x{h}',titles=7,shop=5,settings=True,errors=errors)
    except BaseException:
        print(w,errors)
        capture('error')
        raise
    finally:
        page.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome',headless=True)
        out=[]
        for w,h in [(390,844),(320,568),(710,800),(1440,900)]:
            if len(sys.argv)>1 and str(w) not in sys.argv:continue
            out.append(scene(b,w,h))
            print(out[-1],flush=True)
        b.close()
        if len(out)==4:
            (HERE/'screens.json').write_text(json.dumps({'build':sha256(target.read_bytes()).hexdigest(),'checks':out},indent=2),encoding='utf8')

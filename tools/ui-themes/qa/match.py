"""Run an offline, seeded pitching scene in Chrome. Usage: python -B qa/match.py [game.html]
Requires Playwright and Chrome. Every size gets a fresh profile in an isolated browser context.
"""
import argparse
import hashlib
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
KITS = dict(old='drive', drive='drive', oldnavy='heritage', heritage='heritage',
            classic='classic', carbon='carbon', arcade='arcade')
PAID = [k for k in KITS if k not in ('old', 'drive')]

# CSS-pixel boxes from the v257 fixture. 390x844 includes the 21 controls
# and HUD elements from aligned/_test/scene.json, plus the field and menu.
BASE = {
    '390x844': {
        '#game-hud': [12, 12, 257.109375, 52],
        '.hud-inn': [132.046875, 16, 91.0625, 21],
        '.hud-cnt': [132.046875, 43.5, 91.0625, 12],
        '.hud-row': [21, 16, 109.046875, 21],
        '.c9-face': [13, 613, 32, 32],
        '.c9-player-role': [50, 610.5, 26, 15],
        '.c9-player-name': [81, 610, 73, 16],
        '.c9-player-stat': [50, 627, 104, 13],
        '.c9-stam': [50, 691, 104, 4],
        '#c9-context': [10, 607, 156, 92],
        '#c9-history': [12, 705, 145, 43],
        '#c9-history-more': [12, 705, 145, 19],
        '#c9-history-list': [12, 728, 145, 20],
        '.ptk': [199.921875, 560, 53.265625, 26],
        '.ptk:nth-child(2)': [257.1875, 560, 88.875, 26],
        '.ptpow': [231, 660, 84, 84],
        '.ptibb': [168, 708, 58, 38],
        '.ptc': [168, 574, 210, 132],
        '#tactic-sub-btn': [320, 708, 58, 38],
        '#cw-wrap': [12, 756, 366, 78],
        '#c9-live-label button': [346, 760, 28, 26],
        '#field-canvas': [0, 0, 390, 844],
        '#c9-menu-toggle': [326, 12, 52, 52],
    },
    '710x800': {
        '#game-hud': [12, 12, 257.109375, 52],
        '.hud-inn': [132.046875, 16, 91.0625, 21],
        '.hud-cnt': [132.046875, 43.5, 91.0625, 12],
        '.hud-row': [21, 16, 109.046875, 21],
        '.c9-face': [17, 617, 32, 32],
        '.c9-player-role': [54, 614.5, 26, 15],
        '.c9-player-name': [85, 614, 85, 16],
        '.c9-player-stat': [54, 631, 116, 13],
        '.c9-stam': [228, 647, 116, 4],
        '#c9-context': [14, 611, 342, 44],
        '#c9-history': [12, 661, 342, 43],
        '#c9-history-more': [12, 661, 342, 19],
        '#c9-history-list': [12, 684, 342, 20],
        '.ptk': [459.921875, 516, 53.265625, 26],
        '.ptk:nth-child(2)': [517.1875, 516, 88.875, 26],
        '.ptpow': [491, 616, 84, 84],
        '.ptibb': [428, 664, 58, 38],
        '.ptc': [428, 530, 210, 132],
        '#tactic-sub-btn': [580, 664, 58, 38],
        '#cw-wrap': [12, 712, 686, 78],
        '#c9-live-label button': [666, 716, 28, 26],
        '#field-canvas': [0, 0, 710, 800],
        '#c9-menu-toggle': [646, 12, 52, 52],
    },
    '320x568': {
        '#game-hud': [12, 12, 240, 52],
        '.hud-inn': [114.9375, 16, 91.0625, 21],
        '.hud-cnt': [114.9375, 43.5, 91.0625, 12],
        '.hud-row': [21, 16, 91.9375, 21],
        '.c9-face': [13, 277, 30, 32],
        '.c9-player-role': [48, 277, 22.171875, 12],
        '.c9-player-name': [48, 291, 38, 32],
        '.c9-player-stat': [13, 325, 73, 13],
        '.c9-stam': [13, 415, 73, 4],
        '#c9-context': [10, 274, 86, 149],
        '#c9-history': [12, 429, 80, 43],
        '#c9-history-more': [12, 429, 80, 19],
        '#c9-history-list': [12, 452, 80, 20],
        '.ptk': [129.921875, 284, 53.265625, 26],
        '.ptk:nth-child(2)': [187.1875, 284, 88.875, 26],
        '.ptpow': [161, 384, 84, 84],
        '.ptibb': [98, 432, 58, 38],
        '.ptc': [98, 298, 210, 132],
        '#tactic-sub-btn': [250, 432, 58, 38],
        '#cw-wrap': [12, 480, 296, 78],
        '#c9-live-label button': [276, 484, 28, 26],
        '#field-canvas': [0, 0, 320, 568],
        '#c9-menu-toggle': [256, 12, 52, 52],
    },
    '1440x900': {
        '#game-hud': [24, 22, 287.9624938964844, 58.24000549316406],
        '.hud-inn': [158.45249938964844, 26.479999542236328, 101.99000549316406, 23.520000457763672],
        '.hud-cnt': [158.45249938964844, 57.279998779296875, 101.99000549316406, 13.44000244140625],
        '.hud-row': [34.08000183105469, 26.479999542236328, 122.13249206542969, 23.520000457763672],
        '.c9-face': [32, 714, 38, 38],
        '.c9-player-role': [75, 711.5, 27.84375, 17],
        '.c9-player-name': [107.84375, 711, 110.15625, 18],
        '.c9-player-stat': [75, 730, 143, 15],
        '.c9-stam': [285, 748.5, 143, 5],
        '#c9-context': [28, 707, 414, 52],
        '#c9-history': [26, 765, 414, 47],
        '#c9-history-more': [26, 765, 414, 21],
        '#c9-history-list': [26, 790, 414, 22],
        '.ptk': [850.38623046875, 634.8800048828125, 66.04937744140625, 32.239990234375],
        '.ptk:nth-child(2)': [921.3956298828125, 634.8800048828125, 110.2049560546875, 32.239990234375],
        '.ptpow': [888.923095703125, 758.8800048828125, 104.1600341796875, 104.15997314453125],
        '.ptibb': [810.8031005859375, 818.3999633789062, 71.91998291015625, 47.12005615234375],
        '.ptc': [810.8031005859375, 652.239990234375, 260.4000244140625, 163.67999267578125],
        '#tactic-sub-btn': [999.2830810546875, 818.3999633789062, 71.9200439453125, 47.12005615234375],
        '#cw-wrap': [24, 824, 720, 68],
        '#c9-live-label button': [712, 828, 28, 26],
        '#field-canvas': [0, 0, 1440, 900],
        '#c9-menu-toggle': [1364, 22, 52, 58],
    },
}

BOOT = """async () => {
  let state = 257;
  const random = Math.random;
  Math.random = () => (state=(Math.imul(1664525,state)+1013904223)>>>0)/4294967296;
  window.restoreRandom = () => { Math.random=random };
  TapGate.disable();
  await startGame();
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
  window.trustedTaps=0;
  document.addEventListener('click', e=>{if(e.isTrusted)window.trustedTaps++},true);
}"""
SYNC = """([id,paid]) => {
  G.player.ownedUiThemes=paid;
  G.player.settings=G.player.settings || {};
  G.player.settings.uiTheme=id;
  return window.C9Themes.sync();
}"""
READ = """selectors => {
  const g=document.querySelector('#s-game');
  const boxes=selectors.map(sel=>{
    const e=g.querySelector(sel);
    if (!e || !e.checkVisibility({checkVisibilityCSS:true,checkOpacity:true})) return [sel,null];
    const {x,y,width,height}=e.getBoundingClientRect();
    return [sel,[x,y,width,height]];
  });
  return {layout:g.dataset.layout,kit:g.dataset.kit,menu:!!document.querySelector('#dv-skins'),
          mode:g.dataset.c9Mode,boxes:Object.fromEntries(boxes)};
}"""


def verify(page, size, theme, geometry=True):
    baseline = BASE[size] if geometry else {}
    state = page.evaluate(READ, list(baseline))
    if (state.get('layout'), state.get('kit'), state['menu'], state.get('mode')) != (
            theme, KITS[theme], False, 'pitch'):
        raise AssertionError((size, theme, {k:v for k,v in state.items() if k != 'boxes'}))
    for selector, expected in baseline.items():
        actual = state['boxes'][selector]
        if not actual or any(abs(a-b) > 0.01 for a,b in zip(expected,actual)):
            raise AssertionError((size, theme, selector, expected, actual))


def run(browser, game, size, result):
    w,h = map(int, size.split('x'))
    ctx = browser.new_context(offline=True,has_touch=True,is_mobile=w<1000,
                              device_scale_factor=2 if w<1000 else 1,viewport=dict(width=w,height=h))
    page = ctx.new_page()
    page.set_default_timeout(5000)
    page.on('pageerror',lambda err:result['errors'].append(f'{size}: {str(err)[:300]}'))

    def tap(selector):
        count = page.evaluate('trustedTaps')
        page.locator(selector).first.tap()
        page.wait_for_function('n=>trustedTaps>n',arg=count,timeout=3000)
        result['taps'] += 1

    try:
        # Old design switcher and URL shortcuts must not unlock a shop theme.
        page.goto(game.as_uri()+'?skin=arcade',wait_until='domcontentloaded',timeout=85000)
        page.evaluate(BOOT)
        page.locator('#tactic-panel:not(.locked):not(.hidden) #tactic-btns .ptpow').wait_for(timeout=40000)
        page.evaluate('document.fonts.ready')
        page.wait_for_timeout(400)
        page.evaluate(FIXTURE)
        page.wait_for_timeout(1000)
        verify(page,size,'old')
        tap('#c9-menu-toggle')
        page.locator('#c9-menu-toggle[aria-expanded="true"]').wait_for()
        verify(page,size,'old',False)
        tap('#c9-menu-toggle')
        page.locator('#c9-menu-toggle[aria-expanded="true"]').wait_for(state='detached')
        tap('#hud-r1')
        tap('#live-sb .lsb-x')
        page.locator('#live-sb .lsb-x').wait_for(state='detached')
        for locked in PAID + ['unknown']:
            page.evaluate(SYNC,[locked,[]])
            verify(page,size,'old',False)
        for theme,kit in KITS.items():
            page.evaluate(SYNC,[theme,PAID])
            page.wait_for_timeout(240)
            verify(page,size,theme)
            for index in (1,2):
                button = '#tactic-btns .ptk:nth-child('+str(index)+')'
                tap(button)
                page.locator(button+'[aria-pressed="true"]').wait_for()
            for value in ('true','false'):
                tap('#tactic-btns .ptpow')
                page.locator('#tactic-btns .ptpow[aria-pressed="'+value+'"]').wait_for()
            verify(page,size,theme)
            result['cases'].append(dict(size=size,theme=theme,kit=kit,boxes=len(BASE[size]),
                                        postTapBoxes=len(BASE[size]),pitchTaps=2,powerTaps=2))
        print(size,len(KITS),'themes passed',flush=True)
    finally:
        ctx.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game',nargs='?',type=Path,default=ROOT.parent/'CALLUP9-Themes-v257.html')
    parser.add_argument('--size',action='append',choices=list(BASE))
    args=parser.parse_args()
    game=args.game.resolve(strict=True)
    report=dict(bytes=game.stat().st_size,sha256=hashlib.sha256(game.read_bytes()).hexdigest(),
                sizes=args.size or list(BASE),taps=0,errors=[],cases=[])
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        for size in report['sizes']:
            try:
                run(browser,game,size,report)
            except Exception as exc:
                report['errors'].append(f'{size}: {str(exc)[:550]}')
                print(report['errors'][-1],flush=True)
        browser.close()
    report['boxComparisons']=sum(c['boxes']+c['postTapBoxes'] for c in report['cases'])
    (ROOT/'match.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    print(len(report['cases']),'cases',report['boxComparisons'],'geometry checks',
          report['taps'],'trusted taps',len(report['errors']),'errors')
    if report['errors']:
        raise SystemExit(1)


if __name__=='__main__':
    main()

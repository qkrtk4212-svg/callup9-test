"""v265: 장비 V24 를 ws_v265 소스에 이식. 시험 전용(try6Store·데모 덱·오프닝 생략·시험 경기·CSP) 제외."""
import sys, re, json
from pathlib import Path
WS = Path(sys.argv[1]); LAB = Path('C:/CALLUP9_CHARACTER/working/gearlab24'); OUT = Path('C:/CALLUP9_CHARACTER/output/gearlab24')
sys.path.insert(0, str(LAB/'ui'))
import gear_catalog as GC

def rd(p): return Path(p).read_text(encoding='utf-8')
def wr(p, t): Path(p).write_text(t, encoding='utf-8', newline='')
def rep(t, a, b, n=1):
    assert t.count(a) == n, (t.count(a), a[:100]); return t.replace(a, b)

# 1) 엔진 수정: 파일·줄 단위(같은 포구 코드가 여러 곳이라 일괄 치환 금지)
E = {
 'src/03-ui.js': {
  3173: ("costume:[['classic','반팔 유니폼'],['jacket','재킷'],['cap','모자']]",
         "costume:[['full','전신'],['hair','헤어스타일'],['cap','모자'],['face','안경'],['classic','반팔 유니폼'],['jacket','재킷']]"),
  3174: ("costume:'classic'", "costume:'full'"),
  3244: (".join('');", ".join(''); if(window.TrialShop) TrialShop.mount();"),
  3313: ('상의(반팔 유니폼 · 재킷)를 장착하면 <b>우리 팀 선수 전원</b>이 그 세트를 입고 경기에 나갑니다. 모자는 상의 세트의 것이 기본이며, 따로 장착하면 바뀝니다.',
         '반팔 유니폼과 재킷은 <b>팀 전체</b>에 적용됩니다. 모자는 따로 바꿀 수 있습니다. 전신 코스튬을 입은 선수는 코스튬이 우선합니다.'),
  3314: ('장비는 <b>상의를 장착한 상태</b>에서 경기에 보입니다. 장착하지 않은 부위는 상의 세트의 기본 장비를 씁니다.',
         '구단 장비는 <b>상의 착용 시</b> 적용됩니다. 배트·글러브·포수 장비의 전체 탭에서는 상의 없이도 포지션 장비를 무료로 써 볼 수 있습니다.'),
  3316: ('<div class="shop-clubs">', '''`;
  if(cat==='costume' && ['full','hair','face'].includes(sub))return TrialShop.costumes(tabs,sub);
  const withClubs=tabs+`<div class="shop-clubs">'''),
  3322: ('class="shop-card wear-card"', 'class="shop-card wear-card" data-product="${p.id}"'),
  3326: ('note+tabs+', "(sub==='cap'?TrialShop.capNote():note)+withClubs+TrialShop.equipment(cat,sub,_shopClub)+"),
  3376: ('el.dataset.shopKey=key;', 'el.dataset.shopKey=key; if(window.TrialShop) TrialShop.mount();'),
  4647: ('G.activePool = key;', 'G.activePool = key; if(window.Try6) Try6.refresh();'),
 },
 'src/06-render.js': {
  894: ('const c9RosterByActor = new WeakMap();', 'const c9RosterByActor = new WeakMap(), trialRoster = new WeakMap();'),
  896: ('const card=source?._card || source;', 'const card=source?._card || source; trialRoster.set(a,card);'),
  1482: ('const pose=actorPackPose(a,role);', 'const pose=Try6.pose(a,role,actorPackPose(a,role));'),
  1485: ('&&!actorIsRival(a,role))', '&&!actorIsRival(a,role)&&!Try6.full(a,role,fr))'),
  1533: ('c9DrawPlayerCell(ctx,cardCell?.image??im,cardCell?.frame??fr,dx,dy,g,_lblView?.z || 1);',
         '''const trialCell=Try6.cell(im,fr,cardCell,a,role);
  c9DrawPlayerCell(ctx,trialCell?.image??cardCell?.image??im,trialCell?.frame??cardCell?.frame??fr,dx,dy,g,_lblView?.z || 1);
  if(trialCell?.glow) Try6.drawEffect(ctx,trialCell.glow,dx,dy,g);'''),
  2524: ('for(const a of list){ drawSprite(a, a._role); }', 'for(const a of list){ drawSprite(a, a._role); }\n  Try6.fireLayer(ctx);'),
  2550: ('if(!a._lbl) continue;', 'if(!a._lbl || (a===SC.batter && Try6.trailVisible())) continue;'),
  3026: ('SC.ball._held = null;', 'if(!seam) Try6.flight();\n  SC.ball._held = null;'),
  3385: ('SC.ball._held = a;', 'SC.ball._held = a; Try6.caught(a);'),
  3392: ('SC.ball._held = a;', 'SC.ball._held = a; Try6.caught(a);'),
  4096: ('inPlay=false,opt){', 'inPlay=false,opt,trialFair=false){'),
  4192: ("if(!inPlay) gameSfx(", "if(willSwing && (inPlay || trialFair) && !_o.foul && !_o.hbp) Try6.contact(SC.batter);\n  if(!inPlay) gameSfx("),
  4288: ('animatePitch(willSwing,opt){return animatePackPitch(willSwing,true,false,opt);',
         'animatePitch(willSwing,opt,trialFair){return animatePackPitch(willSwing,true,false,opt,trialFair);'),
  4496: ("gameSfx('catch');", "Try6.caught(fielder); gameSfx('catch');"),
  4698: ("gameSfx('catch');", "Try6.caught(fielder); gameSfx('catch');"),
  5168: ("gameSfx('catch',", "Try6.caught(f); gameSfx('catch',"),
  5193: ("gameSfx('catch',", "Try6.caught(f); gameSfx('catch',"),
  5852: ("playAct(cutoff,", "Try6.caught(cutoff); playAct(cutoff,"),
  6344: ('event._finalPitchOpt);', 'event._finalPitchOpt,Try6.fair(event));'),
 }}
for f, edits in E.items():
    p = WS/f; lines = rd(p).split('\n')
    for n, (a, b) in edits.items():
        assert lines[n-1].count(a) == 1, (f, n, lines[n-1][:160]); lines[n-1] = lines[n-1].replace(a, b)
    wr(p, '\n'.join(lines))

# 2) GearUI: 시험 저장소 → 실제 세이브(G.player.gear24). 값 없으면 미장착. 체험 샘플 제거.
ui = rd(LAB/'ui/ui.js')
ui = rep(ui, "for(const id of Array.isArray(o?.[pos])?o[pos]:samples[pos])", "for(const id of Array.isArray(o?.[pos])?o[pos]:[])")
ui = re.sub(r"const samples=\{[^\n]*\};\n", "", ui)
ui = rep(ui, "const storageKey='callup9.gear20.trial.v1';\n", "")
ui = rep(ui, "try{const raw=JSON.parse(W.localStorage.getItem(storageKey));if(raw?.v===1){equipped=restore(raw.gear);if(positions.includes(raw.pos))pos=raw.pos;version=1}}\ncatch(_){stored=false}\n",
 """// v265: 실제 세이브 G.player.gear24 = {v:1,pos,gear:{P:[ids],...}}. 불러오기로 객체가 바뀌면 다시 읽는다.
let synced;
function sync(){
 const P=typeof G!=='undefined'&&G.player;if(!P)return;
 if(P.gear24===synced)return;
 synced=P.gear24;const raw=P.gear24;
 equipped=restore(raw&&raw.v===1?raw.gear:null);
 if(raw&&positions.includes(raw.pos))pos=raw.pos;
 version++;
}
""")
ui = rep(ui, "const items=(who,role)=>visible(who,role,equipped[who]);", "const items=(who,role)=>{sync();return visible(who,role,equipped[who])};")
ui = rep(ui, " try{W.localStorage.setItem(storageKey,JSON.stringify({v:1,pos:who,gear}));stored=true}catch(_){stored=false}\n",
 " try{const P=G.player;P.gear24={v:1,pos:who,gear};synced=P.gear24;saveGame();stored=true}catch(_){stored=false}\n")
ui = rep(ui, "function set(who,id,on=true){\n if(!allowed(who,id))return false;", "function set(who,id,on=true){\n sync();if(!allowed(who,id))return false;")
ui = rep(ui, "function clear(who){\n if(!positions.includes(who))return false;", "function clear(who){\n sync();if(!positions.includes(who))return false;")
ui = re.sub(r"W\.addEventListener\('storage',e=>\{.*?\n\}\);\n", "", ui, flags=re.S)
ui = rep(ui, "function inspect(id,anchor,actionLabel,action){\n const item", "function inspect(id,anchor,actionLabel,action){\n sync();const item")
ui = rep(ui, "open=(which='shop',p=pos,id)=>{\n if(!dialog)make();", "open=(which='shop',p=pos,id)=>{\n sync();if(!dialog)make();")
assert 'localStorage' not in ui and 'samples' not in ui and 'trial.v1' not in ui
# gear_catalog.panel() 는 ui.js 를 파일에서 읽으므로 같은 절차를 여기서 재현(원본 파일은 건드리지 않는다)
copy = json.loads(GC.COPY.read_bytes()); art = json.loads(GC.DETAIL.read_bytes())
trial = set(re.findall(r"^ \['(\w+)','[^']+','\w+'\]", ui, re.M)); assert len(trial) == 20
legacy = set(json.loads((LAB/'game/legacy-products.json').read_bytes())); assert len(legacy) == 168
assert trial == set(copy['trial']) and legacy == set(copy['legacy']) and set(art) == trial | legacy
data = {'trial': copy['trial'], 'legacy': copy['legacy'], 'art': {k: art[k] for k in sorted(trial | legacy)}}
payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
ui_js = rd(LAB/'ui/item.js') + '\n' + rep(ui, '/*SHOP_COPY*/', payload)
assert copy['trial']['knight'].startswith('별똥별을 쫓아')

# 3) Try6: 시험 경기·데모 덱·오프닝 생략·try6Store 제거. 장비 바(시험 경기 버튼 없음)만 상점·덱에 단다.
g = rd(LAB/'game/game.js')
g = rep(g, "<button type=\"button\" class=\"lab-run\" disabled>시험 경기</button>", "")
g = rep(g, "    bar.querySelector('.lab-run').onclick=()=>launch();\n", "")
a = g.index("  function running(){"); b = g.index("  async function init(){"); c = g.index("  if(document.readyState==='loading')")
g = g[:a] + """  function running(){return !!gamePlaying}
  // v265: 경기 시작·끝에 남은 효과를 비운다(스킵·공수 교대는 각 함수가 따로 끊는다).
  function reset(){loose=false;fire=null;grab=null;readySince=null;cache.clear();}
  async function init(){
    install('shop',by('shop-cats'));install('deck',document.querySelector('#s-deck .deck-selector-bar'));
    window.addEventListener('gear-change',refreshCache);
    window.addEventListener('gear-close',refresh);
    new MutationObserver(refresh).observe(by('s-deck'),{attributes:true,attributeFilter:['class']});
    new MutationObserver(()=>{if(by('s-game').classList.contains('on'))reset()}).observe(by('s-game'),{attributes:true,attributeFilter:['class']});
    try{
      await Wear6.ready;
      ready=true;
      refresh();
      for(const [i,pos] of batting.entries()){
        const slot=by('ds-b'+i);if(!slot)continue;
        slot.title=labels[pos]+' · 타자 '+(i+1);
      }
    }catch(e){console.error('Gear24',e)}
  }
""" + g[c:]
g = rep(g, "return Object.freeze({cell,full,contact,caught,flight,fireLayer,drawEffect,trailVisible,fair,frame,pose,position,launch,running,finish,refresh,fireMs});",
        "return Object.freeze({cell,full,contact,caught,flight,fireLayer,drawEffect,trailVisible,fair,frame,pose,position,running,refresh,reset,fireMs});")
for bad in ('try6Store', 'DEMO_USER_FIXTURE', 'startGame', 'lab-loading', 'lab-live', 'launch(', 'finish('):
    assert bad not in g, bad
g = "/* v265: 장비 V24 경기 연결(원본 gearlab24/game/game.js, 시험 경기 부분 제외) */\n" + g

w6 = (OUT/'assets/wear6.js').read_bytes(); assert b'</script' not in w6.lower()
(WS/'src/98-gear24-1wear6.js').write_bytes(w6)
wr(WS/'src/98-gear24-2ui.js', ui_js)
wr(WS/'src/98-gear24-3shop.js', rd(LAB/'game/shop.js'))
wr(WS/'src/98-gear24-4game.js', g)

# 4) CSS: 시험 화면(#lab-loading·#lab-live·#lab-start·#lab-demo·시험 경기 버튼) 규칙 제외
TRIAL = re.compile(r'#lab-(loading|live|start|demo|title|play|msg|shopx)|\.lab-run|\.lab-head|labBreathe')
def strip(css):
    out, i = [], 0
    while i < len(css):
        j = css.find('{', i)
        if j < 0: out.append(css[i:]); break
        sel = css[i:j]
        if sel.strip().startswith('@media') or sel.strip().startswith('@keyframes'):
            depth, k = 1, j+1
            while depth:
                depth += {'{': 1, '}': -1}.get(css[k], 0); k += 1
            if sel.strip().startswith('@keyframes'):
                if not TRIAL.search(sel): out.append(css[i:k])
            else:
                inner = strip(css[j+1:k-1])
                if inner.strip(): out.append(sel + '{' + inner + '}')
            i = k; continue
        k = css.index('}', j) + 1
        parts = [s for s in sel.split(',') if not TRIAL.search(s)]
        if parts: out.append(','.join(parts) + css[j:k])
        i = k
    return ''.join(out)
css = strip(rd(LAB/'game/panel.css')) + '\n' + GC.style()
assert not TRIAL.search(css)
wr(WS/'styles/58-gear24.css', '/* v265: 장비 V24 상점·장비실·상세창 */\n' + css)

# 5) game.html 태그
h = rd(WS/'game.html')
h = rep(h, '<link rel="stylesheet" href="styles/99-c9-themes.css">', '<link rel="stylesheet" href="styles/58-gear24.css">\n<link rel="stylesheet" href="styles/99-c9-themes.css">')
tags = ''.join(f'<script src="src/98-gear24-{n}.js"></script>\n' for n in ('1wear6', '2ui', '3shop', '4game'))
h = rep(h, '<script src="src/99-c9-themes.js"></script>', tags + '<script src="src/99-c9-themes.js"></script>')
h = rep(h, '콜업나인 v264<', '콜업나인 v265<'); h = rep(h, '>v264</div>', '>v265</div>')
wr(WS/'game.html', h)
print('ok', len(ui_js), len(g), len(css))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_opening.py — v20 프로토타입에서 combo(카드플립+스윕) 경로만 뽑아
game.html 의 <iframe class="opening-frame" srcdoc="..."> 를 교체한다.

프로토타입과 달라지는 점
  · 개발 셸(#shell/#bar/#vp) 제거 → 뷰포트는 innerWidth/innerHeight
  · 전환 9종 중 combo 하나만 남김 (나머지 CSS/JS 제거)
  · 에셋 경로를 프로젝트 규칙(assets/asset_NN.webp)으로 치환
  · 대기 상태에서 탭하면 parent.startGame() 호출
"""
import re, html, os

ROOT = os.path.dirname(os.path.abspath(__file__))
PROTO = "/home/claude/opK/callup9-opening-v20.html"

src = open(PROTO, encoding="utf-8").read()
CSS = src.split("<style>")[1].split("</style>")[0]
JS  = src.split("<script>")[1].split("</script>")[0]

# ══════════ 1. CSS 정리 ══════════
CSS = re.sub(r"/\* ══════ 개발 셸.*?/\* ══════ 오프닝 본체 ══════ \*/", "", CSS, flags=re.S)
CSS = CSS.replace(
    "html,body{height:100%;background:#0b0e14;color:#c9d3e4;font-family:var(--ui);overflow:hidden}",
    "html,body{height:100%;width:100%;background:#0a1320;overflow:hidden}")

# combo 이외 전환의 스타일 블록 제거
DROP_BLOCKS = [
    (r"/\* B\. 사선 와이프 — 슬래시 2단 \*/.*?(?=/\* D\. 아이리스 조리개 링 \*/)", ""),
    (r"/\* D\. 아이리스 조리개 링 \*/.*?(?=/\* E\. 임팩트 프레임)", ""),
    (r"/\* E\. 임팩트 프레임.*?(?=/\* F\. 다이아몬드 슬램)", ""),
    (r"/\* F\. 다이아몬드 슬램.*?(?=/\* G\. 레터박스 슬램 \*/)", ""),
    (r"/\* G\. 레터박스 슬램 \*/.*?(?=/\* H\. 플래시 컷 \*/)", ""),
    (r"/\* H\. 플래시 컷 \*/.*?(?=/\* 아이리스 — 원형 조리개 \*/)", ""),
    (r"@property --ir\{[^}]*\}\n", ""),
    (r"/\* 아이리스 — 원형 조리개 \*/\n#iris\{.*?\}\n", ""),
    (r"#streak\{.*?\}\n", ""),
]
for pat, rep in DROP_BLOCKS:
    CSS = re.sub(pat, rep, CSS, flags=re.S)

# ── 먼지 입자 ──
CSS = CSS.replace(".flashes i{",
  "#dust2{position:absolute;inset:0;pointer-events:none;opacity:0}\n"
  "#dust2 i{position:absolute;border-radius:50%;background:rgba(255,246,214,.6);\n"
  "  box-shadow:0 0 5px rgba(255,244,206,.4);will-change:transform,opacity}\n"
  ".flashes i{")

# 루프는 전부 JS 로 옮겼으므로 CSS 쪽 정의는 걷어낸다
for _k in ["#tap.loop{animation:tapPulse 1.06s steps(1,end) infinite}",
           ".tap.loop{animation:tapPulse 1.3s steps(1,end) infinite}",
           "#cam.loop{animation:breathe 9.5s ease-in-out infinite}",
           ".lamp.loop{animation:lampFlick 6.2s ease-in-out infinite}"]:
    CSS = CSS.replace(_k, "")

# ── 타이틀 아이들링 (A 부유 + B 사선 광택 + F 그림자 호흡) ──
CSS = CSS.replace(
  "#logo img{width:100%;height:auto;filter:drop-shadow(0 8px 18px rgba(3,10,26,.6))}",
  "#logo img{width:100%;height:auto;display:block}\n"
  ".logoIn{position:relative;width:100%;filter:drop-shadow(0 9px 16px rgba(3,10,26,.55))}\n"
  ".logoIn.idle{animation:bob 4.6s ease-in-out infinite}\n"
  "@keyframes bob{0%,100%{transform:translateY(0);"
  "filter:drop-shadow(0 9px 16px rgba(3,10,26,.55))}\n"
  "  50%{transform:translateY(-7px);filter:drop-shadow(0 16px 24px rgba(3,10,26,.38))}}\n"
  "/* 로고 알파를 마스크로 써서 글자 안에서만 빛이 지나가게 한다 */\n"
  ".shine{position:absolute;inset:0;pointer-events:none;opacity:0;\n"
  "  -webkit-mask:url(assets/logo.webp) center/contain no-repeat;\n"
  "  mask:url(assets/logo.webp) center/contain no-repeat;\n"
  "  background:linear-gradient(104deg,transparent 41%,rgba(255,255,255,.26) 47%,\n"
  "    rgba(255,255,255,.80) 50%,rgba(255,255,255,.26) 53%,transparent 59%);\n"
  "  background-size:300% 100%;background-position:300% 0}\n"
  ".shine.idle{opacity:1;animation:shine 5.2s ease-in-out infinite}\n"
  "@keyframes shine{0%{background-position:300% 0}54%,100%{background-position:-180% 0}}")

# ── 탭 안내: 하단 흙 배경 위에서 대비가 3:1을 밑돌았다. 위치를 올리고 패널을 깐다 ──
CSS = CSS.replace(
  "#tap{position:absolute;left:50%;bottom:9%;transform:translateX(-50%);opacity:0;\n"
  "  font-family:var(--px);font-size:clamp(11px,2.9vmin,15px);letter-spacing:.2em;\n"
  "  color:var(--cream);white-space:nowrap;\n"
  "  text-shadow:0 2px 0 rgba(4,10,28,.95),0 0 16px rgba(242,183,54,.5)}",
  "#tap{position:absolute;left:50%;bottom:15%;transform:translateX(-50%);opacity:0;\n"
  "  font-family:var(--px);font-size:clamp(12px,3.1vmin,17px);letter-spacing:.22em;\n"
  "  color:#ffe27a;white-space:nowrap;padding:8px 18px;border-radius:3px;\n"
  "  background:rgba(5,11,26,.62);box-shadow:inset 0 0 0 2px rgba(242,183,54,.5);\n"
  "  text-shadow:0 2px 0 rgba(4,10,28,1),0 0 14px rgba(242,183,54,.55)}")
CSS = CSS.replace(
  "@keyframes tapPulse{0%,56%{opacity:1}57%,100%{opacity:.2}}",
  "/* 옛 오락기 INSERT COIN 처럼 완전히 켜졌다 꺼진다 */\n"
  "@keyframes tapPulse{0%,47%{opacity:1}48%,100%{opacity:0}}")
CSS = CSS.replace(".tap.loop{animation:tapPulse 1.3s steps(1,end) infinite}",
                  "#tap.loop{animation:tapPulse 1.06s steps(1,end) infinite}")

# ══════════ 2. JS 정리 ══════════
# 개발 컨트롤 제거
JS = re.sub(r"const VP=\{.*?\$\('#replay'\)\.onclick=\(\)=>play\(\);\n", "", JS, flags=re.S)
JS = JS.replace("addEventListener('resize',()=>layout());", "addEventListener('resize',()=>layout());")
JS = re.sub(r"\$\('#meta'\)\.textContent=.*?;\n", "", JS)

# combo 이외 전환 함수 제거
for fn in ["transCard","transWipe","transIris","transFrame","transSlam","transDia","transFcut",
           "transSwcard","buildBurst","buildSlats","buildTiles"]:
    JS = re.sub(r"(/\*[^*]*\*/\n)?function "+fn+r"\([^)]*\)\{.*?\n\}\n", "", JS, count=1, flags=re.S)
JS = re.sub(r"const TRANS=\{.*?\};", "", JS, flags=re.S)
JS = JS.replace("  const TEND = TRANS[trans](CP) || 2600;", "  const TEND = transCombo(CP);")
JS = re.sub(r"let speed=1, anims=\[\], timers=\[\], playing=false, total=5000;",
            "let speed=1, anims=[], timers=[], playing=false, total=5000;", JS)
JS = re.sub(r"\nlet trans='card';\n", "\n", JS)
# 개발용 API 정리 — setVp/setTrans는 셸 전용이라 제거한다
JS = JS.replace("window.__op={play,finish,layout,setVp,seek,setTrans:t=>{trans=t;},"
                "get plate(){return plate;},get total(){return total;}};",
                "window.__op={play,finish,layout,seek,"
                "get plate(){return plate;},get total(){return total;}};")

# 뷰포트: 개발 셸의 #vp 대신 창 크기
JS = JS.replace("const vp=$('#vp'), op=$('#op'), cam=$('#cam');",
                "const op=$('#op'), cam=$('#cam');\n"
                "/* 프로토타입은 개발 셸의 #vp를 뷰포트로 썼다. iframe 안에서는 창 자체가 뷰포트다. */\n"
                "const vp={get clientWidth(){return innerWidth;},get clientHeight(){return innerHeight;}};")

# 에셋 경로 치환
ASSET = {"assets/face_0.webp":"assets/opening-closeup-1.webp","assets/face_1.webp":"assets/opening-closeup-2.webp",
         "assets/face_2.webp":"assets/opening-closeup-3.webp","assets/face_3.webp":"assets/opening-closeup-4.webp",
         "assets/face_4.webp":"assets/opening-closeup-5.webp","assets/bg_wide_day.webp":"assets/opening-bg-wide-day.webp",
         "assets/bg_wide_dusk.webp":"assets/opening-bg-wide-dusk.webp","assets/bg_tall_day.webp":"assets/opening-bg-tall-day.webp",
         "assets/bg_tall_dusk.webp":"assets/opening-bg-tall-dusk.webp","assets/card_back.webp":"assets/opening-card-back.webp",
         "assets/logo.webp":"assets/ui-logo.png"}
for a,b in ASSET.items():
    JS = JS.replace(a,b)
# (본문에도 같은 경로가 등장하므로 DOC 조립 후 한 번 더 치환한다)

# combo가 쓰지 않는 레이어를 제거했으므로 finish()의 셀렉터가 null을 만난다.
# 예외가 나면 playing 플래그가 남아 두 번째 탭도 스킵으로 처리된다.
JS = JS.replace(".forEach(x=>$(x).style.opacity=0);",
                ".forEach(x=>{const e=$(x); if(e) e.style.opacity=0;});")
JS = JS.replace("['#logo','#logoBack','#tap'].forEach(s=>$(s).style.opacity=1);",
                "['#logo','#logoBack','#tap'].forEach(s=>{const e=$(s); if(e) e.style.opacity=1;});")
JS = JS.replace("$('#tunnel').style.opacity=0;", "")

# ── 대기 루프를 Web Animations 로 ──
_helper = """
/* CSS animation 은 fill:forwards 로 끝난 Web Animation 을 이기지 못한다.
   대기 루프는 기존 애니메이션을 확정(commitStyles)한 뒤 취소하고 새로 건다. */
function toLoop(sel, kf, opt){
  $$(sel).forEach(el=>{
    el.getAnimations().forEach(a=>{ try{ a.commitStyles(); a.cancel(); }catch(e){} });
    const an = el.animate(kf, Object.assign({iterations:Infinity, easing:'linear'}, opt));
    anims.push(an);
  });
}
/* 먼지 — 야간 구장 흙먼지가 조명에 비쳐 천천히 떠오르는 정도 */
function buildDust(){
  const c=$('#dust2'); if(!c || c.childElementCount) return;
  let h='';
  for(let i=0;i<26;i++){
    const sz=1+((i*13)%3);
    h+='<i style="left:'+((i*37)%100)+'%;top:'+(58+((i*23)%42))+'%;'+
       'width:'+sz+'px;height:'+sz+'px"></i>';
  }
  c.innerHTML=h;
}
function dustLoop(){
  buildDust();
  const c=$('#dust2'); if(!c) return;
  c.style.opacity=1;
  $$('#dust2 i').forEach((el,i)=>{
    const dur=9000+((i*7)%5)*1900, dx=(i%2?1:-1)*(7+((i*11)%13));
    const an=el.animate([
      {transform:'translate(0,0)',opacity:0},
      {opacity:.62,offset:.14},
      {opacity:.55,offset:.74},
      {transform:'translate('+dx+'px,-'+(38+((i*17)%30))+'vh)',opacity:0}],
      {duration:dur, delay:-((i*430)%dur), iterations:Infinity, easing:'linear'});
    anims.push(an);
  });
}
function startIdle(){
  toLoop('#tap',[{opacity:1},{opacity:1,offset:.47},{opacity:0,offset:.48},{opacity:0}],
         {duration:1060});
  toLoop('.lamp',[{opacity:.2},{opacity:.2,offset:.88},{opacity:.15,offset:.92},
                  {opacity:.21,offset:.96},{opacity:.2}],{duration:6200});
  toLoop('#cam',[{transform:'scale(1)'},{transform:'scale(1.014)',offset:.5},
                 {transform:'scale(1)'}],{duration:9500,easing:'ease-in-out'});
  $$('.logoIn,.shine').forEach(e=>e.classList.add('idle'));
  dustLoop();
  ambient();
}
"""
JS = JS.replace("let ambTimer=null;", _helper + "\nlet ambTimer=null;")

# 기존 루프 진입부를 startIdle 로 일원화
_old_a = ("at(T+900,()=>{ $('#tap').classList.add('loop'); cam.classList.add('loop');\n"
          "    $$('.lamp').forEach(l=>l.classList.add('loop')); ambient(); });")
assert _old_a in JS, "logoSeq 루프 진입부 매칭 실패"
JS = JS.replace(_old_a, "at(T+900,()=>startIdle());")

_old_b = ("  $('#tap').classList.add('loop'); cam.classList.add('loop');\n"
          "  $$('.lamp').forEach(l=>l.classList.add('loop'));")
assert _old_b in JS, "finish 루프 진입부 매칭 실패"
JS = JS.replace(_old_b, "  startIdle();")
JS = JS.replace("  $('#skip').style.cssText+=';opacity:0;pointer-events:none';\n  ambient(); playing=false;",
                "  $('#skip').style.cssText+=';opacity:0;pointer-events:none';\n  playing=false;")

# reset: 먼지 정리
JS = JS.replace("  $$('.logoIn,.shine').forEach(e=>e.classList.remove('idle'));",
                "  $$('.logoIn,.shine').forEach(e=>e.classList.remove('idle'));\n"
                "  if($('#dust2')) $('#dust2').style.opacity=0;")

# 아이들링은 오프닝이 완전히 끝난 뒤에만 돈다
# 루프 진입은 startIdle() 로 일원화됐다. 여기서는 해제만 다룬다.
_c = "$$('.lamp').forEach(l=>l.classList.remove('loop'));"
assert _c in JS, "reset 아이들 해제 지점 매칭 실패"
JS = JS.replace(_c, _c + "\n  $$('.logoIn,.shine').forEach(e=>e.classList.remove('idle'));")

# 인트로는 즉시 불투명으로. 등장 연출은 위로 올린 암전판이 걷히며 만든다.
JS = JS.replace("  run({t:0,   sel:'#stage', kf:[{opacity:0},{opacity:1}], d:240});",
                "  run({t:0,   sel:'#stage', kf:[{opacity:1},{opacity:1}], d:20});")

# 자연 종료 시에도 재생 플래그를 내려야 대기 상태의 탭이 게임 시작으로 이어진다.
# (원본은 finish()에서만 playing=false 였다)
old_end = "  at(total,()=>{ run({t:0,sel:'#skip',kf:[{opacity:1},{opacity:0}],d:300});"
new_end = ("  at(total,()=>{ playing=false;\n"
           "    run({t:0,sel:'#skip',kf:[{opacity:1},{opacity:0}],d:300});")
assert old_end in JS, "재생 종료 블록 매칭 실패"
JS = JS.replace(old_end, new_end)

# 시작/입력 처리 — 대기 상태에서 탭하면 게임으로
JS = JS.replace("""$('#skip').addEventListener('click',e=>{e.stopPropagation(); finish();});
op.addEventListener('click',()=>{ if(playing) finish(); else console.log('[콜업나인] 게임 시작'); });
op.addEventListener('keydown',e=>{ if(e.key==='Enter'||e.key===' '){e.preventDefault(); if(playing) finish();} });""",
"""/* 재생 중 탭 = 스킵, 대기 상태에서 탭 = 게임 시작 */
let started=false;
function enterGame(){
  if(started) return; started=true;
  /* 로비 배경이 #071018로 어둡다. 화이트로 덮고 넘기면 눈이 부신 직후 급격히
     어두워져 이질감이 생긴다. 암전으로 이어 붙인다. */
  $('#dim').animate([{opacity:0},{opacity:1}],{duration:300,fill:'forwards',easing:'ease-in'});
  setTimeout(()=>{
    try{
      if(parent && typeof parent.startGame==='function') parent.startGame();
      else if(parent) parent.postMessage('CALLUP9_START','*');
    }catch(e){ try{ parent.postMessage('CALLUP9_START','*'); }catch(_e){} }
  },340);
}
$('#skip').addEventListener('click',e=>{e.stopPropagation(); finish();});
op.addEventListener('click',()=>{ playing ? finish() : enterGame(); });
op.addEventListener('keydown',e=>{
  if(e.key==='Enter'||e.key===' '){ e.preventDefault(); playing ? finish() : enterGame(); } });""")

# 부트스트랩
JS = JS.replace("""$('#bgDay').src=A.day; $('#bgDusk').src=A.dusk;
buildLamps(); buildCards();
setVp('pc');""",
"""$('#bgDay').src=A.day; $('#bgDusk').src=A.dusk;
buildLamps(); buildCards();
layout();
/* v237: 시작 게이트가 띄운 오프닝(data-drive)은 부모가 그림을 푼 뒤 play() 를 한 번 부른다 — 여기서 먼저 출발하면 그림 없이 돌다가 되감겼다 */
if(!(window.frameElement && window.frameElement.dataset && window.frameElement.dataset.drive)) play();""")

# ══════════ 3. 본문 조립 ══════════
BODY = re.search(r"<div id=\"op\".*?</button>\n", src, re.S).group(0)
# combo가 쓰지 않는 전환 레이어 제거
for eid in ['streak','iris','irisRing','burst','shape','slamT','slamB','diaT','diaB','ccut','fcut','tiles','shut']:
    BODY = re.sub(r'\n\s*<div (?:class="[^"]*" )?id="'+eid+r'"[^>]*>(?:</div>)?', '', BODY)
BODY = re.sub(r'\n\s*<div class="slash" id="slash[AB]"></div>', '', BODY)
BODY = BODY.replace('탭하여 시작','▶ 탭하여 시작')

# 먼지 레이어는 구장 위, 전경 UI 아래
_anchor_dust = '<div class="flashes" id="flashes"></div>'
assert _anchor_dust in BODY, "먼지 레이어 삽입 지점 매칭 실패"
BODY = BODY.replace(_anchor_dust, _anchor_dust + '\n        <div id="dust2"></div>')

# 타이틀 아이들링용 래퍼. #logo 자체에는 착지 애니메이션(fill:forwards)이 걸려 있어
# CSS 애니메이션을 직접 얹을 수 없으므로 안쪽에 한 겹 둔다.
_old_logo = '<img src="assets/logo.webp" alt="엠팍 콜업나인">'
assert _old_logo in BODY, "로고 이미지 태그 매칭 실패"
BODY = BODY.replace(_old_logo,
    '<div class="logoIn"><img src="assets/logo.webp" alt="엠팍 콜업나인">'
    '<div class="shine"></div></div>')

# 암전판(#dim)이 인트로(#stage)보다 아래에 있어, 인트로가 페이드인하는 동안
# 반투명 구간으로 뒤쪽 구장 배경이 비쳤다. 암전판을 인트로 위로 올린다.
BODY = BODY.replace('      <div id="dim"></div>\n', '')
BODY = BODY.replace('      <div class="vig"></div>', '      <div id="dim"></div>\n      <div class="vig"></div>')
assert BODY.count('id="dim"') == 1, 'dim 레이어 재배치 실패'

DOC = ("<!DOCTYPE html><html lang=\"ko\"><head>\n"
       "<meta charset=\"UTF-8\">"
       "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1,"
       "maximum-scale=1,user-scalable=no,viewport-fit=cover\">\n"
       "<title>엠팍 콜업 9</title>\n<style>\n" + CSS + "\n</style></head><body>\n"
       + BODY + "\n<script>\n" + JS + "\n</script></body></html>\n")

for a,b in ASSET.items():
    DOC = DOC.replace(a,b)
left = [x for x in set(re.findall(r"assets/[\w.]+", DOC)) if not re.match(r"assets/asset_\d+\.", x)]
assert not left, "치환되지 않은 에셋 경로: " + str(left)

open(os.path.join(ROOT, "opening.html"), "w", encoding="utf-8").write(DOC)
print("opening.html 생성:", len(DOC), "bytes")
print("남은 assets 참조:", sorted(set(re.findall(r"assets/[\w.]+", DOC))))

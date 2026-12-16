/* Load after v241's original scripts. Presentation only: no fabricated game data. */
/* v243 [사용자 지시 33차] 인계 패키지 ui/hud_patch.js 를 바탕으로, 실제 경기 실측·독립 감사에서 확인된
   데이터 표시 결함만 고쳤다. 고친 곳은 'v243 보정 Fnn' 주석으로 표시한다(원본 대비 차이는 QA_REPORT_v243 참고).
   F01 반이닝 경계에서 직전 반이닝 키(G._curPitcherName 은 경기 내내 비워지지 않는다)로 상대 이력을 그리던 것
        → 키가 '이번 반이닝에 새로 세워졌는지' 확인한 뒤에만 쓴다(도루 아웃으로 끝난 반이닝 포함).
   F02 키가 비면 지난 수동 선택 때의 선수 객체(context.*)로 이름을 채우던 폴백 → 없앴다.
   F03 명세 2절 필수 행(당일 타자 성적 · 투수 정보)이 빠져 있었고, 원본의 ▴ 상세 보기도 숨겨져 있었다
        → 대결 선수 상자에 원본과 같은 식(타순 _batSlot+1, 박스스코어 ab·h, def, 체력 반올림)으로 한 줄씩.
   F04 선택 즉시(공이 날아가는 중) 이력에 이번 공이 먼저 보이던 것 → 중계 줄이 붙거나 새 선택창이 열릴 때만 공개.
   F05 자동 모드에서 새 타자가 들어와도 첫 중계 전까지 이전 이름이 남던 것 → 키 변화를 가볍게 살핀다(250ms).
   F07 수비(투구) 모드에서 펼친 이력을 접을 수 없던 것 → 공수가 바뀌면 접는다.
   F09 경기 스킵 중 '99×' → '스킵'. 배속은 사용자가 고른 버튼(.act)에서 읽는다(사구 슬로 연출 중 1× 로 바뀌지 않게).
   F16 #build-ver(마스터 패널 입구) 숨김 → 메뉴 안으로 옮긴다.
   F21 다음 경기를 시작해도 메뉴 · 이력 · 중계 펼침, 펼친 이력 상태, 지난 경기 마지막 모드(data-c9-mode)가 남던 것
        → 경기 시작(startGamePlay) 때 HUD 표시 상태만 처음으로 돌린다(엔진 함수는 그대로 부른다). */
/* v245 [사용자 지시 37차 · 12/11] — 모양은 styles/53-v245-hud.css. (검토 고침 R1 aria-expanded · R2 '노림 N회' · R3 체력 단계 45 미만 · R4 타석 중 교체 투수 · 2차 R5 읽어 주기 이름 = 보이는 글자로 시작 · R6 문자중계 단추 상태)
   K1 AI 이력 키(01-data pitcherLogKey · batterLogKey): 타자 키가 '이름#칸' → '이름#칸u<객체 번호 mlogUid>' 가 되어, 예전 식(끝의 '#숫자')으로는
        타순 · 이름을 못 읽었다 → splitBatterKey 하나로 두 꼴을 다 읽는다.
   K2 대결 선수 = 중계 카드: 줄마다 포트레이트(카드 원화 · 유저캐 원화 — 자르기 · 줄이기만) · 팀 색 역할 배지 · 이름 · 성적 줄,
        투수는 체력 막대(성적 줄의 같은 체력 값). 클래스 · 글자(.c9-player-row/role/name/stat)는 그대로 두고 형제만 더한다.
   K3 이력 머리줄 '지난 투구 · 누적 | N구' + 아래 '전체 이력 ›' 단추 → 머리줄 하나 'N구 전체 이력 ›'(누르면 펼침 · 펼친 동안 'N구 접기 ‹'). */
(function installActualGameHUD(){
  'use strict';
  if(window.__c9ActualHUD) return;
  const sg=document.getElementById('s-game');
  if(!sg) return;
  const $=id=>document.getElementById(id);
  const panel=$('tactic-panel'), buttons=$('tactic-btns'), fw=sg.querySelector('.field-w');
  let context={offense:true,pitcher:null,batter:null}, historyExpanded=false, queued=false;
  let lastSize='', lastMode='', lastHistory='', lastContext='';
  sg.classList.add('c9-ui');

  const menu=document.createElement('button');
  menu.id='c9-menu-toggle';menu.type='button';
  menu.setAttribute('aria-label','경기 메뉴');menu.setAttribute('aria-expanded','false');
  menu.onclick=()=>{const open=sg.classList.toggle('c9-menu-open');menu.setAttribute('aria-expanded',String(open));};
  sg.appendChild(menu);
  function syncMenu(){
    /* v243 보정 F09: 사용자가 고른 배속 버튼(.act)을 읽는다. 스킵 중에는 gameSpeed 가 99 라 '스킵'으로. */
    const act=document.querySelector('#spd-1.act,#spd-2.act,#spd-3.act');
    const speed=act?Number(act.id.slice(4)):(typeof gameSpeed==='number'?gameSpeed:1);
    const skipping=(typeof gameSkipped!=='undefined'&&gameSkipped)||(typeof inningSkip!=='undefined'&&inningSkip);
    const automatic=typeof G!=='undefined'&&G.autoTactic;
    const speedText=skipping?'스킵':speed+'×';
    const sig=speedText+'|'+automatic;if(menu.dataset.c9Sig===sig)return;menu.dataset.c9Sig=sig;
    menu.replaceChildren();
    const a=document.createElement('strong');a.className='c9-menu-speed';a.textContent=speedText;
    const b=document.createElement('span');b.className='c9-menu-mode';b.textContent=automatic?'자동':'수동';
    menu.append(a,b);menu.setAttribute('aria-label','경기 메뉴: '+(skipping?'스킵 중':speed+'배속')+', '+(automatic?'자동':'수동'));
  }
  const originalSpeed=setSpeed;
  setSpeed=function(){const out=originalSpeed.apply(this,arguments);syncMenu();return out;};
  const originalAuto=toggleAutoTactic;
  toggleAutoTactic=function(){const out=originalAuto.apply(this,arguments);syncMenu();return out;};
  syncMenu();
  const gc=sg.querySelector('.gctrl'),tools=document.createElement('div');tools.id='c9-tools';
  const controls=Array.from(gc.children);
  controls.forEach(n=>{if(n.id!=='game-info') tools.appendChild(n);});
  tools.appendChild($('zoom-ctrl'));gc.appendChild(tools);
  /* v243 보정 F16: 판 번호 배지(누르면 마스터 패널)를 숨기는 대신 메뉴 맨 아래로 옮긴다. 설정의 '빌드' 정보도 이 글자를 읽는다. */
  const buildVer=$('build-ver');if(buildVer)tools.appendChild(buildVer);

  const ctx=document.createElement('div');ctx.id='c9-context';
  const state=document.createElement('div');state.id='c9-game-state';
  const oldState=$('game-info');if(oldState)state.appendChild(oldState);
  ctx.appendChild(state);
  const matchup=document.createElement('div');matchup.id='c9-matchup';ctx.appendChild(matchup);sg.appendChild(ctx);

  const history=document.createElement('section');history.id='c9-history';history.setAttribute('aria-label','현재 상대의 누적 이력');
  /* v245 K3: 머리줄이 곧 '전체 이력' 단추(#c9-history-more) — 개수 · 글자 순서 */
  history.innerHTML='<button type="button" id="c9-history-more" class="c9-history-head" aria-expanded="false"><span id="c9-history-count"></span><span id="c9-history-title"><span class="c9-ht-w">전체 이력 </span>›</span></button><div id="c9-history-list"></div>';
  sg.appendChild(history);
  $('c9-history-more').onclick=()=>{historyExpanded=!historyExpanded;sg.classList.toggle('c9-history-open',historyExpanded);$('c9-history-more').setAttribute('aria-expanded',String(historyExpanded));lastHistory='';updateHistory(false);};

  const live=document.createElement('div');live.id='c9-live-label';
  live.innerHTML='<span><i class="c9-live-dot"></i>문자중계</span><button type="button" aria-label="문자중계 펼치기" aria-expanded="false">전체 보기 ↗</button>';
  $('cw-wrap').insertBefore(live,$('commentary'));
  live.querySelector('button').onclick=()=>{
    const open=sg.classList.toggle('c9-commentary-open');
    {const lb=live.querySelector('button');lb.textContent=open?'접기 ↙':'전체 보기 ↗';lb.setAttribute('aria-expanded',open?'true':'false');lb.setAttribute('aria-label',open?'문자중계 접기':'문자중계 펼치기');}   /* v245 검토 2차 R6 */
    syncCommentary();
  };

  function textSpan(label,tag){const s=document.createElement(tag||'span');s.textContent=label;return s;}

  /* v243 보정 F01·F02: 엔진은 타석 시작(04-engine playHalfLive)에서 G._curPitcherName·G._curBatterName 을 함께 세운다.
     투수 키는 경기 내내 비워지지 않고, 타자 키도 도루 아웃으로 반이닝이 끝나면 비워지지 않는다. 그래서
     공수 표시(#game-hud 첫 줄 .atk)가 바뀐 순간의 두 키를 '묵은 키'로 적어 두고, 둘 중 하나가 바뀔 때까지
     (= 새 반이닝의 첫 타석이 세워질 때까지) 이력·대결 선수를 그리지 않는다. 경기 시작(키 '')도 같다. */
  let trk={side:null,ok:false,staleP:'',staleB:''};
  function offenseNow(){const r=sg.querySelector('#game-hud .hud-row');return r?r.classList.contains('atk'):context.offense;}
  function liveKeys(){
    if(typeof G==='undefined')return null;
    const side=offenseNow(),p=G._curPitcherName||'',b=G._curBatterName||'';
    // 투수 키는 경기 시작(05-playback startGamePlay)에서만 비워진다 → 비었다가 처음 보이는 키는 새 경기의 새 키다.
    if(!p){trk={side:null,ok:false,staleP:'',staleB:''};return null;}
    if(trk.side===null){trk={side,ok:true,staleP:'',staleB:''};}
    else if(side!==trk.side){trk={side,ok:false,staleP:p,staleB:b};}
    if(!trk.ok&&(p!==trk.staleP||(b&&b!==trk.staleB)))trk.ok=true;
    return trk.ok?{p,b,offense:side}:null;
  }
  /* v243 보정 F03: 명세 2절 '당일 타자 성적'(타순 _batSlot+1 · 박스스코어 ab·h)과 '투수 정보'(def · 체력).
     사용자 팀은 늘 초 공격(05-playback: playHalfLive(d1,d2) / 말은 (d2,d1)), 박스스코어는 공격 팀 쪽을 읽는다.
     타자는 키의 이름 · 칸과 덱이 다르면 수치를 붙이지 않는다. 투수는 키(pitcherLogKey)로 이번 타석에 던지는 객체를 찾는다(v245 검토 R4 — pitcherFor). */
  /* v245 K1: 타자 키 '이름#칸' · '이름#칸u<객체 번호 mlogUid>' 둘 다 */
  function splitBatterKey(key){
    const m=/^([\s\S]*)#(\d+)(?:u\d+)?$/.exec(key||'');
    return m?{name:m[1],slot:Number(m[2])}:{name:String(key||'').replace(/#[^#]*$/,''),slot:NaN};
  }
  /* v245 검토 R4: 투수는 이름이 아니라 이번 타석 키(pitcherLogKey — 카드 객체마다 다르다)로 맞춘다. 타석 도중 교체(doSubstitute)는 덱 투수만 바꾸고
     이번 타석은 옛 객체가 마저 던진다(04 playAtBatLive) — 그래서 키가 같았던 마지막 객체를 기억해 그 얼굴 · 성적 · 체력을 그대로 보인다. */
  let lastPo=null;
  function pitcherFor(defDeck,key){
    const kf=typeof pitcherLogKey==='function'?pitcherLogKey:null,po=defDeck.pitcher;
    if(!kf){const nm=String(key||'').replace(/#P[^#]*$/,'');return po&&po.name===nm?po:null;}
    if(po&&kf(po)===key){lastPo={key,obj:po};return po;}
    if(lastPo&&lastPo.key===key)return lastPo.obj;
    const bp=(defDeck.bullpen||[]).find(x=>x&&kf(x)===key);
    if(bp){lastPo={key,obj:bp};return bp;}
    return null;
  }
  function liveStats(k){
    const out={batter:'',pitcher:'',bo:null,po:null,stamina:null};
    try{
      const r=G.battle&&G.battle.result;if(!r||!r.deck1||!r.deck2)return out;
      const offDeck=k.offense?r.deck1:r.deck2,defDeck=k.offense?r.deck2:r.deck1;
      if(k.b){
        const bk=splitBatterKey(k.b),bname=bk.name,slot=bk.slot;
        const bo=offDeck.batters&&offDeck.batters[slot];
        if(bo&&bo.name===bname&&Number.isInteger(slot)){
          out.bo=bo;
          const team=G.battle.box&&(k.offense?G.battle.box.player:G.battle.box.ai);
          const rec=team&&Array.isArray(team.batters)?team.batters.find(x=>x.name===bname):null;
          out.batter=(slot+1)+'번 · 오늘 '+(rec?rec.ab|0:0)+'타수 '+(rec?rec.h|0:0)+'안타';
        }
      }
      const po=pitcherFor(defDeck,k.p);
      if(po){
        const st=typeof po.stamina==='number'?Math.round(po.stamina):100;
        out.pitcher='방어력 '+po.def+' · 체력 '+st+'%';
        out.po=po;out.stamina=st;
      }
    }catch(e){}
    return out;
  }
  /* v245 K2: 포트레이트 — 유저캐는 v223 규칙(ucPortraitSrc), 그 밖은 카드 원화(portraitSrc). 둘 다 합본에서 데이터 URI 로 바뀌는 고정 경로다. */
  function faceSrc(c){
    if(!c)return null;
    try{
      if(c.type==='userchar'&&typeof ucPortraitSrc==='function')return ucPortraitSrc(c)||null;
      return typeof portraitSrc==='function'?(portraitSrc(c.id)||null):null;
    }catch(e){return null;}
  }
  function updateContext(){
    const k=liveKeys();
    const p=k?{name:k.p.replace(/#P[^#]*$/,'')}:null;
    const b=k&&k.b?{name:splitBatterKey(k.b).name}:null;
    const st=k?liveStats(k):{batter:'',pitcher:'',bo:null,po:null,stamina:null};
    const fb=faceSrc(st.bo),fp=faceSrc(st.po);
    const sig=[p&&p.name,b&&b.name,st.batter,st.pitcher,k&&k.offense,fb?st.bo.id:'',fp?st.po.id:''].join('|');if(sig===lastContext)return;lastContext=sig;
    matchup.replaceChildren();
    // 팀 = 점수판 색(위 줄 유저 · 아래 줄 AI). 사용자 팀은 늘 초 공격 — 공격 중이면 타자가 유저 팀.
    const bt=k&&k.offense?'user':'ai',pt=k&&k.offense?'ai':'user';
    for(const [role,player,stat,src,team] of [['타자',b,st.batter,fb,bt],['투수',p,st.pitcher,fp,pt]]){
      if(!player)continue;
      const row=document.createElement('div');row.className='c9-player-row';row.dataset.team=team;row.dataset.role=role==='타자'?'bat':'pit';
      const face=document.createElement('i');face.className='c9-face';face.setAttribute('aria-hidden','true');
      if(src){face.style.backgroundImage='url("'+src+'")';face.dataset.has='1';}
      /* v246(38차): 원화 종류 — 유저캐 두 장은 구도가 달라 54 가 따로 자른다(합본에선 경로가 데이터 URI 라 속성으로 고른다) */
      {const cd=role==='타자'?st.bo:st.po;if(src&&cd)face.dataset.art=cd.type==='userchar'?'uc-'+(typeof ucRole==='function'?ucRole(cd):'batter'):'card';}
      const label=textSpan(role);label.className='c9-player-role';
      const nm=player.name||'';
      const name=textSpan(nm,'strong');name.className='c9-player-name';name.title=nm;
      if(nm.replace(/\s/g,'').length>=7)name.dataset.long='1';
      row.append(face,label,name);
      if(stat){const s=textSpan(stat);s.className='c9-player-stat';row.appendChild(s);}
      if(role==='투수'&&stat&&typeof st.stamina==='number'){
        // 체력 막대 = 성적 줄의 같은 값. 색 단계는 엔진 식: 45 미만 구위 하락(04-engine fatigue=max(0,45-st)*0.5) · 22 이하 AI 교체(maybeAISub st<=22).
        const bar=document.createElement('i');bar.className='c9-stam';bar.setAttribute('aria-hidden','true');
        const v=Math.max(0,Math.min(100,st.stamina));bar.dataset.lv=v<=22?'low':v<45?'tired':'ok';
        const fill=document.createElement('b');fill.style.width=v+'%';bar.appendChild(fill);row.appendChild(bar);
      }
      matchup.appendChild(row);
    }
    sg.classList.toggle('c9-matchup-empty',!matchup.childElementCount);
  }

  /* v243 보정 F04: 엔진은 선택 직후 이번 공을 이력 배열에 넣고 나서 연출을 돈다(04-engine 2552·2564 → animate…).
     원본은 다음 선택창에서만 이력을 다시 그렸다. 그래서 '공개 시점'(중계 줄 추가 · 새 선택창)에만 길이를 찍어 두고,
     그 밖의 갱신(패널 잠금 · 크기 · 메뉴)은 찍어 둔 길이까지만 그린다. 아직 공개 전인 새 키는 비워 둔다. */
  let snap={key:'',offense:null,len:-1};
  function updateHistory(reveal){
    if(typeof G==='undefined')return;
    const k=liveKeys();
    const offense=k?k.offense:offenseNow();
    if(offense!==context.offense&&historyExpanded){historyExpanded=false;sg.classList.remove('c9-history-open');}   /* v243 보정 F07 */
    context.offense=offense;
    const key=k?(offense?k.p:k.b):'';
    const source=key?(offense?(G._pitcherLog&&G._pitcherLog[key]):(G._batterLog&&G._batterLog[key])):null;
    const all=Array.isArray(source)?source:[];
    if(reveal&&key)snap={key,offense,len:all.length};
    const known=!!key&&snap.key===key&&snap.offense===offense;
    const items=known?all.slice(0,Math.min(all.length,snap.len)):[];
    const sig=JSON.stringify([offense,key,known,items,historyExpanded]);if(sig===lastHistory)return;lastHistory=sig;
    /* v245 K3: 'N구 전체 이력 ›' — 개수(공개된 만큼) + 단추 글자. 무엇의 이력인지는 읽어 주기 이름에 남긴다 */
    $('c9-history-title').innerHTML=historyExpanded?'접기 ‹':'<span class="c9-ht-w">전체 이력 </span>›';   /* v245 감사: 폭 349 이하는 53 이 c9-ht-w 를 숨겨 개수 + › 만 — 글자(textContent)는 그대로 '전체 이력 ›' */
    $('c9-history-count').textContent=known?(offense?items.length+'구':'노림 '+items.length+'회'):'';
    $('c9-history-more').setAttribute('aria-expanded',historyExpanded?'true':'false');
    /* v245 검토 2차 R5: 읽어 주기 이름은 보이는 글자(개수 + '전체 이력' / '접기')로 시작하고, 무엇의 이력인지를 뒤에 붙인다 */
    {const vis=$('c9-history-count').textContent;$('c9-history-more').setAttribute('aria-label',(vis?vis+' ':'')+(historyExpanded?'접기':'전체 이력')+' — '+(offense?'지난 투구 누적':'노림 이력 누적'));}
    sg.classList.toggle('c9-history-wait',!known);
    const list=$('c9-history-list');list.replaceChildren();
    if(known&&!items.length){const empty=textSpan(offense?'첫 투구를 기다리고 있습니다.':'아직 기록된 노림이 없습니다.','div');empty.className='c9-history-empty';list.appendChild(empty);}
    const n=historyExpanded?items.length:Math.min(3,items.length);
    for(let i=items.length-1;i>=items.length-n;i--){
      const item=items[i],row=document.createElement('div');row.className='c9-history-item';
      const number=textSpan(String(i+1).padStart(2,'0'));number.className='c9-history-number';row.appendChild(number);
      if(offense){const type=textSpan(item.type||'');type.className='c9-history-type';row.appendChild(type);}
      const course=textSpan(offense?(item.course||''):String(item));course.className='c9-history-course';row.appendChild(course);list.appendChild(row);
    }
  }

  function styleCurrentActions(reveal){
    const fan=buttons.querySelectorAll('.pg');
    const mode=fan.length===4?'fan':buttons.querySelector('.ptk,.ptc')?'pitch':buttons.querySelector('button')?'tactic':'idle';
    if(mode!==lastMode){lastMode=mode;sg.dataset.c9Mode=mode;lastSize='';}
    if(mode==='fan'){
      const labels=['몸쪽','한가운데','바깥쪽','지켜보기'];
      fan.forEach(button=>{
        if(button.dataset.c9Styled)return;
        button.dataset.c9Styled='1';button.type='button';
        const i=Number(button.dataset.i);button.setAttribute('aria-label',labels[i]);
        // Replacing only the label retains the engine's original onclick closure.
        button.replaceChildren();
        if(i===3){
          const icon=document.createElementNS('http://www.w3.org/2000/svg','svg');
          icon.setAttribute('viewBox','0 0 24 16');icon.setAttribute('class','c9-watch-icon');icon.setAttribute('aria-hidden','true');
          icon.innerHTML='<path d="M1 8Q12-5 23 8Q12 21 1 8Z" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="8" r="3" fill="currentColor"/>';
          button.appendChild(icon);
        }
        const label=textSpan(labels[i]);label.className='c9-action-label';button.appendChild(label);
      });
    }
    updateContext();updateHistory(!!reveal);syncMenu();layout();
  }

  /* v243 보정 F04: 새 선택창이 열렸을 때(버튼이 새로 깔리고 잠기지 않음)만 '공개'로 친다. */
  let revealQueued=false;
  function queueRefresh(reveal){if(reveal===true)revealQueued=true;if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;const r=revealQueued;revealQueued=false;styleCurrentActions(r);syncCommentary();});}
  function syncCommentary(){const c=$('commentary');if(c&&!sg.classList.contains('c9-commentary-open'))c.scrollTop=0;}   /* v246(38차): 최신 줄이 맨 위(22 가 새 줄을 맨 앞으로) — 접힌 중계는 맨 위로 */

  function layout(){
    if(!sg.classList.contains('on'))return;
    if(sg.classList.contains('wide-game'))sg.classList.remove('wide-game');
    const box=sg.getBoundingClientRect();
    const size=[Math.round(box.width),Math.round(box.height),lastMode].join('|');
    // The former animated column layout no longer owns any heights.
    try{cancelAnimationFrame(_colRaf);_colRaf=0;cancelAnimationFrame(_padRaf);_padRaf=0;_layoutBusy=false;}catch(e){}
    fw.style.width='100%';fw.style.height='100%';
    $('field-canvas').style.height='100%';
    $('cw-wrap').style.paddingBottom='0';
    if(size!==lastSize){
      lastSize=size;
      try{_fieldH=box.height;_lastGameH=box.height;_forceResync=true;_bufLockUntil=0;}catch(e){}
      requestAnimationFrame(()=>{try{if(typeof cv!=='undefined'&&cv){syncSize();if(typeof fieldBuf!=='undefined'&&fieldBuf)drawScene(false);}}catch(e){console.warn('HUD size sync',e);}});
    }
    syncCommentary();
  }
  // Original engine calls resolve to these layout bindings. All simulation functions are kept.
  layoutGameColumn=layout;
  syncCwHeight=syncCommentary;
  const originalGuess=choosePitchGuess;
  choosePitchGuess=function(pitcher,batter,bases,balls,strikes){
    context={offense:true,pitcher,batter};
    const result=originalGuess.apply(this,arguments);queueRefresh();return result;
  };
  const originalPitch=choosePitch;
  choosePitch=function(pitcher,batter,bases,outs,allowIBB){
    context={offense:false,pitcher,batter};
    const result=originalPitch.apply(this,arguments);queueRefresh();return result;
  };
  const originalTactic=chooseTactic;
  chooseTactic=function(isBot){
    context.offense=!isBot;
    const result=originalTactic.apply(this,arguments);queueRefresh();return result;
  };
  new MutationObserver(()=>{queueRefresh(!panel.classList.contains('locked')&&!panel.classList.contains('hidden')&&!!buttons.querySelector('button'));}).observe(buttons,{childList:true,subtree:false});
  new MutationObserver(()=>queueRefresh()).observe(panel,{attributes:true,attributeFilter:['class']});
  new MutationObserver(()=>{syncCommentary();updateHistory(true);updateContext();}).observe($('commentary'),{childList:true});
  new MutationObserver(()=>{if(sg.classList.contains('on'))queueRefresh();}).observe(sg,{attributes:true,attributeFilter:['class']});
  window.addEventListener('resize',()=>{lastSize='';queueRefresh();});
  /* v243 보정 F05·F09: 자동 모드에서는 선택창 · 중계 말고는 갱신 계기가 없다. 경기 화면일 때만 키·스킵 상태를 살핀다
     (공개는 하지 않는다 — 새 키의 이력은 다음 공개 시점까지 비워 둔다). */
  let watchSig='';
  setInterval(()=>{
    if(!sg.classList.contains('on')||typeof G==='undefined')return;
    const s=[G._curPitcherName,G._curBatterName,offenseNow()].join('|');
    if(s!==watchSig){watchSig=s;updateContext();updateHistory(false);}
    syncMenu();
  },250);
  /* v243 보정 F21: 경기 시작 때 HUD 표시 상태 초기화 */
  if(typeof startGamePlay==='function'){
    const startGamePlay0=startGamePlay;
    startGamePlay=function(){
      sg.classList.remove('c9-menu-open','c9-history-open','c9-commentary-open');
      menu.setAttribute('aria-expanded','false');
      const lb=live.querySelector('button');if(lb){lb.textContent='전체 보기 ↗';lb.setAttribute('aria-expanded','false');lb.setAttribute('aria-label','문자중계 펼치기');}
      historyExpanded=false;context={offense:true,pitcher:null,batter:null};$('c9-history-more').setAttribute('aria-expanded','false');
      trk={side:null,ok:false,staleP:'',staleB:''};snap={key:'',offense:null,len:-1};
      lastMode='';lastSize='';lastHistory='';lastContext='';watchSig='';delete sg.dataset.c9Mode;delete menu.dataset.c9Sig;
      return startGamePlay0.apply(this,arguments);
    };
  }
  window.__c9ActualHUD={refresh:queueRefresh,layout,getContext:()=>context,getMode:()=>lastMode,liveKeys,liveStats,splitBatterKey,faceSrc};
  queueRefresh();
})();

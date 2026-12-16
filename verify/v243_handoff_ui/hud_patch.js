/* Load after v241's original scripts. Presentation only: no fabricated game data. */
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
    const speed=typeof gameSpeed==='number'?gameSpeed:1;
    const automatic=typeof G!=='undefined'&&G.autoTactic;
    menu.replaceChildren();
    const a=document.createElement('strong');a.className='c9-menu-speed';a.textContent=speed+'×';
    const b=document.createElement('span');b.className='c9-menu-mode';b.textContent=automatic?'자동':'수동';
    menu.append(a,b);menu.setAttribute('aria-label','경기 메뉴: '+speed+'배속, '+(automatic?'자동':'수동'));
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

  const ctx=document.createElement('div');ctx.id='c9-context';
  const state=document.createElement('div');state.id='c9-game-state';
  const oldState=$('game-info');if(oldState)state.appendChild(oldState);
  ctx.appendChild(state);
  const matchup=document.createElement('div');matchup.id='c9-matchup';ctx.appendChild(matchup);sg.appendChild(ctx);

  const history=document.createElement('section');history.id='c9-history';history.setAttribute('aria-label','현재 상대의 누적 이력');
  history.innerHTML='<div class="c9-history-head"><span id="c9-history-title">투구 이력</span><span id="c9-history-count"></span></div><div id="c9-history-list"></div><button type="button" id="c9-history-more">전체 이력 ›</button>';
  sg.appendChild(history);
  $('c9-history-more').onclick=()=>{historyExpanded=!historyExpanded;sg.classList.toggle('c9-history-open',historyExpanded);lastHistory='';updateHistory();};

  const live=document.createElement('div');live.id='c9-live-label';
  live.innerHTML='<span><i class="c9-live-dot"></i>문자중계</span><button type="button" aria-label="문자중계 펼치기">전체 보기 ↗</button>';
  $('cw-wrap').insertBefore(live,$('commentary'));
  live.querySelector('button').onclick=()=>{
    const open=sg.classList.toggle('c9-commentary-open');
    live.querySelector('button').textContent=open?'접기 ↙':'전체 보기 ↗';
    syncCommentary();
  };

  function textSpan(label,tag){const s=document.createElement(tag||'span');s.textContent=label;return s;}
  function updateContext(){
    const pkey=typeof G!=='undefined'?G._curPitcherName:'';
    const bkey=typeof G!=='undefined'?G._curBatterName:'';
    const p=pkey?{name:pkey.replace(/#P[^#]*$/,'')}:context.pitcher;
    const b=bkey?{name:bkey.replace(/#\d+$/,'')}:context.batter;
    const sig=[p&&p.name,b&&b.name,context.offense].join('|');if(sig===lastContext)return;lastContext=sig;
    matchup.replaceChildren();
    for(const [role,player] of [['타자',b],['투수',p]]){
      if(!player)continue;
      const row=document.createElement('div');row.className='c9-player-row';
      const label=textSpan(role);label.className='c9-player-role';
      const name=textSpan(player.name||'','strong');name.className='c9-player-name';name.title=player.name||'';
      row.append(label,name);matchup.appendChild(row);
    }
  }

  function updateHistory(){
    if(typeof G==='undefined')return;
    const firstTeam=sg.querySelector('#game-hud .hud-row');
    if(firstTeam)context.offense=firstTeam.classList.contains('atk');
    const offense=context.offense;
    const key=offense?G._curPitcherName:G._curBatterName;
    const source=offense?(G._pitcherLog&&G._pitcherLog[key]):(G._batterLog&&G._batterLog[key]);
    const items=Array.isArray(source)?source:[];
    const sig=JSON.stringify([offense,key,items,historyExpanded]);if(sig===lastHistory)return;lastHistory=sig;
    $('c9-history-title').textContent=offense?'지난 투구 · 누적':'노림 이력 · 누적';
    $('c9-history-count').textContent=items.length+(offense?'구':'회');
    const list=$('c9-history-list');list.replaceChildren();
    if(!items.length){const empty=textSpan(offense?'첫 투구를 기다리고 있습니다.':'아직 기록된 노림이 없습니다.','div');empty.className='c9-history-empty';list.appendChild(empty);}
    const n=historyExpanded?items.length:Math.min(3,items.length);
    for(let i=items.length-1;i>=items.length-n;i--){
      const item=items[i],row=document.createElement('div');row.className='c9-history-item';
      const number=textSpan(String(i+1).padStart(2,'0'));number.className='c9-history-number';row.appendChild(number);
      if(offense){const type=textSpan(item.type||'');type.className='c9-history-type';row.appendChild(type);}
      const course=textSpan(offense?(item.course||''):String(item));course.className='c9-history-course';row.appendChild(course);list.appendChild(row);
    }
    $('c9-history-more').textContent=historyExpanded?'접기 ‹':'전체 이력 ›';
    $('c9-history-more').hidden=items.length<=3;
  }

  function styleCurrentActions(){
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
    updateContext();updateHistory();syncMenu();layout();
  }

  function queueRefresh(){if(queued)return;queued=true;requestAnimationFrame(()=>{queued=false;styleCurrentActions();syncCommentary();});}
  function syncCommentary(){const c=$('commentary');if(c&&!sg.classList.contains('c9-commentary-open'))c.scrollTop=c.scrollHeight;}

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
  new MutationObserver(queueRefresh).observe(buttons,{childList:true,subtree:false});
  new MutationObserver(queueRefresh).observe(panel,{attributes:true,attributeFilter:['class']});
  new MutationObserver(()=>{syncCommentary();updateHistory();updateContext();}).observe($('commentary'),{childList:true});
  new MutationObserver(()=>{if(sg.classList.contains('on'))queueRefresh();}).observe(sg,{attributes:true,attributeFilter:['class']});
  window.addEventListener('resize',()=>{lastSize='';queueRefresh();});
  window.__c9ActualHUD={refresh:queueRefresh,layout,getContext:()=>context,getMode:()=>lastMode};
  queueRefresh();
})();

;(function(){
  'use strict'
  const id='c9-resume-badge'
  let button, badge, timer, observer, leaving, cleanup
  function reduced(){
    return document.documentElement.classList.contains('c9-rm') ||
      (typeof c9Reduced==='function' && c9Reduced()) ||
      window.matchMedia?.('(prefers-reduced-motion:reduce)').matches
  }
  function place(){
    // Keep the ranking shortcut clear on shorter layouts.
    const width=button?.offsetWidth
    if(!badge || !width) return
    const size=Math.max(11.5,Math.min(16,width*.033))
    const cta=button.getBoundingClientRect()
    const quick=document.querySelector('#s-lobby .lb-quick')?.getBoundingClientRect()
    let right=width*.09
    if(quick && quick.width && quick.bottom>cta.top-size*2.45){
      right=Math.min(width*.28,Math.max(right,cta.right-quick.left+11))
    }
    badge.style.setProperty('--hold-size',size.toFixed(2)+'px')
    badge.style.setProperty('--hold-right',right.toFixed(1)+'px')
    badge.style.setProperty('--hold-drop',((right-width*.09)*.063).toFixed(2)+'px')
  }
  function clearExit(){
    clearTimeout(cleanup)
    leaving?.remove()
    leaving=cleanup=null
  }
  function remove(animate){
    clearExit()
    observer?.disconnect()
    if(button && badge){
      const keep=(button.getAttribute('aria-describedby')||'').split(/\s+/).filter(v=>v && v!==id)
      if(keep.length) button.setAttribute('aria-describedby',keep.join(' '))
      else button.removeAttribute('aria-describedby')
      if(animate && badge.isConnected && !document.hidden && !reduced() && badge.offsetWidth){
        // Immediately retire the ID, input and accessible description. The short
        // visual exit must never remove a newly mounted tab after a rapid re-hold.
        leaving=badge
        leaving.removeAttribute('id')
        leaving.setAttribute('aria-hidden','true')
        leaving.classList.add('hold-exit')
        leaving.onanimationend=e=>{
          if(e.target===leaving && e.animationName==='c9HoldOut') clearExit()
        }
        cleanup=setTimeout(clearExit,230)
      }else badge.remove()
    }
    button=badge=timer=observer=null
  }
  function set(text){
    if(text==null){remove(true);return}
    const target=document.querySelector('#s-lobby .lb-cta')
    if(!target){remove();return}
    if(target!==button || !badge?.isConnected){
      remove()
      button=target
      badge=document.createElement('span')
      badge.id=id
      badge.className='c9-hold'
      badge.setAttribute('role','img')
      badge.innerHTML='<span class="hold-label" aria-hidden="true"><span class="hold-reason">몰수패까지</span> <span class="hold-slot"><span class="hold-time"></span></span></span>'
      timer=badge.querySelector('.hold-time')
      timer.onanimationend=timer.onanimationcancel=e=>{
        e.currentTarget.classList.remove('rr-roll')
      }
      button.appendChild(badge)
      button.setAttribute('aria-describedby',((button.getAttribute('aria-describedby')||'')+' '+id).trim())
      place()
      if(typeof ResizeObserver==='function'){
        observer=new ResizeObserver(place)
        observer.observe(button)
        document.querySelectorAll('#s-lobby .lb-hero, #s-lobby .lb-quick').forEach(node=>observer.observe(node))
      }
    }
    // The game's switch normally mirrors c9Reduced() to html.c9-rm.
    badge.classList.toggle('hold-static',typeof c9Reduced==='function' && c9Reduced() &&
      !document.documentElement.classList.contains('c9-rm'))
    if(timer.textContent===text) return
    const [h,m]=text.split(':').map(Number)
    const words=[h && h+'시간',m && m+'분'].filter(Boolean).join(' ') || '0분'
    badge.setAttribute('aria-label','중단된 경기, '+words+' 후 몰수패')
    badge.classList.toggle('hold-warm',h===0 || (h===1 && m===0))
    if(timer.textContent && !reduced()){
      timer.dataset.prev=timer.textContent
      timer.classList.add('rr-roll')
    }
    timer.textContent=text
  }
  window.C9HoldBadge={set}
})()

/* CALLUP 9 · 진행 중인 경기. Only detached, committed game states enter the profile.
   The local v265 adapter writes synchronously. A remote service must own settlement and time. */
;(function(){
  'use strict'
  const TTL=12*60*60*1000, now=()=>Api.now()
  const pending=()=>G.player.pendingGame
  const get=id=>document.getElementById(id)
  const makeId=()=>globalThis.crypto?.randomUUID?.() || now().toString(36)+'-'+performance.now().toString(36).replace('.','')
  let entered=false, live=false, loading=false, restoring=false, paused=false
  let outdated=false, failed=false, returning=false, timer, box, view='', viewID=''
  let releaseTimer=0, nextView=null, armAt=0, pressed=null
  const reduced=()=>document.documentElement.classList.contains('c9-rm') ||
    c9Reduced() || window.matchMedia('(prefers-reduced-motion: reduce)').matches
  function clearPress(){
    pressed?.classList.remove('rr-down')
    pressed=null
  }
  function bindPress(root){
    root.addEventListener('pointerdown',e=>{
      const target=e.target.closest('button')
      if(!target || target.disabled || !e.isPrimary || e.button!==0 || releaseTimer) return
      clearPress()
      pressed=target
      target.classList.add('rr-down')
      const r=target.getBoundingClientRect()
      target.style.setProperty('--rr-contact',Math.round(100*(e.clientX-r.left)/r.width)+'%')
    })
    root.addEventListener('pointerleave',clearPress)
  }
  for(const type of ['pointerup','pointercancel','blur']) window.addEventListener(type,clearPress,true)
  // Commit now. Keep only the outgoing artwork alive through the release animation.
  // A timeout, suspend or loss can supersede that artwork without replaying the input.
  function finishRelease(){
    clearTimeout(releaseTimer)
    releaseTimer=0
    const game=get('s-game')
    if(game?.classList.contains('rr-wait')){
      game.classList.remove('rr-wait','c9-menu-open')
      game.inert=false
    }
    get('c9-give-up')?.classList.remove('rr-fire')
    if(box){
      delete box.dataset.exit
      box.querySelector('.rr-fire')?.classList.remove('rr-fire')
    }
    const update=nextView
    nextView=null
    if(!view && box?.open) box.close()
    else if(update && view===update[0]) paint(...update)
  }
  function release(button,action){
    clearPress()
    if(action==='forfeit' || action==='menu') armAt=performance.now()+340
    if(reduced()) return
    button.classList.add('rr-fire')
    if(action==='menu'){
      const game=get('s-game')
      game.classList.add('rr-wait')
      game.inert=true
    }else box.dataset.exit=action
    releaseTimer=setTimeout(finishRelease,192)
  }
  window.addEventListener('c9motion',()=>{if(releaseTimer && reduced()) finishRelease()})
  const flag='<path d="M5 21V4c5-5 10 4 15-1v11c-5 5-10-4-15 1"/>'
  const icons={forfeit:flag,confirm:flag,resume:'<path fill="currentColor" d="M6 4l13 8-13 8Z"/>',
    hold:'<path stroke-width="4" d="M8 5v14M16 5v14"/>',
    ok:'<path d="m4 12 5 5L20 6"/>',cancel:'<path d="m9 5-6 6 6 6M4 11h10q7 0 7 8"/>',
    clock:'<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',reload:'<path d="M4 5v6h6M4 11a8 8 0 1 1 1 6"/>'}
  const icon=name=>'<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round">'+icons[name]+'</svg>'
  function inject(){
    const tools=get('c9-tools')
    if(!tools || get('c9-give-up')) return
    const btn=document.createElement('button')
    btn.type='button'
    btn.id='c9-give-up'
    btn.innerHTML=icon('forfeit')+'경기 기권'
    bindPress(btn)
    btn.addEventListener('click',()=>{
      if(!gamePlaying || !live || !pending() || view || outdated || releaseTimer) return
      release(btn,'menu')
      // Keep the field behind the question. A cancellation resumes the same checkpoint.
      retainOptions(pending())
      stopLoop()
      paused=true
      show('quit',pending())
    })
    const before=get('build-ver')
    tools.insertBefore(btn,before?.parentNode===tools?before:null)
  }
  function stopLoop(){
    live=loading=false
    _playGen++
    gamePlaying=false
    gameSkipped=true
    inningSkip=false
    curFullCount=null
    _fcShownThisAB=false
    if(_pendingSkipResolve){
      const finish=_pendingSkipResolve
      _pendingSkipResolve=null
      finish()
    }
    _c9SaveSelection=null
    clearTimeout(_commTimer)
    _commTimer=0
    _commQ.length=0
    _commLast=0
    if(!get('s-game')?.classList.contains('rr-wait')) get('s-game')?.classList.remove('c9-menu-open')
    get('c9-menu-toggle')?.setAttribute('aria-expanded','false')
    closeSubMenu()
    get('tactic-panel')?.classList.remove('locked')
    showTacticPanel(false)
    if(typeof FlagWipe!=='undefined') FlagWipe.cancel()
    if(typeof FaceoffFX!=='undefined') FaceoffFX.stop()
    if(typeof cancelMatchFx==='function') cancelMatchFx()   // v266: 판정 연출(A · B · C급)을 걷는다 — 재개 때 다시 재생하지 않는다
    if(adInterval) clearInterval(adInterval)
    adInterval=adCallback=null
  }
  function leaveField(){
    gameSkipped=false
    G.battle=null
    G.morale={s1:0,s2:0}
    showGameHud(false)
    goScreen('lobby')
  }
  // Matchup logs use object identities. Keep those IDs across JSON serialization.
  function encode(k,v){
    if(v instanceof Set) return {__c9Set:[...v]}
    if(v && typeof v==='object'){
      const key=_mlogUidMap.get(v)
      if(key) return {...v,__c9Uid:key}
    }
    return v
  }
  function decode(k,v){
    if(!v || typeof v!=='object') return v
    if(Array.isArray(v.__c9Set)) return new Set(v.__c9Set)
    if(Number.isInteger(v.__c9Uid)){
      const n=v.__c9Uid
      delete v.__c9Uid
      _mlogUidSeq=Math.max(_mlogUidSeq,n)
      _mlogUidMap.set(v,n)
    }
    return v
  }
  function persist(){
    if(outdated) return
    const saved=saveGame(true)
    const report=()=>{
      if(failed) return
      failed=true
      gameToast('경기 저장 실패','저장 공간을 확인해 주세요. 창을 닫으면 진행 상황을 잃을 수 있습니다.','#ffad55')
    }
    if(!saved) report()
    else Promise.resolve(saved).then(r=>{ if(r?.ok===false) report(); else failed=false },report)
  }
  function fresh(){
    const p={v:1,id:makeId(),savedAt:now(),until:0}
    G.player.pendingGame=p
    return p
  }
  function retainOptions(p){
    if(!p?.state) return
    if([1,2,3].includes(gameSpeed)) p.state.speed=gameSpeed
    p.auto=!!G.autoTactic
  }
  function checkpoint(state){
    const p=pending()
    if(!live || !p || p.until || outdated) return
    const comments=state ? Array.from(get('commentary').children).slice(-10).map(el=>[el.textContent,el.className.replace(/^cl\s*/, '')]) : []
    const snap=JSON.parse(JSON.stringify({
      battle:G.battle,state,morale:G.morale,logs:[G._pitcherLog,G._batterLog],comments
    },encode))
    Object.assign(p,snap,{savedAt:now(),auto:!!G.autoTactic})
    if(state){
      p.state.stadium=G.battle.parkKey
      retainOptions(p)
    }
    persist()
  }
  function ready(){
    if(outdated || pending()) return false
    fresh()
    loading=live=true
    checkpoint(null)
    watch()
    if(document.hidden){ suspend();return false }
    return true
  }
  function prepared(){ return live && loading && !outdated }
  function begin(state){
    if(outdated || (pending() && !restoring && !prepared())) return false
    if(!pending()) fresh()
    inject()
    live=true
    paused=loading=false
    watch()
    return true
  }
  function close(){
    view=viewID=''
    nextView=null
    if(!releaseTimer && box?.open) box.close()
  }
  function reset(){
    if(live) stopLoop()
    clearInterval(timer)
    timer=null
    close()
    live=loading=paused=returning=false
    delete G.player.pendingGame
    window.C9HoldBadge.set(null)
  }
  function complete(){
    if(outdated || !live || !pending() || !current()) return false
    live=false
    reset()
    return true
  }
  function enter(){
    entered=true
    inject()
    const p=pending()
    if(!p || live || outdated) return
    if(!p.until){
      // A hard kill may not deliver pagehide. Use the last live heartbeat.
      p.until=(p.savedAt||now())+TTL
      persist()
    }
    watch()
    offer()
  }
  function suspend(){
    clearPress()
    if(releaseTimer) finishRelease()
    const p=pending()
    if(!entered || !p || outdated) return
    returning=true
    if(p.until) return
    if(!live && !paused) return
    if(live) retainOptions(p)
    p.savedAt=now()
    p.until=p.savedAt+TTL
    // No copying transient score, deck or log objects on pagehide.
    persist()
    close()
    if(live) stopLoop()
    paused=false
    leaveField()
  }
  function wake(){
    if(!entered || document.hidden || outdated) return
    if(returning && pending()?.until){
      returning=false
      if(!get('s-lobby').classList.contains('on')) goScreen('lobby')
      offer()
    }else tick()
  }
  function remaining(p){
    const m=Math.ceil(Math.max(0,p.until-now())/60000)
    return [Math.floor(m/60),m%60].map(x=>String(x).padStart(2,'0')).join(':')
  }
  function expired(p){return !!p.until && now()>=p.until}
  function tick(){
    const p=pending()
    if(!p || outdated) return
    if(p.until){
      if(expired(p)){
        if(!document.hidden) lose(p,true)
        return
      }
      const t=remaining(p)
      if(view){
        const c=get('c9-stop-time')
        if(c && c.textContent!==t){
          c.textContent=t
          c.parentNode.classList.toggle('rr-urgent',t<='01:00')
          if(!reduced()){
            c.classList.remove('rr-roll')
            void c.offsetWidth
            c.classList.add('rr-roll')
          }
        }
      }else if(!returning) window.C9HoldBadge.set(t)
    }else if(!document.hidden && (live || paused) && now()-p.savedAt>=15000){
      if(live) retainOptions(p)
      p.savedAt=now()
      persist()
    }
  }
  function watch(){
    if(!timer) timer=setInterval(tick,1000)
  }
  function intercept(){
    if(outdated || view || live) return true
    if(!pending()) return false
    offer()
    return true
  }
  function offer(){
    const p=pending()
    if(!p || outdated || !p.until) return
    if(expired(p)) return lose(p,true)
    window.C9HoldBadge.set(null)
    show('offer',p)
  }
  function resume(p){
    if(expired(p)) return lose(p,true)
    if(!current()) return
    const snap=JSON.parse(JSON.stringify(p),decode)
    const {battle,state}=snap
    if(!battle || (state && !battle.result)){
      gameToast('경기 복구 실패','저장된 경기 정보를 읽을 수 없습니다.','#ffad55')
      return
    }
    for(const d of [battle.result?.deck1,battle.result?.deck2]){
      if(!d) continue
      const sub=d.bullpen?.findIndex(x=>x.id===d.pitcher.id)
      if(sub>=0) d.bullpen[sub]=d.pitcher
    }
    close()
    window.C9HoldBadge.set(null)
    G.battle=battle
    G.morale=snap.morale
    G.autoTactic=!!snap.auto
    ;[G._pitcherLog,G._batterLog]=snap.logs
    const until=p.until
    restoring=true
    returning=false
    p.until=0
    p.savedAt=now()
    try{
      startGamePlay(state)
      if(!live) throw Error('Resume did not start')
      persist()
    }catch(e){
      if(live) stopLoop()
      p.until=until||now()+TTL
      persist()
      leaveField()
      offer()
      console.error('[resume]',e)
    }finally{ restoring=false }
  }
  function restoreComm(){
    if(restoring) for(const [text,cls] of pending().comments||[]) _commAppend(text,cls)
  }
  function phase(p){return p.state ? (p.state.inning+1)+'회'+(p.state.isBot?'말':'초'):'경기 준비'}
  function lose(p,timed){
    if(!p || p!==pending() || outdated || !current()) return
    const why=timed?'몰수패':'기권패'
    const prev=rankInt(G.player.points2)
    const change=rankDelta(p.battle?.rankStart??prev,'lose',p.battle?.match?.level??null)
    const next=rankApplyDelta(prev,change)
    const delta=next-prev
    const key=p.battle?.parkKey
    const empty=name=>({name,batters:[],pitchers:[],h:0,e:0,bb:0})
    const rec={
      id:'forfeit-'+p.id,date:new Date(timed?p.until:now()).toISOString(),opponent:'AI 상대',
      stadium:STADIUMS[key]?.name||'공터',result:'패',forfeit:why,phase:phase(p),
      score1:p.state?.score.s1||0,score2:p.state?.score.s2||0,innings1:[],innings2:[],
      box:{player:empty(G.player.name),ai:empty('AI 상대'),events:[]}
    }
    const leave=paused || live
    reset()
    // Same defeat curve as showResult. No completion rewards, personal stats or ticket refund.
    G.player.losses=(G.player.losses||0)+1
    G.player.points2=next
    lbAddWeekly(delta,'l',0)
    updateTier()
    if(delta) rankState().reachedAt=rankNow()
    if(G.season?.stats) G.season.stats.streak=0
    const career=ensureCareer()
    career.team.g++
    career.team.l++
    career.seasonGames++
    persist()
    seedHistory()
    G.history=[rec,...G.history.filter(r=>r.id!==rec.id)].slice(0,20)
    persistHistory()
    if(leave) leaveField()
    else if(get('s-lobby').classList.contains('on')) updateLobby()
    else if(get('s-records')?.classList.contains('on')) openRecords()
    show(timed?'expired':'lost',p,delta)
  }
  // A second tab must not post a result for an already settled game.
  function stale(){return outdated}
  function retire(){
    if(outdated) return
    outdated=true
    reset()
    show('other',null)
  }
  function current(){
    if(outdated) return false
    if(failed) return true
    try{
      const saved=JSON.parse(localStorage.getItem(SAVE_KEY))?.player?.pendingGame
      if(saved?.id!==pending()?.id || (saved && saved.savedAt>pending().savedAt)){
        retire()
        return false
      }
    }catch(e){ /* local storage is best effort in a private window */ }
    return true
  }
  window.addEventListener('storage',e=>{
    if(!entered || outdated || e.key!==SAVE_KEY) return
    try{
      const other=JSON.parse(e.newValue)?.player?.pendingGame
      const p=pending()
      if((p||other) && (other?.id!==p?.id || other?.savedAt>p?.savedAt || other?.until!==p?.until)) retire()
    }catch(e){}
  })
  document.addEventListener('visibilitychange',()=>document.hidden?suspend():wake())
  window.addEventListener('pagehide',suspend)
  window.addEventListener('pageshow',wake)
  window.addEventListener('focus',tick)
  function act(action){
    if(view==='other'){location.reload();return}
    if(view==='expired' || view==='lost'){close();return}
    const p=pending()
    if(!p || p.id!==viewID || outdated) return
    if(expired(p)) return lose(p,true)
    if(view==='offer'){
      if(action==='hold'){
        close()
        if(!get('s-lobby').classList.contains('on')) goScreen('lobby')
        tick()
      }else if(action==='resume') resume(p)
      else if(action==='forfeit') show('quit',p)
    }else if(view==='quit'){
      if(action==='confirm') lose(p,false)
      else if(action==='cancel') paused?resume(p):offer()
    }
  }
  function mount(){
    if(box) return
    box=document.createElement('dialog')
    box.id='c9-return-box'
    box.setAttribute('aria-labelledby','c9-stop-title')
    box.setAttribute('aria-describedby','c9-stop-description')
    document.body.appendChild(box)
    bindPress(box)
    box.addEventListener('cancel',e=>{
      e.preventDefault()
      if(view && view!=='other' && !releaseTimer) act(view==='offer'?'hold':'cancel')
    })
    box.addEventListener('click',e=>{
      const button=e.target.closest('button[data-action]')
      if(!button || !box.contains(button) || !view || releaseTimer || button.disabled) return
      const action=button.dataset.action
      if(action==='confirm' && performance.now()<armAt) return
      release(button,action)
      act(action)
    })
  }
  function board(p){
    const s=p.state
    const bases=[2,1,0].map(i=>'<i class="'+(s?.bases?.[i]?'occupied':'')+'"></i>').join('')
    const count=s?'<div class="rr-count"><span class="rr-bases">'+bases+'</span><span>B <b>'+(s.balls||0)+'</b></span><span>S <b>'+(s.strikes||0)+'</b></span><span>O <b>'+(s.outs||0)+'</b></span></div>':''
    return '<div class="rr-field"><div class="rr-sky"></div><div class="rr-phase">'+phase(p)+(s?' · '+(s.isBot?'수비':'공격'):'')+'</div>'+
      '<div class="rr-score"><span id="c9-stop-team"></span><b>'+(s?.score.s1||0)+'</b><i>:</i><b>'+(s?.score.s2||0)+'</b><span>AI 상대</span></div>'+count+'</div>'
  }
  function show(kind,p,delta){
    mount()
    view=kind
    viewID=p?.id||''
    if(releaseTimer){
      nextView=[kind,p,delta]
      return
    }
    paint(kind,p,delta)
  }
  function paint(kind,p,delta){
    const chosen={
      offer:['중단된 경기','경기를 재개할까요?','중단 후 12시간이 지나면 몰수패 처리됩니다.<br>보류해도 기한은 연장되지 않습니다.',[['resume','재개'],['hold','보류'],['forfeit','기권']]],
      quit:['경기 기권','이 경기를 기권할까요?','기권하면 1패로 기록됩니다.<br>대전권은 돌아오지 않으며 보상도 없습니다.',[['cancel','취소'],['confirm','기권 확정']]],
      lost:['기권패','경기를 기권했습니다','기권패가 기록되었습니다.',[['ok','확인']]],
      expired:['몰수패','경기 재개 시간이 지났습니다','중단 후 12시간이 지나 몰수패로 기록되었습니다.',[['ok','확인']]],
      other:['경기 정보 변경','다른 창에서 경기가 변경됐습니다','최신 경기 정보를 불러와 주세요.',[['reload','다시 불러오기']]]
    }[kind]
    const [tag,title,detail,actions]=chosen
    const time=p?.until && (kind==='offer' || kind==='quit')
    const result=kind==='lost' || kind==='expired'
    const t=time?remaining(p):''
    const timer=time?'<div class="rr-clock'+(t<='01:00'?' rr-urgent':'')+'">'+icon('clock')+'남은 시간 <b id="c9-stop-time">'+t+'</b></div>':''
    const loss=result?'<div class="rr-loss">패배 <b>+1</b><i></i>승점 <b>'+(delta===0?'변동 없음':String(delta).replace('-','−'))+'</b></div>':''
    const buttons=actions.map(([key,label],i)=>'<button type="button" data-action="'+key+'" '+(!i?'autofocus':'')+'>'+icon(key)+label+'</button>').join('')
    box.dataset.view=kind
    box.innerHTML='<div class="rr-top"><span>'+tag+'</span><i></i><b>CALLUP <em>9</em></b></div>'+
      '<h2 id="c9-stop-title">'+title+'</h2>'+(p?board(p):'')+timer+loss+
      '<p id="c9-stop-description">'+detail+'</p><div class="rr-actions">'+buttons+'</div>'
    const danger=box.querySelector('[data-action=confirm]')
    // Do not let a second tap intended for the old screen confirm a loss.
    if(danger && performance.now()<armAt){
      danger.disabled=true
      setTimeout(()=>{danger.disabled=false},Math.ceil(armAt-performance.now()))
    }
    if(p){
      get('c9-stop-team').textContent=G.player.name||'내 팀'
      const sky=document.querySelector('#s-faceoff .fo4-stadium')
      if(sky) box.querySelector('.rr-sky').style.backgroundImage=getComputedStyle(sky).backgroundImage
    }
    if(!box.open) box.showModal()
    box.querySelector('button').focus({preventScroll:true})
  }
  window.C9Interrupted={ready,prepared,begin,checkpoint,restoreComm,enter,intercept,complete,reset,stale}
  inject()
})()

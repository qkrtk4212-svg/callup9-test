/* CALL UP 9 | 경기 UI 테마. The builder injects the validated local catalogue once. */
;(function(){
  'use strict'
  const config = /*CATALOG*/
  const themes = config.themes
  const byId = new Map(themes.map(t => [t.id,t]))
  const paid = themes.filter(t => t.price > 0)
  const lines = {free:'기본 제공',standard:'스탠다드',special:'스페셜'}
  const money = n => n.toLocaleString('ko-KR') + config.currency
  const $id = id => document.getElementById(id)
  const own = t => !!t && (!t.price || (G.player.ownedUiThemes || []).includes(t.id))
  let pending = false

  // Read the incoming profile directly so that old profiles cannot inherit previous purchases.
  function restore(player){
    const ids = Array.isArray(player?.ownedUiThemes) ? player.ownedUiThemes : []
    const selected = player?.settings?.uiTheme
    const p = G.player
    p.ownedUiThemes = paid.filter(t => ids.includes(t.id)).map(t => t.id)
    if (!p.settings || typeof p.settings !== 'object' || Array.isArray(p.settings)) p.settings = {}
    p.settings.uiTheme = own(byId.get(selected)) ? selected : config.default
    const t = byId.get(p.settings.uiTheme)
    const game = $id('s-game')
    if(game){
      game.dataset.layout = t.id
      game.dataset.kit = t.kit
    }
    return t
  }
  function sync(){return restore(G.player)}
  // v263: 결제 판정 한 자리 — 가격은 이 카탈로그(tools/ui-themes/themes.json)만 정한다. 호출부가 넘긴 가격은 쓰지 않는다.
  //   로컬 결제(api.js LocalBackend.purchase)가 이 함수로 판정하고, 서버는 같은 규칙을 따른다(docs/SERVER_CONTRACT.md · POST /shop/purchase).
  function quote(sku, player){
    const t = paid.find(x => x.sku === sku)
    if(!t) return {ok:false, code:'UNKNOWN_SKU', message:'판매하지 않는 경기 UI 테마입니다.'}
    const ids = Array.isArray(player?.ownedUiThemes) ? player.ownedUiThemes : []
    if(ids.includes(t.id)) return {ok:false, code:'ALREADY_OWNED', message:t.name+' 테마는 이미 보유 중입니다.'}
    return {ok:true, id:t.id, price:t.price}
  }
  // 결제 응답의 상태를 반영한다(api.js 원칙 1 — 로컬이든 서버든 돌아온 상태가 기준)
  function adopt(state, t){
    const s = state && typeof state==='object' ? state : {}
    if(Number.isSafeInteger(s.points) && s.points>=0) G.player.points = s.points
    if(Array.isArray(s.ownedUiThemes)) G.player.ownedUiThemes = paid.filter(x => s.ownedUiThemes.includes(x.id)).map(x => x.id)
    if(!Array.isArray(G.player.ownedUiThemes)) G.player.ownedUiThemes = []
    if(t && !G.player.ownedUiThemes.includes(t.id)) G.player.ownedUiThemes.push(t.id)
  }
  function shopKey(){
    return ['uiTheme',sync().id,...G.player.ownedUiThemes].join('|')
  }
  function image(t,part){
    return '<span aria-hidden="true" class="c9t-pic '+part+'" data-view="'+t.id+'"></span>'
  }
  function settingsHTML(){
    const t = sync()
    const count = themes.filter(own).length
    return '<div class="st-row st-col" id="c9t-setting">'+
      '<div class="st-n">경기 UI 테마</div>'+
      '<button type="button" class="c9t-setting-btn" data-c9t-settings="'+t.id+'">'+
        image(t,'c9t-mini')+'<span><b>'+t.name+'</b><small>보유 '+count+' / '+themes.length+'종</small></span>'+
        '<strong>변경</strong></button></div>'
  }
  function shopHTML(){
    const active = sync().id
    const row = t => {
      const label = active===t.id ? '적용 중' : own(t) ? '보유' : money(t.price)
      return '<button type="button" class="c9t-tile" data-c9t-shop="'+t.id+'" aria-label="'+t.name+' '+label+' 미리보기">'+
        '<span class="c9t-thumb">'+image(t,'c9t-top')+image(t,'c9t-base')+'</span>'+
        '<span class="c9t-legend"><b>'+t.name+'</b><strong class="'+(own(t)?'c9t-got':'')+'">'+label+'</strong></span></button>'
    }
    const group = line => '<section class="c9t-group" data-line="'+line+'">'+
      '<h3>'+lines[line]+'</h3><div class="c9t-grid">'+paid.filter(t => t.line===line).map(row).join('')+'</div></section>'
    return '<div id="c9t-shop"><p>테마를 눌러 경기 화면을 미리 보세요. 구매한 테마는 설정에서 언제든 바꿀 수 있습니다.</p>'+
      group('standard')+group('special')+'</div>'
  }
  function redraw(){
    sync()
    invalidateShopCache()
    if(_shopCat==='uiTheme' && $id('s-shop')?.classList.contains('on')) renderShopBody(true)
    const row = $id('c9t-setting')
    if(row) row.outerHTML = settingsHTML()
  }
  async function persist(){
    try{
      const wrote = await saveGame()
      return wrote?.ok === true
    } catch {return false}
  }
  function warning(){
    gameToast('저장 확인 필요','변경 사항이 현재 실행에만 남을 수 있습니다. 저장 공간과 브라우저 설정을 확인해 주세요.','#ffb350')
  }
  async function apply(t, inShop){
    const active = sync()
    if(pending || !own(t) || active.id===t.id) return
    pending = true
    try{
      G.player.settings.uiTheme = t.id
      redraw()
      const saved = await persist()
      if(!saved) warning()
      else {
        if(!inShop) $id('c9t-setting')?.querySelector('button')?.focus({preventScroll:true})
        else document.querySelector('[data-c9t-shop="'+t.id+'"]')?.focus({preventScroll:true})
      }
    } finally {pending = false}
  }
  function requestPurchase(t){
    sync()
    if(pending || !t?.sku || own(t)) return
    const cost = money(t.price)
    const balance = G.player.points
    if(!Number.isSafeInteger(balance) || balance<t.price){
      gameToast('포인트 부족','필요 '+cost+'\n보유 '+money(Number.isSafeInteger(balance)?balance:0),'#ff9760')
      return
    }
    let accepted = false
    gameConfirm('경기 UI 테마 구매', t.name+' · '+lines[t.line]+'\n'+cost+'에 구매하시겠습니까?\n구매 후 잔액 '+money(balance-t.price), async ()=>{
      sync()
      if(accepted || pending || own(t)) return
      accepted = true
      if(G.player.points!==balance){
        gameToast('잔액 변경','현재 포인트를 확인하고 다시 시도해 주세요.','#ffb350')
        return
      }
      pending = true
      try {
        // v263: 가격 · 잔액 · 보유 확인과 차감 · 지급 · 시즌 미션 집계는 결제 쪽(Api.purchase)이 한 번에 한다.
        //   로컬은 api.js LocalBackend 가 quote() 로 판정하고, 원격은 서버가 같은 규칙으로 판정해 { points, ownedUiThemes } 를 돌려준다.
        let receipt
        try {receipt = await Api.purchase(t.sku,t.price)} catch {receipt = null}
        if(receipt && receipt.ok===false && receipt.code==='ALREADY_OWNED'){
          // 서버가 이미 보유로 아는 경우(다른 기기에서 산 뒤 등) — 차감 없이 보유만 맞춘다
          adopt(receipt.state, t)
          await persist()
          redraw()
          gameToast('이미 보유',t.name+' 테마는 이미 보유 중입니다.','#ffb350')
          return
        }
        if(!receipt?.ok){
          gameToast('구매 실패',receipt?.message || '포인트와 구매 내역을 확인해 주세요.','#ff9760')
          return
        }
        adopt(receipt.state, t)
        const saved = await persist()
        redraw()
        if(typeof updateLobby==='function') updateLobby()
        if(!saved){warning(); return}
        gameConfirm('구매 완료',t.name+'\n지금 경기 화면에 적용할까요?',()=>apply(t,true),'적용')
      } finally {pending = false}
    },'구매')
  }

  function open(id, inShop){
    if(!byId.has(id) || pending || $id('c9t-viewer')) return
    const list = inShop ? paid : themes
    let index = list.findIndex(t => t.id===id)
    if(index<0) return
    const modal = document.createElement('dialog')
    modal.id = 'c9t-viewer'
    modal.setAttribute('aria-labelledby','c9t-heading')
    modal.innerHTML =
      '<div class="c9t-wrap">'+
        '<header><span>경기 UI 테마</span><small class="c9t-index"></small>'+
        '<button type="button" data-act="close" aria-label="닫기">×</button></header>'+
        '<div class="c9t-view" role="img"></div>'+
        '<div class="c9t-nav">'+
          '<button type="button" data-act="prev" aria-label="이전 테마">‹</button>'+
          '<div aria-live="polite"><small></small><h2 id="c9t-heading"></h2></div>'+
          '<button type="button" data-act="next" aria-label="다음 테마">›</button>'+
        '</div><p class="c9t-desc"></p>'+
        '<button type="button" data-act="choose"></button>'+
      '</div>'
    const q = s => modal.querySelector(s)
    const view = q('.c9t-view')
    const button = q('[data-act="choose"]')
    function show(delta){
      index = (index+delta+list.length)%list.length
      const t = list[index]
      const active = sync().id === t.id
      modal.dataset.theme = t.id
      modal.dataset.line = t.line
      q('.c9t-index').textContent = (index+1)+' / '+list.length
      q('.c9t-nav small').textContent = lines[t.line]+(t.price && own(t)?' · 보유':'')
      q('h2').textContent = t.name
      q('.c9t-desc').textContent = t.detail
      view.setAttribute('aria-label',t.name+' 스코어보드 및 투구 조작부 미리보기')
      view.innerHTML = image(t,'c9t-top')+image(t,'c9t-base')
      button.disabled = active
      button.dataset.buy = String(!own(t))
      button.textContent = active ? '적용 중' : own(t) ? '테마 적용' :
        (inShop ? '구매하기' : '상점에서 보기')+'  ·  '+money(t.price)
    }
    function choose(){
      const t = list[index]
      modal.close()
      modal.remove()
      if(own(t)) apply(t,inShop)
      else if(inShop) requestPurchase(t)
      else {
        closeProfile()
        _shopCat = 'uiTheme'
        goScreen('shop')
        const tile = document.querySelector('[data-c9t-shop="'+t.id+'"]')
        tile?.scrollIntoView({block:'nearest',inline:'nearest'})
        tile?.focus({preventScroll:true})
        open(t.id,true)
      }
    }
    modal.onclick = event => {
      const action = event.target.closest('[data-act]')?.dataset.act
      if(action==='prev') show(-1)
      if(action==='next') show(1)
      if(action==='choose') choose()
      if(action==='close' || event.target===modal) modal.close()
    }
    modal.onkeydown = event => {
      if(event.key==='ArrowLeft' || event.key==='ArrowRight'){
        event.preventDefault()
        show(event.key==='ArrowLeft'?-1:1)
      }
      event.stopPropagation()
    }
    let start = null
    view.addEventListener('touchstart',e=>{start=e.touches[0]}, {passive:true})
    view.addEventListener('touchcancel',()=>{start=null})
    view.addEventListener('touchend', e=>{
      if(!start) return
      const dx = e.changedTouches[0].clientX - start.clientX
      const dy = e.changedTouches[0].clientY - start.clientY
      if(Math.abs(dx)>32 && Math.abs(dx)>Math.abs(dy)*1.5) show(dx<0?1:-1)
      start = null
    }, {passive:true})
    // Escape closes the native dialog without invoking choose().
    modal.addEventListener('close',()=>modal.remove(),{once:true})
    document.body.append(modal)
    show(0)
    modal.showModal()
  }
  document.addEventListener('click',e=>{
    const b = e.target.closest?.('[data-c9t-settings],[data-c9t-shop]')
    if(b) open(b.dataset.c9tShop || b.dataset.c9tSettings,!!b.dataset.c9tShop)
  })
  window.C9Themes = Object.freeze({restore,sync,settingsHTML,shopHTML,shopKey,quote})
})()

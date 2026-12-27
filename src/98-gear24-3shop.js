/* Additional controls for the v263 shop. Native filters, prices and purchase
   callbacks remain on their original buttons. Trial gear opens the existing position picker. */
window.TrialShop=(()=>{
  'use strict';
  const q=(s,el=document)=>el.querySelector(s);
  const scrolls=new Map(), controls=new WeakMap();
  const kinds=[
    ['#shop-cats','category','상품 분류'],
    ['.shop-subtabs','section','세부 분류'],
    ['.shop-clubs','club','구단']
  ];
  const resize=new ResizeObserver(changes=>{
    for(const {target} of changes)controls.get(target)?.layout();
  });
  function legacyIcons(){
    for(const card of document.querySelectorAll('#shop-body [data-product]')){
      if(q('.lab-thumb',card))continue;
      const id=card.dataset.product, product=wearProduct(id), icon=q('img.wear-ic',card);
      const button=document.createElement('button');
      button.className='lab-thumb';button.type='button';
      button.setAttribute('aria-haspopup','dialog');
      button.setAttribute('aria-label',product.name+' 상품 정보');
      icon.before(button);button.append(icon);
      button.onclick=()=>{
        const buy=q('.shop-buy',card),owned=wearOwned(id),on=wearEquipped()[product.eq]===id;
        const label=q('.shop-subtab.act').textContent;
        GearDetail.open({id,anchor:button,name:product.name,art:GearUI.original(id),desc:GearUI.description(id),
          section:(_shopCat==='costume'?'코스튬':'장비')+' · '+label,origin:product.clubName+' · '+product.edition,
          active:on,status:on?'장착 중':owned?'보유 · 미장착':'미보유',price:wearPrice(id).toLocaleString()+'P',
          actionLabel:on?'장착 해제':owned?'장착하기':'구매하기',action:()=>buy.click()});
      };
    }
  }
  function grid(slot){
    const {ids}=GearUI.groups.find(g=>g.slot===slot);
    return '<div class="shop-grid lab-sets" data-group="'+slot+'">'+ids.map(id=>{
      const {name}=GearUI.catalog.find(c=>c.id===id),full=slot==='full';
      return '<article class="shop-card lab-set" data-trial="'+id+'"'+(full?' data-outfit="'+id+'"':'')+'>'
        +'<button type="button" class="lab-thumb" aria-haspopup="dialog" aria-label="'+name+' 상품 정보">'
        +(full?'<canvas width="128" height="128" aria-hidden="true"></canvas>':'<img alt="" draggable="false">')
        +'</button><b class="shop-name">'+name+'</b><span class="lab-status"></span>'
        +'<button type="button" class="lab-try" aria-label="'+name+' 무료 체험">'+(full?'입어보기':'장착해 보기')+' ›</button></article>';
    }).join('')+'</div>';
  }
  function costumes(tabs,slot){
    return '<div class="shop-note"><b>무료 체험</b> · 그림을 누르면 상품 정보가 열립니다. 전신 코스튬, 헤어스타일, 모자는 한 번에 하나만 착용할 수 있습니다.</div>'
      +tabs+grid(slot);
  }
  function capNote(){
    return '<div class="shop-note"><b>포지션 모자</b>는 헤어스타일이나 전신 코스튬을 대신합니다. <b>구단 모자</b>는 팀 상의와 함께 착용합니다.</div>';
  }
  function equipment(cat,slot,club){
    if(cat==='costume'&&slot==='cap'){
      if(club)return '<button type="button" class="lab-all-caps" onclick="shopClub(\'\')">포지션 모자도 함께 보기 ›</button>';
      return '<h3 class="lab-subhead">포지션 모자 <span>무료 체험</span></h3>'+grid(slot)+'<h3 class="lab-subhead">구단 모자</h3>';
    }
    if(cat!=='equip'||club||!['bat','glove','catcher'].includes(slot))return '';
    return '<h3 class="lab-subhead">포지션 장비 <span>무료 체험</span></h3>'+grid(slot)+'<h3 class="lab-subhead">구단 장비</h3>';
  }
  function paint(){
    for(const card of document.querySelectorAll('#shop-body [data-trial]')){
      const id=card.dataset.trial;
      const worn=GearUI.positions.filter(p=>GearUI.items(p).includes(id));
      const status=q('.lab-status',card);
      status.textContent=worn.length?worn.slice(0,3).join(' · ')+(worn.length>3?' 외 '+(worn.length-3)+'곳':'')+' 장착 중':'미장착';
      card.dataset.worn=String(!!worn.length);
      const preview=()=>{
        const position=[GearUI.position,...worn,'SS','C','P'].find(p=>GearUI.allowed(p,id));
        GearUI.open('shop',position,id);
      };
      q('.lab-try',card).onclick=preview;
      const thumb=q('.lab-thumb',card);
      thumb.onclick=()=>GearUI.inspect(id,thumb,'포지션 선택하기',preview);
      if(!card.dataset.outfit){
        const img=q('img',thumb);if(!img.hasAttribute('src'))img.src=Wear6.icon(id);
        continue;
      }
      const dst=q('canvas',card);
      const show=pose=>{
        if(!pose)return;
        if(dst.style.width){dst.width=dst.height=128;dst.removeAttribute('style');}
        if(pose.paint){pose.paint(dst,parseFloat(getComputedStyle(dst).height));return;}   // v267: 새 도트는 의상까지 합친 그림을 이 칸 높이에 맞춰 직접 그린다
        const ctx=dst.getContext('2d',{willReadFrequently:true});
        ctx.clearRect(0,0,128,128);
        ctx.drawImage(pose.canvas,0,0);
        Wear6.apply(dst,pose.key,pose.dir,pose.i,[id],-1);
      };
      const pose=window.GearPose?.(GearUI.position,id);
      if(pose?.then)pose.then(show);else show(pose);   // v267: 새 자료를 받는 중이면 약속이 온다
    }
  }
  function makeRail(row,kind,name){
    const wrap=document.createElement('div');
    wrap.className='lab-rail';wrap.dataset.rail=kind;
    row.before(wrap);
    const key=kind==='section'?kind+':'+_shopCat:kind;
    function arrow(direction){
      const button=document.createElement('button');
      button.className='lab-arrow '+(direction<0?'lab-prev':'lab-next');
      button.type='button';
      button.setAttribute('aria-label',name+(direction<0?' 왼쪽으로':' 오른쪽으로'));
      button.onclick=()=>row.scrollBy({left:direction*Math.max(100,row.clientWidth*.72),
        behavior:document.documentElement.classList.contains('c9-rm')||
          matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
      return button;
    }
    const prev=arrow(-1),next=arrow(1);
    wrap.append(prev,row,next);
    function update(){
      if(!row.clientWidth)return;
      scrolls.set(key,row.scrollLeft);
      prev.disabled=row.scrollLeft<=1;
      next.disabled=row.scrollLeft+row.clientWidth>=row.scrollWidth-1;
    }
    function reveal(button){
      if(!button)return;
      const bounds=row.getBoundingClientRect(),rect=button.getBoundingClientRect();
      const zoom=bounds.width/row.offsetWidth||1;
      if(rect.left<bounds.left||rect.right>bounds.right)
        row.scrollLeft+=(rect.left+rect.right-bounds.left-bounds.right)/(2*zoom);
    }
    let oldWidth=0;
    function layout(force=false){
      if(!wrap.clientWidth||(!force&&oldWidth===wrap.clientWidth))return;
      oldWidth=wrap.clientWidth;
      const x=scrolls.get(key)||0;
      // Measure with both controls hidden so that they cannot cause overflow.
      wrap.classList.remove('lab-overflow');
      if(row.scrollWidth>row.clientWidth+1){
        wrap.classList.add('lab-overflow');
        row.scrollLeft=x;
        reveal(q('.act',row));
      }
      for(const button of row.children)
        button.setAttribute('aria-pressed',String(button.classList.contains('act')));
      update();
    }
    row.addEventListener('scroll',update,{passive:true});
    row.addEventListener('keydown',e=>{
      const buttons=[...row.children],idx=buttons.indexOf(e.target);
      const move={ArrowLeft:idx-1,ArrowRight:idx+1,Home:0,End:buttons.length-1}[e.key];
      if(typeof move!=='number')return;
      e.preventDefault();
      const target=buttons[Math.max(0,Math.min(move,buttons.length-1))];
      target.focus({preventScroll:true});reveal(target);
    });
    // Native touch panning keeps kinetic scrolling and vertical page gestures.
    // Capture mouse input only after the drag threshold so clicks still select.
    let grab=null,dragged=false;
    row.addEventListener('pointerdown',e=>{
      dragged=false;
      if(e.pointerType!=='mouse'||e.button!==0||row.scrollWidth<=row.clientWidth)return;
      grab={id:e.pointerId,x:e.clientX,left:row.scrollLeft,scale:row.offsetWidth/row.getBoundingClientRect().width};
    });
    row.addEventListener('pointermove',e=>{
      if(!grab||e.pointerId!==grab.id||!(e.buttons&1))return;
      const dx=e.clientX-grab.x;
      if(!dragged){
        if(Math.abs(dx)<5)return;
        row.setPointerCapture(e.pointerId);
        dragged=true;row.classList.add('lab-drag');
      }
      row.scrollLeft=grab.left-dx*grab.scale;
    });
    function end(){
      grab=null;row.classList.remove('lab-drag');
    }
    for(const type of ['pointerup','pointercancel','lostpointercapture'])row.addEventListener(type,end);
    row.addEventListener('pointerleave',()=>{if(!dragged)end()});
    row.addEventListener('click',e=>{
      if(dragged&&e.detail){e.preventDefault();e.stopImmediatePropagation();dragged=false}
    },true);
    controls.set(wrap,{layout});
    return wrap;
  }
  function mount(){
    resize.disconnect();
    const shop=q('#s-shop');
    legacyIcons();
    for(const [selector,kind,name] of kinds){
      const row=q(selector,shop);
      if(!row)continue;
      const wrap=controls.has(row.parentElement)?row.parentElement:makeRail(row,kind,name);
      controls.get(wrap).layout(true);
      resize.observe(wrap);
    }
    paint();
  }
  window.addEventListener('gear-change',paint);
  window.addEventListener('gear-close',paint);
  document.fonts.ready.then(()=>{if(q('#s-shop .lab-rail'))mount()});
  return Object.freeze({mount,costumes,capNote,equipment});
})();

/* v265: 장비 V24 경기 연결(원본 gearlab24/game/game.js, 시험 경기 부분 제외) */
/* CALLUP9 v263 · Position equipment. No writes to the user's original game.
   Use the defense roles chosen by setFieldDefense(), not a card's printed position.
   Turn today’s batting slot back into its position for every reused runner actor. */
const Try6=window.Try6=(()=>{
  'use strict';
  const batting=['C','SS','CF','1B'];
  const fids={pitcher:'P',catcher:'C','1b':'1B','2b':'2B','3b':'3B',ss:'SS',lf:'LF',cf:'CF',rf:'RF'};
  const gloves=['crab','plant','mech'], duration={fire:280,wave:300,bolt:210};
  const cache=new Map(), images=new WeakMap(), frames=new WeakMap();
  let serial=0, ready=false, trial='', launching=false, fire=null, grab=null, loose=false, readySince=null;
  const suits=new Set(GearUI.groups.find(g=>g.slot==='full').ids);
  const by=id=>document.getElementById(id);
  const canvas=(size=128)=>{const c=document.createElement('canvas'); c.width=c.height=size; return c;};
  const cardId=c=>typeof c==='string'?c:c?.id;
  function position(a,role){
    if(!a)return null;
    if(actorKind(a,role).fielder)return fids[a._id||a.id]||null;
    const roster=G.battle?.result?.deck1?.batters||G.battle?.playerDeck?.batters;
    const card=trialRoster.get(a),id=cardId(card)||c9RosterByActor.get(a);
    if(!roster||!card&&!id)return null;
    let j=card?roster.indexOf(card):-1;
    if(j===-1&&id)j=roster.findIndex(candidate=>cardId(candidate)===id);
    return batting[j]||null;
  }
  function assignedCard(pos){
    const d=gamePlaying?G.battle?.result?.deck1:
      (by('s-deck').classList.contains('on')?G.deck:getActiveDeck());
    return pos==='P'?d?.pitcher:d?.batters?.[batting.indexOf(pos)];
  }
  window.GearPlayerName=pos=>{
    const ref=assignedCard(pos);
    if(!ref)return;
    return (typeof ref==='string'?findCard(ref):ref)?.name;
  };
  window.GearPose=(pos,id,items=[id])=>{
    if(!ready)return null;
    const bat=Object.hasOwn(duration,id);
    const source=bat?'batter_swing_back.BODY_RIGHT_HEAD_UP':
      ['rocket','shell','diver'].includes(id)?'catcher_catch_back.BACK':
      pos==='C'?'runner_anchor.DOWN-RIGHT':pos==='P'?'pitcher_anchor.DOWN':'fielder_anchor.DOWN-RIGHT';
    const wanted=bat?6:source.startsWith('catcher')?1:source.startsWith('pitcher')?2:0;
    let poseId=source+'.00',fr=packFrame(poseId);
    for(let index=0;index<12;index++){
      const id=source+'.'+String(index).padStart(2,'0'), choice=packFrame(id);
      if(choice&&frame(choice)?.i===wanted){fr=choice;poseId=id;break}
    }
    if(!fr||!frame(fr))return null;
    const {key,dir,i}=frame(fr),c=canvas();
    const kit=!items.some(item=>suits.has(item))&&typeof C9Wear!=='undefined'?C9Wear.tex(fr.texture):null;
    const layer=kit?.naturalWidth?kit:packTexture(fr),card=cardId(assignedCard(pos));
    const preview=card&&c9FaceKit?c9FaceKit.cell(layer,fr,poseId,card):null;
    copy(c,preview?.image||layer,preview?.frame||fr);
    return {canvas:c,key,dir,i};
  };
  function frame(fr){
    let data=frames.get(fr);
    if(data) return data;
    const row=WEAR_MAP[fr.texture]?.[fr.y>>7];
    if(!row) return null;
    const [key,name,order]=row;
    const dir=ShopKit.directions.indexOf(name), i=order[fr.x>>7];
    if(dir<0 || i==null) return null;
    data={key,dir,i,local:{...fr,x:0,y:0}};
    frames.set(fr,data);
    return data;
  }
  function pose(a,role,native){
    if(!ready || a!==SC.fielders.pitcher) return native;
    if(!native?.clip.startsWith('pitcher.anchor.') || !GearUI.items('P','pitcher').includes('shades') || actorIsRival(a,role)){
      readySince=null;return native;
    }
    const now=performance.now();
    if(readySince===null) readySince=now;
    return packClipFrame(native.clip,(now-readySince)*Math.max(1,gameSpeed),true) || native;
  }
  function copy(c,im,fr){
    const cx=c.getContext('2d',{willReadFrequently:true});
    cx.imageSmoothingEnabled=false;
    cx.clearRect(0,0,128,128);
    cx.drawImage(im,fr.x,fr.y,128,128,0,0,128,128);
  }
  // A full suit needs the stock silhouette and materials. Skip the team
  // texture before c9CardCell maps this player's face onto the stock sheet.
  function full(a,role,fr){
    if(!ready)return false;
    const data=frame(fr);
    return !!data&&GearUI.items(position(a,role),data.key).some(item=>suits.has(item));
  }
  function cell(im,fr,card,a,role){
    if(!ready || actorIsRival(a,role)) return null;
    const data=frame(fr);
    if(!data) return null;
    const {key,dir,i,local}=data,pos=position(a,role);
    if(!pos)return null;
    const items=GearUI.items(pos,key);
    if(!items.length) return null;
    const src=card?.image??im, rect=card?.frame??fr;
    let elapsed=(key==='fielder.catch'||key==='fielder.dive')?-2:-1;
    if(grab && grab.a===a && items.includes(grab.item)){
      const age=performance.now()-grab.t;
      if(age>=175 || gameSkipped || inningSkip) grab=null;
      else elapsed=age;
    }
    if(!images.has(src)) images.set(src,++serial);
    const id=images.get(src)+'/'+key+'/'+dir+'/'+i+'/'+pos+'/'+items.join('.');
    if(elapsed<0){
      const found=cache.get(id);
      if(found){cache.delete(id);cache.set(id,found);return found;}
    }
    const c=canvas();
    copy(c,src,rect);
    const separate=elapsed>=0 && grab?.item==='crab';
    Wear6.apply(c,key,dir,i,items,elapsed,separate);
    const rec={image:c,frame:local};
    if(separate){
      // Match the current hand pose, including on a running catch or dive.
      const layer=grab.layer;
      layer.getContext('2d').clearRect(0,0,layer.width,layer.height);
      Wear6.effect(layer,key,dir,i,['crab'],elapsed);
      rec.glow=layer;
    }
    if(elapsed<0){
      if(cache.size>=152) cache.delete(cache.keys().next().value);
      cache.set(id,rec);
    }
    return rec;
  }
  function fair(event){
    return ['1루타','2루타','3루타','홈런','실책'].includes(event.outcome)
      || (event.outcome==='out' && !!event.outType && event.outType!=='삼진');
  }
  function flight(){loose=true;}
  function caught(a){
    if(!loose || !a)return false;
    loose=false;
    if(!ready || !a.vis || gameSkipped || inningSkip || actorIsRival(a,'fielder'))return false;
    const item=GearUI.items(position(a,'fielder'),'fielder').find(x=>gloves.includes(x));
    if(!item)return false;
    grab={a,item,t:performance.now(),layer:item==='crab'?canvas(192):null};
    return true;
  }
  function contact(a){
    if(!ready || !a?.vis || gameSkipped || inningSkip || actorIsRival(a,'plain'))return false;
    const item=GearUI.items(position(a,'plain'),'batter').find(x=>Object.hasOwn(duration,x));
    if(!item)return false;
    const pose=packClipFrame('batter.swing_back.BODY_RIGHT_HEAD_UP',SWING_CONTACT_MS);
    const now=performance.now(),act=a.act?.kind==='swing'?a.act:null;
    const rate=act?SWING_CLIP_MS/act.dur:Math.max(1,gameSpeed);
    const t=act?Math.max(now-32/rate,act.t0+SWING_CONTACT_MS/rate):now;
    fire={x:a.x,y:a.y,z:a.z||0,t,pose,item,rate,layer:canvas(192)};
    return true;
  }
  // V263 warps source 6/7/8 into 48/48/80 ms. Keep the trail aligned
  // with the native bat tip while the plate stays in the same world position.
  function fireMs(age){
    return age<96?age*(40/48):age-16;
  }
  function trailVisible(){return !!fire && performance.now()>=fire.t}
  function fireLayer(ctx){
    if(!fire)return;
    const {x,y,z,t,pose,item,layer,rate}=fire, dt=(performance.now()-t)*rate;
    if(dt<0)return;
    const age=fireMs(dt);
    if(age>=duration[item] || gameSkipped || inningSkip || G._userDefenseHalf){fire=null;return;}
    const fr=pose.frame, {key,dir,i}=frame(fr);
    const g=vS*SPR_K*BG_SPR_K*clipBodyScale(pose.clip)*(fr.scale||1);
    const dx=TX(x)-(fr.pivot[0]+clipRegX(pose.clip))*g, dy=TY(y)-fr.pivot[1]*g-z*vS;
    layer.getContext('2d').clearRect(0,0,layer.width,layer.height);
    Wear6.effect(layer,key,dir,i,[item],age);
    drawEffect(ctx,layer,dx,dy,g);
  }
  function drawEffect(ctx,layer,dx,dy,g){
    ctx.save();
    ctx.imageSmoothingEnabled=false;
    // 32px of overscan on every side. The inner 128px must match the
    // fractional origin and scale of the game's c9DrawPlayerCell exactly.
    ctx.drawImage(layer,dx-32*g,dy-32*g,g*192,g*192);
    ctx.restore();
  }

  const labels={P:'투수',C:'포수','1B':'1루수','2B':'2루수','3B':'3루수',SS:'유격수',LF:'좌익수',CF:'중견수',RF:'우익수'};
  function currentPos(mode){
    if(mode==='deck'&&G.activePool!=null){
      if(typeof G.activePool==='number')return batting[G.activePool]||'C';
      if(['pitcher','bp0','bp1'].includes(G.activePool))return 'P';
    }
    return GearUI.position||'SS';
  }
  function refresh(){
    for(const mode of ['shop','deck']){
      const bar=by('lab-bar-'+mode);
      const row=bar.querySelector('.lab-icons'),pos=currentPos(mode),ids=GearUI.items(pos);
      const count=GearUI.positions.filter(p=>GearUI.items(p).length>0).length;
      const desc=bar.querySelector('.lab-hint');
      desc.textContent=labels[pos]+' '+(ids.length?ids.length+'개':'미착용')+' · '+count+'/9 장착';
      row.replaceChildren();
      for(const id of ids.slice(0,3)){
        let im=new Image(),url=Wear6.icon(id);
        if(!url)continue;
        im.src=url; im.alt=GearUI.catalog.find(p=>p.id===id)?.name||'';im.dataset.id=id;
        row.append(im);
      }
    }
  }
  function install(mode,container){
    const bar=document.createElement('div');
    bar.id='lab-bar-'+mode;bar.className='lab-locker';
    bar.innerHTML='<button type="button" class="lab-open"><span class="lab-main"><b>포지션 장비 <i>›</i></b><span class="lab-hint"></span></span><span class="lab-icons"></span></button>';
    bar.querySelector('.lab-open').onclick=e=>{
      const icon=e.target.closest('img[data-id]');
      if(icon)GearUI.inspect(icon.dataset.id,e.currentTarget,'장비 변경',()=>GearUI.open(mode,currentPos(mode),icon.dataset.id));
      else GearUI.open(mode,currentPos(mode));
    };
    if(mode==='shop')container.before(bar);else container.prepend(bar);
  }
  function refreshCache(){cache.clear();grab=null;fire=null;readySince=null;refresh()}
  function running(){return !!gamePlaying}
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
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
  return Object.freeze({cell,full,contact,caught,flight,fireLayer,drawEffect,trailVisible,fair,frame,pose,position,running,refresh,reset,fireMs});
})();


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
  /* v267: 새 도트(DOT9) 미리보기 — 얼굴 · 의상 · 장비를 DOT9 가 한 번에 합치므로 Wear6 를 덧칠하지 않는다.
     배트는 옆으로 다 뻗은 순간, 포수 장비는 앉은 등과 선 앞모습, 그 밖은 앞모습. */
  const dots=()=>typeof DOT9!=='undefined'&&DOT9.on;
  const dotsSoon=()=>typeof DOT9!=='undefined'&&DOT9.wanted&&DOT9.state!=='fail';
  const SWING='batter.swing_back.BODY_RIGHT_HEAD_UP';
  function views(pos,id){
    if(Object.hasOwn(duration,id))return [[SWING,600]];
    if(['rocket','shell','diver'].includes(id))return [['catcher.anchor.UP',0],['catcher.stand.DOWN-RIGHT',0]];
    return [[gloves.includes(id)||!['P','C'].includes(pos)?'fielder.anchor.DOWN-RIGHT':pos==='P'?'pitcher.stand.DOWN':'runner.anchor.DOWN-RIGHT',0]];
  }
  /* 이 차림에 필요한 층(몸 · 얼굴 · 의상 · 장비)이 다 도착하면 풀린다(못 받은 층은 빼고 그린다) */
  function layersOf(role,card,wear){
    const L=DOT9.look({role,id:DOT9_DATA.people[card]?card:'user',kit:'blue',...wear});
    return Promise.all([L.body,L.file,...L.layers,...L.hats.map(h=>'hat/'+h)].map(n=>DOT9.load(n).catch(()=>{})));
  }
  /* 도트 판을 화면 칸에 — 되도록 화면 점의 정수 배(도트 크기가 고르다), 많이 어긋나면 부드럽게 줄인다. box = 칸 높이(CSS px, 없으면 한 도트 = 1px) */
  function fitTo(dst,src,box,most=1.2){
    const d=window.devicePixelRatio||1,k=(box||src.height)*d/src.height,n=Math.max(1,Math.round(k)),whole=n/k>.75&&n/k<most,m=whole?n:k;
    let im=src;
    if(!whole){const f=Math.ceil(k)+1;im=canvas();im.width=src.width*f;im.height=src.height*f;const c=im.getContext('2d');c.imageSmoothingEnabled=false;c.drawImage(src,0,0,im.width,im.height);}
    dst.width=Math.round(src.width*m);dst.height=Math.round(src.height*m);
    dst.style.width=dst.width/d+'px';dst.style.height='auto';dst.style.maxWidth='100%';
    const c=dst.getContext('2d');c.imageSmoothingEnabled=!whole;c.imageSmoothingQuality='high';c.drawImage(im,0,0,dst.width,dst.height);
  }
  /* 크기가 정해진 칸(w×h CSS px)을 꽉 채우는 판 — 그림은 가운데. CSS 가 다시 늘리거나 줄이지 않는다 */
  function boxed(src,w,h){
    const d=window.devicePixelRatio||1,f=canvas(),o=canvas();fitTo(f,src,Math.min(h,w*src.height/src.width),1.001);
    o.width=Math.round(w*d);o.height=Math.round(h*d);o.getContext('2d').drawImage(f,(o.width-f.width)>>1,(o.height-f.height)>>1);return o;
  }
  /* 그림마다 실제로 칠해진 너비만 잘라 발 자리를 맞춰 나란히 놓는다(위쪽은 높은 모자 몫 16칸) */
  function compose(frames,card,wear,gap=5){
    const top=Math.max(0,Math.min(...frames.map(f=>f.ink[1]))-16),h=126-top,cut=[];
    for(const f of frames){
      const im=DOT9.plain(f,false,card,wear);if(!im)continue;
      const c=canvas(),x=c.getContext('2d',{willReadFrequently:true});x.drawImage(im,0,0);
      const p=x.getImageData(0,0,128,128).data;let a=f.ink[0],b=f.ink[2];
      for(let i=3;i<p.length;i+=4)if(p[i]){const u=(i>>2)%128;if(u<a)a=u;if(u>b)b=u;}
      cut.push([c,a,Math.min(b,127)-a+1]);
    }
    const out=canvas(),x=out.getContext('2d');out.width=cut.reduce((w,q)=>w+q[2]+gap,gap);out.height=h;
    let at=gap;for(const [c,a,w] of cut){x.drawImage(c,a,top,w,h,at,0,w,h);at+=w+gap;}
    return out;
  }
  const painting=new WeakMap();
  function dotPose(pos,id,items){
    const card=cardId(assignedCard(pos)),wear={fit:DOT9.fit(),items:[...items]};
    const frames=views(pos,id).map(([key,ms])=>DOT9.clipFrame(key,ms).frame);
    const late=Promise.all(frames.map(f=>wear.items.includes('hunter269')
      ?Hunter269.warm(...f.dot):layersOf(f.dot[0],card,wear)));
    return {key:'dots',dir:0,i:0,
      get canvas(){const c=canvas(),im=DOT9.plain(frames[0],false,card,wear);if(im)c.getContext('2d').drawImage(im,0,0);return c;},
      /* dst 에 그린다. 층이 다 있으면 바로, 늦으면 0.4초 뒤에 있는 대로 그리고 도착하면 다시 그린다. box = 칸 높이(CSS px). one = 첫 모습만, box×box 칸 가운데 */
      paint(dst,box,one){
        const mine={};painting.set(dst,mine);let done=false;
        const draw=()=>{
          if(painting.get(dst)!==mine||!dots())return;
          if(!one)return fitTo(dst,compose(frames,card,wear),box);
          const o=boxed(compose(frames.slice(0,1),card,wear),box,box);dst.width=o.width;dst.height=o.height;dst.getContext('2d').drawImage(o,0,0);
        };
        late.then(()=>{done=true;draw();setTimeout(draw,150);});   // 덜 그린 칸은 0.12초 동안 그대로 돌아온다 → 한 번 더
        setTimeout(()=>{if(!done)draw();},400);
      }};
  }
  /* 전신 코스튬의 상품 그림(옛 선수가 입은 모습)만 새 도트로 바꾼다. 다른 상품 그림에는 선수가 없다. 작은 칸에는 머리와 가슴만 */
  const icons=new Map();
  window.GearIcon=(img,id)=>{
    if(!suits.has(id)||!dotsSoon()||!DOT9_DATA.gear?.[id])return;
    const wear={fit:null,items:[id]},show=url=>{if(url)img.src=url;img.style.visibility='';};
    img.style.visibility='hidden';
    (async()=>{
      if(!await DOT9.boot()||!dots())return show();
      await layersOf('fielder','user',wear);
      const cs=getComputedStyle(img),d=window.devicePixelRatio||1,v=p=>parseFloat(cs[p])||0;
      const w=(v('width')||60)-v('paddingLeft')-v('paddingRight'),h=(v('height')||60)-v('paddingTop')-v('paddingBottom'),key=[id,w,h,d].join('/');
      if(!icons.has(key)){
        await new Promise(r=>setTimeout(r,150));
        let c=compose([DOT9.clipFrame('fielder.anchor.DOWN-RIGHT',0).frame],'user',wear,1);
        if(h<50){const t=canvas();t.width=c.width;t.height=66;t.getContext('2d').drawImage(c,0,0);c=t;}
        icons.set(key,boxed(c,w,h).toDataURL());
      }
      show(icons.get(key));
    })().catch(()=>show());
  };
  window.GearPose=(pos,id,items=[id])=>{
    if(dots())return dotPose(pos,id,items);
    if(dotsSoon())return DOT9.boot().then(()=>window.GearPose(pos,id,items));   // v267: 받는 중 — 옛 선수가 잠깐 비치지 않게 기다린다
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
    if(native?.frame.dot){readySince=null;return native;}   // v267: 새 그림에는 렌즈 반짝임 차례가 없다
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
    const items=GearUI.items(position(a,'fielder'),'fielder');
    if(dots()&&items.includes('hunter269'))return true;
    const item=items.find(x=>gloves.includes(x));
    if(!item)return false;
    grab={a,item,t:performance.now(),layer:item==='crab'||dots()?canvas(192):null};
    return true;
  }
  function contact(a){
    if(!ready || !a?.vis || gameSkipped || inningSkip || actorIsRival(a,'plain'))return false;
    const items=GearUI.items(position(a,'plain'),'batter');
    if(dots()&&items.includes('hunter269')){Hunter269.contact(a);return true;}
    const item=items.find(x=>Object.hasOwn(duration,x));
    if(!item)return false;
    const pose=packClipFrame('batter.swing_back.BODY_RIGHT_HEAD_UP',SWING_CONTACT_MS);
    if(pose.frame.dot&&!swingTrack())return false;   // v267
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
    if(grab&&dots())gripLayer(ctx);   // v267
    if(!fire)return;
    const {x,y,z,t,pose,item,layer,rate}=fire, dt=(performance.now()-t)*rate;
    if(dt<0)return;
    const age=fireMs(dt);
    if(age>=duration[item] || gameSkipped || inningSkip || G._userDefenseHalf){fire=null;return;}
    const fr=pose.frame;
    const g=vS*SPR_K*BG_SPR_K*clipBodyScale(pose.clip)*(fr.scale||1);
    const dx=TX(x)-(fr.pivot[0]+clipRegX(pose.clip))*g, dy=TY(y)-fr.pivot[1]*g-z*vS;
    if(fr.dot){swingLayer(layer,item,age);drawEffect(ctx,layer,dx,dy,g);return;}   // v267
    const {key,dir,i}=frame(fr);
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

  /* ── v267: 새 도트의 배트 궤적 · 글러브 효과 ──────────────────────────────
     배트 끝이 지나간 길을 새 그림에서 읽고(DOT9.spot), 길 바깥쪽의 칸마다 길 위의 자리 s · 떨어진 거리 r · 지나간 때 t 를 한 번만 구해 둔다.
     매 프레임 그 셋으로 칸의 색을 정한다 → 효과 한 점이 그림의 도트 하나와 같은 크기이고 번지지 않는다.
     불 · 물결 · 벼락의 모양새와 색, 지속 시간(duration · 글러브 175 ms)은 v266 효과를 따른다. */
  const clamp=(v,a,b)=>Math.max(a,Math.min(v,b)),abgr=h=>(255<<24|(h&255)<<16|h&65280|h>>16)>>>0;
  const rnd=i=>{let n=Math.imul(i+503,0x9e3779b1);n=Math.imul(n^n>>>13,0x85ebca6b);return ((n^n>>>16)>>>0)/4294967296;};
  let track=null;
  function swingTrack(){
    if(track)return track;
    const spot=ms=>DOT9.spot(DOT9.clipFrame(SWING,ms).frame,'bat'),hit=spot(640),end=spot(790);
    if(!hit||!end)return null;
    // 임팩트 그림은 손잡이가 손에 가려 손잡이 쪽 끝이 잡힌다 → 가운데 너머 배트 머리로 옮긴다
    const far=hit.x<hit.gx,x=far?hit.gx+(hit.gx-hit.x)*.78:hit.x,y=far?hit.gy+(hit.gy-hit.y)*.78:hit.y;
    const n=Math.hypot(end.x-end.gx,end.y-end.gy)||1,ux=(end.x-end.gx)/n,uy=(end.y-end.gy)/n,fine=[];let s=0;
    // 배트 머리 아래에서 올라와(-32 ms) 임팩트(0)를 지나 헬멧 위를 돌아, 배트가 왼쪽 위로 다시 나오는 자리(80)까지. 길은 늘 배트와 직각이다
    for(const [p,t0,t1,k] of [[[x-3,y+15,x-1,y+10,x+.5,y+5,x,y],-32,0,40],[[x,y,x-7,y-70,end.x-uy*60,end.y+ux*60,end.x,end.y],0,80,260]])
      for(let q=0;q<=k;q++){
        const u=q/k,v=1-u,w=[v*v*v,3*u*v*v,3*u*u*v,u*u*u],e=[-v*v,v*v-2*u*v,2*u*v-u*u,u*u],sum=(a,o)=>a[0]*p[o]+a[1]*p[2+o]+a[2]*p[4+o]+a[3]*p[6+o];
        const X=sum(w,0),Y=sum(w,1),dx=sum(e,0),dy=sum(e,1),m=Math.hypot(dx,dy)||1,last=fine[fine.length-1];
        if(last)s+=Math.hypot(X-last.x,Y-last.y);
        fine.push({x:X,y:Y,nx:-dy/m,ny:dx/m,s,t:t0+(t1-t0)*u});
      }
    const near=new Map();
    for(const q of fine)for(let r=0;r<=32;r+=.5){
      const X=q.x+q.nx*r+32,Y=q.y+q.ny*r+32,a=Math.round(X),b=Math.round(Y),e=(X-a)**2+(Y-b)**2,c=b*192+a,o=near.get(c);
      if(a>=0&&b>=0&&a<192&&b<192&&(!o||e<o[0]))near.set(c,[e,q.s,r,q.t]);
    }
    return track={fine,cells:[...near].map(([c,[,s,r,t]])=>[c,s,r,t])};
  }
  function flame(s,r,z){
    if(z>=184)return 0;
    const fade=clamp((164-z+16*Math.sin(s*.23)+8*Math.sin(s*.62))/109,0,1),w=fade*clamp(.74+z*.024,.74,1)*clamp(.04+s*.1,.04,1);
    const h=(r-3.3-Math.min(1,z/168)*5)/w;if(w<.04||h<0)return 0;
    const tail=s+h*.52+Math.sin(h*.4+s*.12)*1.85,curl=Math.sin(tail*.37+.58*Math.sin(tail*.19)+.012*z)*.5+.5;
    const v=h/(8.4+10.1*curl*curl+2.4*Math.sin(tail*.13)+1.75*Math.sin(tail*.91)),core=Math.abs(h-2.6-.85*Math.sin(s*.39));if(v>1)return 0;
    if(core<.65&&z<63)return 0xfffbb4;
    if(core<1.55)return z<103?0xffed4d:0xffab0a;
    if(fade<.47)return v>.54?0xd72c04:v>.22?0xff7000:0xffb20d;
    return v>.84?0xcc2006:v>.61?0xfc4000:v>.42?0xff8505:v>.21?0xffc414:0xff6906;
  }
  // 물마루 두 가지. 오른쪽이 배트가 나아가는 쪽 — W 거품 · w 옅은 물 · c 밝은 물 · b 짙은 물 · B 그늘
  const surf=[`
........WWWWW.......
.....WWWwwwwWWW.....
....WwwccccwwwWWW...
...WwcccccccwwwwWW..
..WwcccbbbbccwWwwWW.
..Wwccbb..bbcwW.WwW.
.WwcccB.....bwWW.WW.
.WwccbB......bWw..W.
WwcccbB.......WW....
WwccbbB........W.W..
WwccbbB.............
wcccbbBB............
wcccbbbBB...........
ccccbbbbBBB.........
ccccbbbbbbBBBB......`,`
.....WWWW.....
...WWwwwwWW...
..WwccccwwWW..
.WwccbbbcwWWW.
.Wwcb...bwW.W.
Wwccb....WW...
WwcbB.....W...
wccbB.........
wccbbB........
cccbbbBB......
ccccbbbbBBB...`].map(a=>a.trim().split('\n')),crests=[13,39,67,93,121,147];
  const sea={W:0xf4feff,w:0xa6f2ff,c:0x1cd2f4,b:0x0498d9,B:0x0368ae};
  function tide(s,r,z){
    const u=r-3-Math.min(1,z/150)*6,wash=clamp((172-z+14*Math.sin(s*.22)+10*Math.cos(s*.45))/100,0,1);if(u<0)return 0;
    for(let j=0;j<6;j++){
      const m=surf[j%2],X=Math.floor(s-crests[j]+m[0].length*.5),Y=m.length-1-Math.floor(u+(z<48?(48-z)*.2:z>112?(z-112)*.3:0));   // 물에서 솟았다가 가라앉는다
      const c=z<147&&m[Y]?.[X];if(c&&c!=='.')return sea[c];
    }
    const v=u/((6+1.7*Math.sin(s*.24)+1.3*Math.cos(s*.39)+.74*Math.sin(s*.73))*wash*clamp(.3+s*.13,.3,1));if(!(v<=1))return 0;
    if(v>.7&&v<.9&&Math.sin(s*.42)>.1||u<=.7&&Math.cos(s*.19)>.24)return 0xbbfaff;
    return v<.14?0x064995:v<.32?0x028ce2:v<.54?0x02daf5:v<.82?0x0498d9:0x0065aa;
  }
  function pen(px){
    const dot=(x,y,c)=>{x=Math.round(x)+32;y=Math.round(y)+32;if(x>=0&&y>=0&&x<192&&y<192)px[y*192+x]=abgr(c);};
    const disc=(x,y,r,c)=>{if(r<.75)return dot(x,y,c);for(let b=Math.ceil(y-r-.24);b<=y+r+.24;b++)for(let a=Math.ceil(x-r-.24);a<=x+r+.24;a++)if((a-x)**2+(b-y)**2<=(r+.24)**2)dot(a,b,c);};
    const line=(a,b,r,c)=>{const n=Math.ceil(Math.max(Math.abs(b[0]-a[0]),Math.abs(b[1]-a[1])))||1;for(let j=0;j<=n;j++)disc(a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n,r,c);};
    return {dot,disc,line};
  }
  // 길에서 바깥으로 r, 지나온 쪽으로 back 만큼 떨어진 점
  const off=(a,r,back=0)=>[a.x+a.nx*r-a.ny*back,a.y+a.ny*r+a.nx*back];
  /* 불티 · 물방울: 저마다 태어난 자리 · 속도 · 수명이 정해져 있다 */
  function spray(p,path,t,water){
    for(let j=0;j<48;j++){
      const a=path[Math.round(j*(path.length-1)/47)],z=t-a.t;if(z<0)break;
      const A=rnd(7*j),B=rnd(7*j+1),C=rnd(7*j+2),life=(water?220:200)*(j===47?1:.54+.46*A),u=z/life;if(u>1)continue;
      const back=(B-.5)*u*12,r=6+C*5+(6+14*A)*(water?4*u*(1-u*.86):u),[x,y]=off(a,r,back);
      if(water){
        const f=y+u*u*5,m=(1.3+1.35*B)*(1-u*.73);
        if(m>=1.4)p.disc(x,f+.65,m,0x005c9d);
        p.disc(x,f,m*.74,B<.6?0x4cecff:0xbefaff);if(m>1)p.dot(x-.5,f-.75,0xfaffff);
      }else{
        if(B>.32&&u<.81)p.line([x,y],off(a,r+3.3*B,back+.65),.83,0xff4a04);
        p.disc(x,y,(.97+B*.91)*(1-.65*u),u<.41?0xfff856:u<.71?0xffbb09:0xff5b05);
      }
    }
  }
  function lightning(p,path,t){
    const strands=[];let last=null,j=0,next=0,fork=8;
    for(const a of path){
      if(a.t>t)break;
      const tip=a.t===0||a.t===80,head=a.t>t-.4&&a.t<80;if(!tip&&!head&&a.s<next)continue;
      const z=t-a.t,k=rnd(3*j),life=92+34*rnd(3*j+1),v=off(a,tip?5:(j%2?4.5:10)+k*3);
      if(z<life&&last&&last.on)strands.push([last.v,v,z,0]);
      if(!head&&j%2===0&&a.s>=fork){
        fork=a.s+14+4*k;
        if(z<life){
          const d=rnd(3*j+2)>.15?1:-1,l=3+k*5,b=off(a,16+k*3,d*l),c=off(a,17+k*3,d*(l-5));
          strands.push([v,b,z,1],[b,c,z,1],[c,off(a,22+k*6,d*(l+3)),z,2]);
        }
      }
      next=a.s+3.6+rnd(j+221)*6;last={v,on:z<life};j++;
    }
    for(const [r0,color] of [[2.42,()=>0x6003b6],[1.43,z=>z>94?0xe197ff:0xffc812],[.54,z=>z<47?0xffffff:0xfffb89]])
      for(const [a,b,z,k] of strands){
        if(r0<1&&z>74||r0>2&&z>96)continue;
        p.line(a,b,(r0-k*.43)*clamp((133-z)/83,.33,1),color(z));
      }
    for(const a of path){
      const z=t-a.t;if(a.t<0||Math.abs(a.t%20)>1e-6||z<0||z>=130)continue;
      const [x,y]=off(a,5.2+z*.067);
      if(z<45){p.line([x-4,y],[x+4,y],.7,0xffea20);p.line([x,y-4],[x,y+4],.7,0xffea20);p.disc(x,y,1.55,0xffffff);}
      else p.disc(x,y,z<98?1.05:.5,z<95?0xfffa5e:0xe1b5ff);
    }
  }
  function sheet(layer,paint){
    const c=layer.getContext('2d'),im=c.createImageData(192,192),px=new Uint32Array(im.data.buffer);paint(px,pen(px));c.putImageData(im,0,0);
  }
  function swingLayer(layer,item,t){
    const {fine,cells}=swingTrack();
    sheet(layer,(px,p)=>{
      if(item==='bolt')return lightning(p,fine,t);
      const color=item==='fire'?flame:tide;
      for(const [c,s,r,t0] of cells)if(t>=t0){const v=color(s,r,t-t0);if(v)px[c]=abgr(v);}
      spray(p,fine,t,item==='wave');
    });
  }
  /* 공을 잡은 글러브의 짧은 반응 — 꽃게: 집는 순간의 불꽃 · 파리지옥: 다무는 이빨과 잎 조각 · 포획기: 켜지는 고리 */
  function gripLayer(ctx){
    const {a,item,t,layer}=grab,age=performance.now()-t;
    if(age>=175||gameSkipped||inningSkip||!a.vis||actorIsRival(a,'fielder')){grab=null;return;}
    const fr=DOT9.frame(a._packFrame),at=fr&&DOT9.spot(fr,'glove');if(!at)return;
    const {x,y}=at,n=Math.hypot(x-fr.pivot[0],y-fr.pivot[1]+42)||1,vx=(x-fr.pivot[0])/n,vy=(y-fr.pivot[1]+42)/n,k=age<46?0:age<112?1:2;   // v = 몸에서 글러브 쪽
    sheet(layer,(px,p)=>{
      const ray=(ang,r0,r1,w,c)=>{const q=Math.atan2(vy,vx)+ang,u=Math.cos(q),v=Math.sin(q);p.line([x+u*r0,y+v*r0],[x+u*r1,y+v*r1],w,c);};
      if(item==='crab'){
        for(const g of k===1?[-1.7,-1,-.35,.35,1,1.7]:[-1.35,-.45,.45,1.35]){const r=[11,14,18][k];ray(g,r,r+[4,5,3][k],1.1,0xff7a08);ray(g,r,r+[4,4,2][k],.5,k<2?0xfff05a:0xffc21c);}
        const X=x+vx*8,Y=y+vy*8,m=[5,3,1][k];p.line([X-m,Y],[X+m,Y],.8,0xffb014);p.line([X,Y-m],[X,Y+m],.8,0xffb014);p.disc(X,Y,[2,1.4,.5][k],k<2?0xffffff:0xfff05a);
      }else if(item==='plant'){
        // 위아래 턱(둥근 잎)이 글러브를 물고, 안쪽으로 난 흰 이빨이 맞물린다
        const R=[13,9][k],at=(d,q,r)=>{const u=Math.cos(q)*d,v=Math.sin(q);return [x-vy*u*r+vx*v*(r+2),y+vx*u*r+vy*v*(r+2)];};
        if(k<2)for(const d of [-1,1]){
          for(const [r,w,c] of [[R+.6,1.7,0x24580a],[R+.6,.8,0x7cc81a],[R+1.4,.5,0xb6ee3c]])for(let q=-1.05;q<1;q+=.15)p.line(at(d,q,r),at(d,q+.15,r),w,c);
          for(const q of [-.9,-.45,0,.45,.9]){p.line(at(d,q,R-1.4),at(d,q,R-3.2),.8,0xffffff);p.line(at(d,q,R-3.2),at(d,q,R-4.6),.5,0xffffff);}
        }
        if(k)for(let j=0;j<7;j++){const g=(j-3)*.62,r=9+(age-46)*(.05+.05*rnd(j));ray(g,r,r+(k<2?1.5:.4),.8,j%2?0x6fbe16:0xc4f24a);}
      }else{
        if(k<2){const r=4+age*.085;for(let j=0;j<40;j++){const q=j*Math.PI/20;p.dot(x+Math.cos(q)*r,y+Math.sin(q)*r,k?0x0c94ea:0x7df3ff);}}
        for(let j=0;j<4;j++)ray(Math.PI/4+j*Math.PI/2,[3,9,13][k],[8,12,14][k],.6,k<2?0xf4ffff:0x22d8fc);
        if(k<2)p.disc(x,y,k?1.4:2.6,k?0x22d8fc:0xffffff);
      }
    });
    const g=vS*SPR_K*BG_SPR_K*clipBodyScale(a._packClip)*(fr.scale||1);
    drawEffect(ctx,layer,TX(a.x)-(fr.pivot[0]+clipRegX(a._packClip))*g,TY(a.y)-fr.pivot[1]*g-(a.z||0)*vS,g);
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
        window.GearIcon(im,id);   // v267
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


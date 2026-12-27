/* v255 [사용자 지시] 상점 인게임 의상(CALLUP9_SHOP_24 · 8구단 × 홈·원정·레트로 × 7종 = 168개).
   착용: 상의(반팔 유니폼 · 재킷) 하나를 장착하면 아군 선수 전원이 그 세트를 입는다. 모자 · 헬멧 · 배트 · 글러브 · 포수 장비는
   따로 장착한 부위만 그 상품으로 바뀌고, 나머지는 상의 세트의 기본 장비를 쓴다(shop02 ShopWear.select 규칙).
   그리기: 구워 둔 V8.5 아틀라스(src/06-character-pack.js, bake_v8_pack.py)와 **같은 칸 배치**로 착용본 아틀라스를 다시 만든다.
   셀 원본은 bake 와 같다 — 12구간 시트의 source_indices(전부 0~11) · 타자는 manifest rect · 야수는 finish-plan 을 굽는다.
   상대팀(빨강 판)은 건드리지 않는다. 동작 시간 · 피벗 · 배율 · 얼굴 합성(c9CardCell)은 그대로다. */
const WEAR_SLOTS=['top','cap','helmet','bat','glove','catcher'];
const WEAR_DIRS=['UP','UP-RIGHT','RIGHT','DOWN-RIGHT','DOWN','DOWN-LEFT','LEFT','UP-LEFT'];   // bake 의 행 순서
const WEAR_ALL12=[0,1,2,3,4,5,6,7,8,9,10,11];
// 텍스처 키 → 행마다 [ShopWear 동작 키, 방향, 원본 셀 번호들, finish 동작]
const WEAR_MAP=(()=>{
  const per=(key,fin,cells=WEAR_ALL12)=>WEAR_DIRS.map(d=>[key,d,cells,fin]);
  return {
    'atlases/pitcher_pitch.png':per('pitcher.pitch'),
    'anchors/01_pitcher_anchor_8way.png':per('pitcher.ready'),
    'atlases/runner_run.png':per('runner.run'),
    'atlases/runner_slide.png':per('runner.slide'),
    'anchors/05_runner_anchor_8way.png':per('runner.ready'),
    'anchors/02_batter_anchor_8way.png':per('runner.ready',null,[0]),
    'atlases/fielder_run.png':per('fielder.run','run'),
    'anchors/04_fielder_anchor_8way.png':per('fielder.focus','focus'),
    'atlases/fielder_throw.png':per('fielder.throw','throw'),
    'atlases/fielder_field.png':per('fielder.catch','catch'),
    'atlases/fielder_dive.png':per('fielder.dive'),
    'anchors/03_catcher_anchor_8way.png':WEAR_DIRS.map(d=>d==='UP'?['catcher.receive','UP',[0]]:['catcher.run',d,[0]]),
    'atlases/catcher_catch_back.png':[['catcher.receive','UP',WEAR_ALL12]],
    'atlases/catcher_throw_back.png':[['catcher.throw','UP',WEAR_ALL12]],
    'atlases/batter_swing_back.png':[['batter.swing','UP',WEAR_BATTER.swing.idx]],
    'atlases/batter_ready.png':[['batter.ready','UP',WEAR_BATTER.ready.idx]]
  };
})();
const WEAR_PRICE={top:3000,cap:1000,helmet:1500,bat:2000,glove:2000,catcher:2500};   // [추정] 경기 승리 250P 기준. 지표 확인 후 조정 대상.
const WEAR_SLOT_OF={classic:'top',jacket:'top',cap:'cap',helmet:'helmet',bat:'bat',glove:'glove',catcher:'catcher'};
function wearProduct(id){const r=WEAR_PRODUCTS.find(p=>p[0]===id);return r?{id:r[0],club:r[1],clubName:r[2],edition:r[3],set:r[4],setName:r[5],slot:r[6],kind:r[7],name:r[8],eq:WEAR_SLOT_OF[r[6]]}:null;}
function wearPrice(id){const p=wearProduct(id);return p?WEAR_PRICE[p.eq]:0;}
function wearOwned(id){return ((G.player&&G.player.wearOwned)||[]).includes(id);}
function wearEquipped(){const w=(G.player&&G.player.wear)||{},o={};for(const s of WEAR_SLOTS){if(w[s]&&wearOwned(w[s]))o[s]=w[s];}return o;}
function wearSignature(){const e=wearEquipped();return e.top?WEAR_SLOTS.map(s=>e[s]||'').join('|'):'';}

const C9Wear=(()=>{
  let sig='',ready=null,building=null,want='';
  const tick=()=>new Promise(r=>setTimeout(r,0));
  function finishKey(act,d,cut){const row=WEAR_FINISH_KEYS[d];return row&&row[act]&&row[act][cut];}
  function applyFinish(ctx,strip,act,d,cut){
    const plan=WEAR_FINISH[finishKey(act,d,cut)];if(!plan)return;
    const im=ctx.getImageData(0,0,strip.width,strip.height),a=im.data,w=strip.width;
    const [trim,ink]=plan;
    for(const p of trim){const y=(p>>7)&127,x=(p>>14)*128+(p&127),i=(y*w+x)*4;a[i+3]=0;}
    for(const p of ink){const y=(p>>7)&127,x=(p>>14)*128+(p&127),i=(y*w+x)*4;if(a[i+3]===255){a[i]=4;a[i+1]=5;a[i+2]=14;}}
    ctx.putImageData(im,0,0);
  }
  async function toImage(c){
    const blob=await new Promise(r=>c.toBlob(r,'image/png'));
    const im=new Image();im.src=URL.createObjectURL(blob);await im.decode();return im;
  }
  async function build(s){
    const e=wearEquipped(),top=wearProduct(e.top);if(!top)return null;
    const over={};for(const k of ['cap','helmet','bat','glove','catcher']){const p=wearProduct(e[k]);if(p)over[k]=p.id;}
    const cut=top.slot,item=ShopWear.select(WEAR_CATALOG,top.set,over);
    const wear=await ShopWear.create(item,cut,JSON.parse(JSON.stringify(WEAR_PANELS[top.set][cut])));
    const strips=new Map(),out={};
    async function strip(key,d){
      const k=key+'/'+d;
      if(!strips.has(k)){
        const dir=ShopKit.directions.indexOf(d);
        const c=await wear.render(key,dir,12);
        const [role,act]=key.split('.');
        if(role==='fielder'&&act!=='dive'){const fin=act==='catch'?'catch':act;applyFinish(c.getContext('2d',{willReadFrequently:true}),c,fin,d,cut);}
        strips.set(k,c);await tick();
      }
      return strips.get(k);
    }
    for(const [tex,rows] of Object.entries(WEAR_MAP)){
      const n=Math.max(...rows.map(r=>r[2].length));
      const c=document.createElement('canvas');c.width=n*128;c.height=rows.length*128;
      const g=c.getContext('2d');g.imageSmoothingEnabled=false;
      for(let r=0;r<rows.length;r++){
        const [key,d,cells]=rows[r],st=await strip(key,d),bat=key.startsWith('batter.')?WEAR_BATTER[key.split('.')[1]]:null;
        cells.forEach((src,i)=>{
          if(bat){const [x,y,w,h]=bat.rects[src];g.drawImage(st,x,y,w,h,i*128,r*128,128,128);}
          else g.drawImage(st,src*128,0,128,128,i*128,r*128,128,128);
        });
      }
      out[tex]=await toImage(c);
      if(want!==s)return null;   // 그 사이 장착이 또 바뀌었다 — 버린다
    }
    return out;
  }
  /* v267: 새 도트(DOT9)는 의상을 그리는 순간에 합친다 → 옛 아틀라스를 굽지 않고, 구워 둔 것은 놓는다.
     옛 그림으로 되돌리거나(DOT9.use(false)) 새 자료를 못 받으면 v266 처럼 굽는다. 어느 쪽으로 바뀌었는지는 1초마다 본다. */
  const dots=()=>typeof DOT9!=='undefined'&&DOT9.wanted&&DOT9.state!=='fail';
  let watch=0;
  function refresh(){
    if(!watch)watch=setInterval(()=>{if(dots()?ready:want!==wearSignature())refresh();},1000);
    if(dots()){
      want=sig='';if(ready)for(const im of Object.values(ready))URL.revokeObjectURL(im.src);ready=null;
      return;
    }
    want=wearSignature();
    if(want===sig||building)return;
    if(!want){sig='';if(ready)for(const im of Object.values(ready))URL.revokeObjectURL(im.src);ready=null;return;}
    const s=want;
    building=build(s).then(t=>{
      building=null;
      if(t&&want===s){const old=ready;ready=t;sig=s;if(old)for(const im of Object.values(old))URL.revokeObjectURL(im.src);if(typeof POS_SPRITE!=='undefined')POS_SPRITE._ready=false;}
      else if(t)for(const im of Object.values(t))URL.revokeObjectURL(im.src);
      if(want!==sig)refresh();
    }).catch(err=>{building=null;console.warn('CALLUP9 wear',err);sig=want;ready=null;});
  }
  // drawSprite 가 묻는다: 아군 선수의 이 텍스처를 착용본으로 바꿀까?
  function tex(key){if(dots())return null;if(want!==wearSignature())refresh();return sig&&sig===want&&ready?ready[key]||null:null;}
  return {refresh,tex,state:()=>({sig,want,building:!!building,ready:!!ready})};
})();
// 처음 켤 때 장착본을 미리 굽는다(로비 쉬는 틈) — 경기 시작 때 끊기지 않도록
(function(){const go=()=>{try{if(typeof G!=='undefined'&&G.player)C9Wear.refresh();}catch(e){}};if('requestIdleCallback' in window)requestIdleCallback(go,{timeout:4000});else setTimeout(go,2500);})();

/* v267 [사용자 지시] "도트 줄이기 전 버전에서 실제 게임에 적용 … 롤백 가능성 있음을 염두"
   사용자 원화(8방향)를 1도트 = 1px 로 옮긴 새 선수 그림(128×128 칸 · 21개 동작 · 8방향).
   그림을 통째로 들고 있지 않는다 — 몸 판(색 번호) · 머리 판(글자) · 색표를 따로 두고 그리는 순간에 합친다.
   그래서 같은 동작 자료로 선수 80명의 얼굴, 두 팀 색, 상점 의상 · 포지션 장비를 모두 그린다.
   자료: 05-v267a-dots-data.js(동작표 · 색표 · 파일 주소) + 자산 폴더 characters_v9(색 번호 판, zlib 묶음).
   되돌리기(코드를 고치지 않고): 주소 뒤 ?dots=old 또는 설정의 '선수 그림' → v266 팩(characters_v8)이 그대로 그려진다.
     자료를 못 받으면 저절로 v266 팩으로 그린다. 저장 형식은 바뀌지 않는다(이 기기의 표시 선택은 localStorage 'c9_dots').
   동작 길이 · 릴리스(582~616 ms) · 임팩트(620~654 ms)는 v266 타임라인과 같다 → 경기 진행 · 공 시각은 그대로다. */
const DOT9=(()=>{
  'use strict';
  const D=DOT9_DATA, W=128, HW=92, NONE=D.none, ROLE={pitcher:0,fielder:1,runner:2,batter:3,catcher:4};
  const DIRS=['UP','UP-RIGHT','RIGHT','DOWN-RIGHT','DOWN','DOWN-LEFT','LEFT','UP-LEFT'];
  const HEADGEAR={pitcher:'cap',fielder:'cap',runner:'helmet',batter:'helmet',catcher:'mask'};
  let state='idle', wanted=true, bootP=null;             // idle · loading · on · fail
  try{ const q=new URLSearchParams(location.search).get('dots'); wanted=q?q!=='old':localStorage.getItem('c9_dots')!=='old'; }catch(_){}

  // ── 풀기: 브라우저 내장(주 스레드 밖) → 없으면 아래 해독기
  const LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258], LX=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
  const DB=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577], DX=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
  const ORD=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
  function tree(len){
    let max=1; for(const l of len) if(l>max) max=l;
    const n=new Uint16Array(17), next=new Uint16Array(17), t=new Uint16Array(1<<max);
    for(const l of len) if(l) n[l]++;
    for(let i=1,c=0;i<=max;i++){ c=(c+n[i-1])<<1; next[i]=c; }
    for(let s=0;s<len.length;s++){
      const l=len[s]; if(!l) continue;
      let c=next[l]++, r=0; for(let i=0;i<l;i++){ r=(r<<1)|(c&1); c>>=1; }
      for(let i=r;i<t.length;i+=1<<l) t[i]=(s<<4)|l;
    }
    return {t,max};
  }
  let fixed=null;
  function inflate(src,size){
    const out=new Uint8Array(size); let p=2, o=0, hold=0, bits=0;
    const get=n=>{ while(bits<n){ hold|=src[p++]<<bits; bits+=8; } const v=hold&((1<<n)-1); hold>>>=n; bits-=n; return v; };
    const sym=h=>{ while(bits<h.max){ hold|=(p<src.length?src[p]:0)<<bits; p++; bits+=8; } const e=h.t[hold&((1<<h.max)-1)], l=e&15; hold>>>=l; bits-=l; return e>>4; };
    for(let last=0;!last;){
      last=get(1); const type=get(2);
      if(type===0){ p-=bits>>3; hold=0; bits=0; const n=src[p]|src[p+1]<<8; p+=4; out.set(src.subarray(p,p+n),o); p+=n; o+=n; continue; }
      let lit,dst;
      if(type===1){
        if(!fixed){ const l=new Uint8Array(288).fill(8); l.fill(9,144,256); l.fill(7,256,280); fixed=[tree(l),tree(new Uint8Array(30).fill(5))]; }
        [lit,dst]=fixed;
      }else{
        const hl=get(5)+257, hd=get(5)+1, hc=get(4)+4, cl=new Uint8Array(19), len=new Uint8Array(hl+hd);
        for(let i=0;i<hc;i++) cl[ORD[i]]=get(3);
        const ct=tree(cl);
        for(let i=0;i<hl+hd;){ const s=sym(ct); if(s<16) len[i++]=s; else { const v=s===16?len[i-1]:0; let n=s===16?3+get(2):s===17?3+get(3):11+get(7); while(n--) len[i++]=v; } }
        lit=tree(len.subarray(0,hl)); dst=tree(len.subarray(hl));
      }
      for(;;){
        const s=sym(lit);
        if(s<256){ out[o++]=s; continue; }
        if(s===256) break;
        const n=LB[s-257]+get(LX[s-257]), d=sym(dst); let f=o-(DB[d]+get(DX[d]));
        for(const e=o+n;o<e;) out[o++]=out[f++];
      }
    }
    return out;
  }
  async function unpack(u8,size){
    if(typeof DecompressionStream==='function'){
      try{ const r=new Uint8Array(await new Response(new Blob([u8]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer()); if(r.length===size) return r; }catch(_){}
    }
    return inflate(u8,size);
  }

  // ── 받기: 개발본 · 웹은 fetch, 합본(한 파일)은 data: 글자를 바로 푼다
  async function bytes(url){
    if(/^data:/i.test(url)){ const s=atob(url.slice(url.indexOf(',')+1)), u=new Uint8Array(s.length); for(let i=0;i<s.length;i++) u[i]=s.charCodeAt(i); return u; }
    const r=await fetch(url); if(!r.ok) throw new Error('dots '+r.status); return new Uint8Array(await r.arrayBuffer());
  }
  async function streams(url){
    let u; try{ u=await bytes(url); }catch(e){ await new Promise(r=>setTimeout(r,700)); u=await bytes(url); }   // 한 번 다시
    const v=new DataView(u.buffer,u.byteOffset,u.byteLength); if(v.getUint32(0,false)!==0x43394431) throw new Error('dots file');
    const n=v.getUint32(4,true), o=[]; let p=8+8*n;
    for(let i=0;i<n;i++){ const z=v.getUint32(8+8*i,true), r=v.getUint32(12+8*i,true); o.push([u.subarray(p,p+z),r]); p+=z; }
    return Promise.all(o.map(([z,r])=>unpack(z,r)));
  }
  /* 몸 판 한 묶음(역할 하나): 그림마다 칸 상자 · 머리 자리 · 머리 상태 + 색 번호(7비트) · 머리 앞 표시(1비트) */
  function bodyRole(u){
    const v=new DataView(u.buffer,u.byteOffset,u.byteLength), n=v.getUint16(0,true), off=new Uint32Array(n); let p=4+10*n;
    for(let i=0;i<n;i++){ off[i]=p; p+=u[4+10*i+2]*u[4+10*i+3]; }
    return {u,v,n,off};
  }
  function headKind(u){
    const v=new DataView(u.buffer,u.byteOffset,u.byteLength), n=v.getUint16(0,true), off=new Uint32Array(n), at=new Int16Array(D.states).fill(-1); let p=4+6*n;
    for(let i=0;i<n;i++){ off[i]=p; p+=u[4+6*i+2]*u[4+6*i+3]; at[v.getUint16(8+6*i,true)]=i; }
    return {u,off,at};
  }
  /* 모자 앞 표시 하나: [모자, 헬멧] 마다 머리 상태 → (칸 번호, 글자) 나열 */
  function markOf(u){
    let p=0; const w=()=>{ const v=u[p]|u[p+1]<<8; p+=2; return v; };
    return [0,1].map(()=>{ const o={}; for(let n=w();n--;){ const st=w(), a=[]; for(let k=u[p++];k--;){ const c=w(); a.push(c,u[p++]); } o[st]=a; } return o; });
  }
  /* 덧입히는 판(상점 의상 · 포지션 장비): 첫 묶음 = 색 번호표, 그다음 역할마다 그림별 칸 상자 + 판(0 = 기본 그림 그대로, 255 = 비움, 그 밖 = 표의 자리+1).
     깃발 1 = 뒤에 '머리 앞' 판이 하나 더 붙는다(글러브 · 방망이처럼 윤곽이 바뀌는 것) */
  function overlay(S){
    const t=S[0], tab=new Uint16Array(t.length/2+1); for(let i=0;i<t.length/2;i++) tab[i+1]=t[2*i]|t[2*i+1]<<8;
    return {tab,roles:S.slice(1).map(u=>{ const n=u[0]|u[1]<<8, two=u[2]&1, off=new Uint32Array(n); let p=4+4*n; for(let i=0;i<n;i++){ off[i]=p; p+=u[4+4*i+2]*u[4+4*i+3]*(two?2:1); } return {u,n,off,two}; })};
  }
  /* 등번호 자리: 그림마다 너비 · 열 · 행 · 높이 · 기운 정도 + 등에서 비어 있는 칸(13행 × 16열) */
  function numRole(u){ const v=new Int8Array(u.buffer,u.byteOffset,u.byteLength), n=u[0]|u[1]<<8, off=new Uint32Array(n); let p=4+5*n; for(let i=0;i<n;i++) if(v[4+5*i]){ off[i]=p; p+=26; } return {u,v,n,off}; }
  /* 모자 · 머리 장식: 머리 상태마다 칸 상자(76행 판) + 글자(0 = 그대로, 127 = 머리카락을 잘라 냄, 나머지 = 글자+1). 비트 7 = 아래에 머리가 있는 칸에만(머리색 글자는 머리카락 위에만) */
  function hatKind(u){ const n=u[0]|u[1]<<8, off=new Uint32Array(n), at=new Int16Array(D.states).fill(-1); let p=4+6*n; for(let i=0;i<n;i++){ const e=4+6*i; off[i]=p; p+=u[e+2]*u[e+3]; at[u[e+4]|u[e+5]<<8]=i; } return {u,off,at}; }
  const store=new Map();                                  // 이름 → {p: 약속, v: 푼 자료, bad}
  function load(name){
    let r=store.get(name); if(r&&!r.bad) return r.p;
    const url=D.files[name]; r={v:null,bad:false}; store.set(name,r);
    r.p=(url?streams(url):Promise.reject(new Error('dots: '+name))).then(S=>{
      if(name.startsWith('head/')){ const o={}; D.kinds[name[5]==='p'?'P':'B'].forEach((k,i)=>{ o[k]=headKind(S[i]); }); r.v=o; }
      else if(name.startsWith('bare/')) r.v={none:headKind(S[0])};
      else if(name.startsWith('wear/')||name.startsWith('gear/')) r.v=overlay(S);
      else if(name.startsWith('hat/')) r.v=S.map(hatKind);
      else if(name==='numbers') r.v=S.map(numRole);
      else if(name.startsWith('body/')) r.v=S.map(bodyRole);
      else if(name==='marks') r.v=Object.fromEntries(S.map((u,i)=>[D.markNames[i],markOf(u)]));
      else r.v=S;
      return r.v;
    }).catch(e=>{ r.bad=true; r.t=performance.now(); throw e; });
    return r.p;
  }
  const have=name=>{ const r=store.get(name); if(!r||(r.bad&&performance.now()-r.t>8000)){ load(name).catch(()=>{}); return null; } return r.v; };

  // ── 색표
  const hex=s=>{ const n=parseInt(s,16); return (255<<24|(n&255)<<16|(n>>8&255)<<8|n>>16)>>>0; };   // ImageData 의 32비트 순서(ABGR)
  const INK=hex(D.ink), SN=D.slots.length, NECK=new Uint8Array(SN), SLOT=new Map(), MAT=D.slots.map(s=>s?s[0]:''), FRONT=32768, ID=4095;
  D.slots.forEach((s,i)=>{ if(s){ SLOT.set(s.join('/'),i); if(s[2]) NECK[i]=1; } });
  function bodyLut(pal){ const o=new Uint32Array(SN); o[1]=INK; D.slots.forEach((s,i)=>{ if(!s) return; const r=(pal[s[0]]||'').split(' '); if(r[0]) o[i]=hex(r[Math.min(s[1],r.length-1)]); }); return o; }
  function headLut(...cols){ const o=new Uint32Array(128), m=Object.assign({},D.letters,...cols); D.names.forEach((n,i)=>{ if(m[n]) o[i]=hex(m[n]); }); return o; }

  /* 차림(look) — 한 선수의 한 역할이 입는 것: 몸 판, 덧판, 색표, 머리 판, 모자 표시, 등번호. 서명이 같으면 다시 만들지 않는다.
     fit = 상점 의상(상의 세트 + 따로 고른 부위) · items = 포지션 장비(전신 · 머리 · 안경 · 배트 · 글러브 · 포수) */
  const looks=new Map(); let lookN=0;
  function look(o){
    const f=o.fit, sig=o.role+'|'+o.id+'|'+o.kit+'|'+(f?f.key:'')+'|'+o.items.join('.'); let L=looks.get(sig); if(L) return L;
    const who=D.people[o.id]||{}, bat=o.role==='batter', gear=o.items.map(i=>D.gear&&D.gear[i]).filter(Boolean).sort((a,b)=>(b.suit||0)-(a.suit||0)), suit=gear.find(g=>g.suit), hat=suit||gear.find(g=>g.hat), kit=D.kits[o.kit]||D.kits.blue;
    let kind=HEADGEAR[o.role], pal, cols, mark, layers=[], ring=0;
    if(f){
      const w=D.wear, t=w[f.set].top[f.kind];
      pal=Object.assign({},D.base,t.body,w[f.glove].glove,w[f.bat].bat,w[f.catcher].catcher); if(bat) Object.assign(pal,t.bat);
      const own={cap:f.cap,helmet:f.helmet,mask:f.catcher}[kind]; cols=w[own][kind]; mark=kind==='mask'?null:w[own].mark; ring=w[f.set].ring[f.kind]; if(!suit) layers.push('wear/'+f.set+'_'+f.kind);
    }else{ pal=Object.assign({},D.base,kit.body); if(bat) Object.assign(pal,kit.bat); cols=kit[kind]; mark=kit.mark; }
    const skin=who.skin; if(skin){ pal.skin=skin; if(!bat) pal.hand=pal.wrist=skin; pal.hand2=who.skin2||pal.hand2; }
    let file='head/'+o.id; const hats=[]; let letters={};
    for(const g of gear){ if(g.pal) Object.assign(pal,g.pal); if(g.body) layers.push('gear/'+g.id); if(g.let) letters=Object.assign(letters,g.let); }
    if(suit&&suit.pal){ const s=skin||D.base.skin; pal.skin=s; if(!bat) pal.hand=pal.wrist=s; }        // 타자는 의상 위에도 흰 타격 장갑
    for(const g of gear) if(g.face&&g.over) hats.push(g); if(hat&&hat.over) hats.push(hat);                         // 안경 먼저, 모자는 그 위에
    if(hat&&hat.base==='none'){ kind='none'; file='bare/'+o.id; } if(hat&&hat.base) mark=null;
    L={n:++lookN,role:ROLE[o.role],id:o.id,kind,file,spare:kind==='none'?'bare/user':'head/user',body:'body/stock',layers,lut:bodyLut(pal),hlut:headLut(cols||{},who.col||{},letters),mark,ring,hats:hats.map(g=>g.id),no:suit?null:(D.numbers[o.id]!=null?D.numbers[o.id]:9)};
    if(looks.size>160) looks.clear(); looks.set(sig,L); return L;
  }

  // ── 합치기
  const S=new Uint16Array(W*W), ON=new Uint8Array(W*W), HR=62, UP=14; let img=null, pix=null, part=false;
  /* 등번호: 선수마다 다른 번호를 등에 찍는다. 몸이 기울면 행 묶음이 한 칸씩 옮겨 가고, 팔에 가린 칸은 비운다(그림 도구 fx_text · digits 와 같은 규칙) */
  const glyphs=new Map();
  function glyph(no,w){
    const k=no+'/'+w; let g=glyphs.get(k); if(g) return g; const q=D.digits;
    if(no==='user') g=q.nine[w]; else if(no<10) g=q.one[w][no];
    else{ const big=Math.abs(w)===8, f=big?q.f5:q.f4, n=big?5:4, a=f[no/10|0], b=f[no%10]; g=[2*n+1,a.map((v,i)=>v<<(n+1)|b[i])]; }
    glyphs.set(k,g); return g;
  }
  const tone=(s,m,t)=>{ const q=D.slots[s]; return SLOT.get((m||q[0])+'/'+(t==null?q[1]:t)+'/'+q[2])||s; };
  const NB=[-1,1,-W,W,-W-1,-W+1,W-1,W+1], numOn=new Uint8Array(W*W), numBox=new Uint8Array(W*W);
  function stamp(L,pic){
    const N=have('numbers'); if(!N){ part=true; return; } const q=N[L.role], v=q.v, e=4+5*pic; let w=v[e]; if(!w) return;
    const id=L.id==='user', one=id||L.no<10, c=v[e+1], r=v[e+2], h=v[e+3], lim=one?3:1, st=Math.max(-lim,Math.min(lim,v[e+4])), aw=Math.abs(w), [gw,rows]=glyph(id?'user':L.no,w), pick=D.digits.rows[h], a=Math.abs(st), sg=Math.sign(st);
    const x0=c+(id?0:Math.floor((aw-gw)/2+.5)), free=(y,x)=>{ const i=y-(r-1), j=x-(c-4); return i>=0&&i<13&&j>=0&&j<16&&(q.u[q.off[pic]+(i*16+j>>3)]>>(7-(i*16+j&7))&1); };
    const cellsOn=[], box=[]; let j=0; numOn.fill(0); numBox.fill(0);
    (D.digits.steps[h][a]||[h]).forEach((n,g)=>{
      const x=x0+Math.floor((a/2-g)*sg+.5);
      for(let y=0;y<n;y++) for(let k=0;k<gw;k++) if(rows[pick[j+y]]>>(gw-1-k)&1){ const Y=r+j+y, X=x+k; if(Y>=0&&Y<W&&X>=0&&X<W){ cellsOn.push(Y*W+X); numOn[Y*W+X]=1; } }
      for(let y=-1;y<n+1;y++) for(let k=-1;k<gw+1;k++){ const Y=r+j+y, X=x+k; if(Y>=0&&Y<W&&X>=0&&X<W&&!numBox[Y*W+X]){ numBox[Y*W+X]=1; box.push(Y*W+X); } }
      j+=n;
    });
    const ok=p=>free(p/W|0,p%W)&&CLOTH.has(MAT[S[p]&ID]); let seen=0; for(const p of cellsOn) if(ok(p)) seen++; if(seen<.42*cellsOn.length) return;
    // 소매의 색과 번호가 맞붙지 않게: 가려진 칸이 셋 이하면 소매가 한 칸 물러나고, 더 가려지면 번호가 한 칸 앞에서 끝난다
    const blue=p=>{ const m=MAT[S[p]&ID]; return (m==='trim'||m==='cuff'&&L.layers.length)&&!ok(p)&&D.slots[S[p]&ID][1]>0; }, touch=[]; for(const p of cellsOn) if(ok(p)) for(const d of NB) if(blue(p+d)) touch.push(p+d);
    if(touch.length){
      const over=cellsOn.filter(p=>!ok(p));
      if(over.length>3||over.some(p=>!blue(p))){ const gone=[]; for(const p of cellsOn) if(NB.slice(0,NEAR).some(d=>blue(p+d))) gone.push(p); for(const p of gone) numOn[p]=0; }
      else{ const back=new Set(over); for(const p of cellsOn) for(const d of NB) if(blue(p+d)) back.add(p+d); for(const p of back){ const s=S[p]; S[p]=tone(s&ID,'shirt',2)|(s&FRONT); } }
    }
    for(const p of box) if(ok(p)){ const s=S[p]&ID; S[p]=tone(s,L.layers.length?null:'shirt',3)|(S[p]&FRONT); }
    for(const p of cellsOn) if(numOn[p]&&ok(p)) S[p]=tone(S[p]&ID,'number',3)|(S[p]&FRONT);
    if(L.layers.length) for(const p of box) if(!numOn[p]&&ok(p)){ const m=MAT[S[p]&ID]; if(m==='seam'||m==='cuff'&&L.ring) S[p]=tone(S[p]&ID,'shirt',null)|(S[p]&FRONT); }
  }
  const CLOTH=new Set(['shirt','piping','under','collar','line','seam','sleeve','cuff','number','mark']), NEAR=4;                                           // 이웃 네 칸
  /* 머리 한 장: 모자류가 없으면 파일의 판 그대로, 있으면 76행 판에 덧그려 테두리를 다시 두른다 */
  const heads=new Map();
  function headOf(L,k,st){
    const i=k.at[st]; if(i<0) return null; const g=k.u, e=4+6*i;
    if(!L.hats.length) return {g,p:k.off[i],x:g[e],y:g[e+1],w:g[e+2],h:g[e+3]};
    const key=L.file+'/'+L.kind+'/'+st+'/'+L.hats.join('.'), old=heads.get(key); if(old) return old;
    const H=HR+UP, n=H*HW, q=new Uint8Array(n).fill(NONE), nk=new Uint8Array(n);
    for(let y=0,p=k.off[i];y<g[e+3];y++) for(let x=0;x<g[e+2];x++,p++){ const c=(g[e+1]+y+UP)*HW+g[e]+x; q[c]=g[p]&127; nk[c]=g[p]>>7&(q[c]!==NONE?1:0); }
    for(const id of L.hats){
      const F=have('hat/'+id); if(!F){ part=true; continue; } const o=F[0], j=o.at[st]; if(j<0) continue; const u=o.u, f=4+6*j;
      for(let y=0,p=o.off[j];y<u[f+3];y++) for(let x=0;x<u[f+2];x++,p++){
        const v=u[p]&127; if(!v) continue; const c=(u[f+1]+y)*HW+u[f]+x; if(u[p]>127&&(q[c]===NONE||HAIR.includes(v-1)&&!HAIR.includes(q[c]))) continue;
        if(v===127){ if(!nk[c]) q[c]=NONE; } else { q[c]=v-1; nk[c]=0; }
      }
    }
    // 바깥 테두리(목 둘레 제외) → 색에 닿지 않는 검은 칸 · 떨어진 부스러기 지우기
    const K=INKL, src=q.slice(), at=(a,y,x)=>y<0||x<0||y>=H||x>=HW?NONE:a[y*HW+x];
    for(let y=0;y<H-1;y++) for(let x=0;x<HW;x++){ const c=y*HW+x; if(src[c]!==NONE&&!nk[c]&&(at(src,y-1,x)===NONE||at(src,y+1,x)===NONE||at(src,y,x-1)===NONE||at(src,y,x+1)===NONE)) q[c]=K; }
    const col=q.slice(); for(let y=0;y<H;y++) for(let x=0;x<HW;x++){ const c=y*HW+x; if(q[c]!==K) continue; let t=false; for(let a=-1;a<2&&!t;a++) for(let b=-1;b<2;b++){ const v=at(col,y+a,x+b); if(v!==NONE&&v!==K){ t=true; break; } } if(!t) q[c]=NONE; }
    let best=-1, row=0; for(let y=0;y<H;y++){ let m=0; for(let x=0;x<HW;x++) if(q[y*HW+x]!==NONE) m++; if(m>best){ best=m; row=y; } }
    const got=new Uint8Array(n), todo=[]; for(let x=0;x<HW;x++) if(q[row*HW+x]!==NONE){ got[row*HW+x]=1; todo.push(row*HW+x); }
    while(todo.length){ const c=todo.pop(), y=c/HW|0, x=c%HW; for(let a=-1;a<2;a++) for(let b=-1;b<2;b++){ const Y=y+a, X=x+b; if(Y<0||X<0||Y>=H||X>=HW) continue; const d=Y*HW+X; if(!got[d]&&q[d]!==NONE){ got[d]=1; todo.push(d); } } }
    const out=new Uint8Array(n); for(let c=0;c<n;c++) out[c]=q[c]===NONE||!got[c]?NONE:q[c]|(nk[c]?128:0);
    const rec={g:out,p:0,x:0,y:-UP,w:HW,h:H}; if(!part){ if(heads.size>240) heads.delete(heads.keys().next().value); heads.set(key,rec); } return rec;
  }
  const INKL=D.names.indexOf('K'), HAIR=['d','h','H','j'].map(n=>D.names.indexOf(n));
  /* 한 장 그리기. 돌려주는 값: 0 = 자료가 없어 못 그림 · 1 = 아직 덜 받은 층이 있음 · 2 = 다 그림 */
  function paint(cv,L,pic){
    const B=have(L.body), H=have(L.file)||have(L.spare)||have('head/user'); if(!B||!H) return 0;
    part=!have(L.file);
    const cx=cv.getContext('2d'); if(!img){ img=cx.createImageData(W,W); pix=new Uint32Array(img.data.buffer); }
    const b=B[L.role], u=b.u, q=4+10*pic, x0=u[q], y0=u[q+1], w=u[q+2], h=u[q+3], kx=b.v.getInt8(q+4), st=b.v.getUint16(q+8,true), lut0=L.lut;
    S.fill(0); ON.fill(0); pix.fill(0);
    for(let y=0,p=b.off[pic];y<h;y++){ const r=(y0+y)*W+x0; for(let x=0;x<w;x++,p++){ const s=u[p]; if(s) S[r+x]=s&127|(s&128)<<8; } }
    for(const name of L.layers){
      const o=have(name); if(!o){ part=true; continue; } const R=o.roles[L.role]; if(!R||pic>=R.n) continue;
      const a=R.u, e=4+4*pic, X0=a[e], Y0=a[e+1], w1=a[e+2], h1=a[e+3], n=w1*h1; let p=R.off[pic];
      for(let y=0;y<h1;y++) for(let x=0,c=(Y0+y)*W+X0;x<w1;x++,p++,c++){ const v=a[p]; if(v) S[c]=v===255?0:o.tab[v]|(R.two?a[p+n]<<15:S[c]&FRONT); }
    }
    if(L.no!=null) stamp(L,pic);
    for(let c=0;c<S.length;c++){ const s=S[c]&ID; if(s) pix[c]=lut0[s]; }
    const k=H[L.kind]||H.cap||H.none; let hd=k?headOf(L,k,st):null;
    if(!hd){ const q=have(L.spare)||have('head/user'), z=q&&(q[L.kind]||q.cap||q.none); if(z) hd=headOf(Object.assign({},L,{file:L.spare}),z,st); }   // 이 선수에게 없는 고개 자세는 기본 머리 모양에 선수의 색
    if(hd){
      const ky=b.v.getInt8(q+(L.hats.length?6:5)), g=hd.g, hx=hd.x+kx, hy=hd.y+ky, hw=hd.w, hh=hd.h, lut=L.hlut;
      for(let y=0,p=hd.p;y<hh;y++){
        const Y=hy+y; if(Y<0||Y>=W){ p+=hw; continue; }
        for(let x=0;x<hw;x++,p++){
          const v=g[p], l=v&127, X=hx+x; if(l===NONE||X<0||X>=W) continue;
          const c=Y*W+X, s=S[c]&ID; if(v>127&&s&&!NECK[s]) continue;
          ON[c]=1; if(!(S[c]&FRONT)) pix[c]=lut[l];
        }
      }
      const M=L.mark&&have('marks'), m=M&&M[L.mark], a=m&&m[L.kind==='helmet'?1:0][st];                         // 모자 앞 표시(칸 번호 · 글자)
      if(a) for(let j=0;j<a.length;j+=2){ const X=a[j]%HW+kx, Y=(a[j]/HW|0)+ky, c=Y*W+X; if(Y>=0&&X>=0&&X<W&&ON[c]&&!(S[c]&FRONT)) pix[c]=lut[a[j+1]]; }
      for(let y=1,c=W+1;y<W-1;y++,c+=2) for(let x=1;x<W-1;x++,c++) if(ON[c]&&!(S[c]&FRONT)&&(S[c-1]&FRONT||S[c+1]&FRONT||S[c-W]&FRONT||S[c+W]&FRONT)) pix[c]=INK;   // 얼굴 앞을 지나는 팔 · 글러브 · 방망이의 테두리
    }
    if(LINE>1) rim();
    cx.putImageData(img,0,0); return part?1:2;
  }
  /* 바깥선 한 칸 더: 원화처럼 바깥선(2칸)이 안쪽 선(1칸)보다 굵다. 팔과 몸 사이처럼 좁은 틈은 막지 않는다 */
  let LINE=2; const edge=new Int32Array(W*W);
  function rim(){
    let n=0;
    for(let y=2,c=2*W+2;y<W-2;y++,c+=4) for(let x=2;x<W-2;x++,c++){
      if(pix[c]) continue;
      if(pix[c-1]&&!pix[c+1]&&!pix[c+2]||pix[c+1]&&!pix[c-1]&&!pix[c-2]||pix[c-W]&&!pix[c+W]&&!pix[c+2*W]||pix[c+W]&&!pix[c-W]&&!pix[c-2*W]) edge[n++]=c;
    }
    while(n) pix[edge[--n]]=INK;
  }
  const cells=new Map(), CAP=(()=>{ try{ return matchMedia('(pointer:coarse)').matches?320:560; }catch(_){ return 420; } })();
  function draw(L,pic){
    const key=L.n+'/'+pic; let r=cells.get(key), now=0;
    if(r){ cells.delete(key); cells.set(key,r); if(r.full||(now=performance.now())-r.t<120) return r.cv; }                  // 덜 그린 칸은 0.12초마다 다시 본다
    let cv=r&&r.cv;
    if(!cv){ if(cells.size>=CAP){ const old=cells.keys().next().value; cv=cells.get(old).cv; cells.delete(old); } else { cv=document.createElement('canvas'); cv.width=cv.height=W; cv.complete=true; cv.naturalWidth=W; } }
    cv.__c9tid=0; cv.__v9=(cv.__v9||0)+1;                                                                              // 표본 칸(c9DrawPlayerCell)이 옛 그림을 쓰지 않게
    const k=paint(cv,L,pic); if(!k) return null;
    cells.set(key,{cv,full:k===2,t:now||performance.now()}); return cv;
  }

  // ── 동작표: 옛 클립 이름 그대로 + 새 이름(뜬공 포구 · 포수 달리기 · 블로킹 …)
  const T={}, F={}, OLD={};
  function frameOf(role,pic,pv,ink){ return {x:0,y:0,w:W,h:W,texture:'dots:'+role+'/'+pic,pivot:pv,ink,scale:D.scale,dot:[role,pic]}; }
  for(const [name,c] of Object.entries(D.clips)){
    const role=name.split('.')[0];
    for(const [dir,[list,tail]] of Object.entries(c.d)){
      const pv=D.pivots[c.n+'.'+dir]||[64,112], suffix=role==='batter'&&name!=='batter.anchor'?'BODY_RIGHT_HEAD_UP':name.endsWith('_back')&&dir==='UP'?'BACK':dir, key=name+'.'+suffix;
      const mk=(pics,t)=>pics.map((p,i)=>{ const id='dots.'+name+'.'+suffix+'.'+p; if(!F[id]) F[id]=frameOf(role,p,pv,D.ink4[role][p]); const a=t[i], z=t[i+1]; return {frame:id,phase:c.ph&&a>=c.ph[1]&&a<c.ph[2]?c.ph[0]:c.ph&&a>=c.ph[2]?'followthrough':'set',start:a,dur:z-a}; });
      T[key]={keys:mk(list,c.t),duration:c.ms,cels:Math.min(12,list.length),floor:Math.min(12,list.length)*48,source:c.ms,dots:true,tail:tail.length?{keys:mk(tail,c.T),duration:c.T[c.T.length-1]}:null};
    }
  }
  T['batter.ready.BODY_RIGHT_HEAD_UP']=T['batter.idle.BODY_RIGHT_HEAD_UP'];
  const on=()=>wanted&&state==='on';
  const pick=(tl,t)=>tl.keys.find(k=>t<k.start+k.dur)||tl.keys[tl.keys.length-1];
  function clipFrame(key,elapsed,loop){
    const tl=T[key]; if(!tl) return null;
    const k=pick(tl,loop?Math.max(0,elapsed)%tl.duration:Math.min(tl.duration-.001,Math.max(0,elapsed)));
    return {frame:F[k.frame],id:k.frame,clip:key,phase:k.phase};
  }
  /* 동작이 끝난 뒤 제자리로 돌아오는 나머지 그림(가만히 서 있을 때만) */
  function tail(key,t){ const q=on()&&T[key]&&T[key].tail; if(!q||t<0||t>=q.duration) return null; const k=pick(q,t); return {frame:F[k.frame],id:k.frame,clip:key,phase:'followthrough'}; }
  /* 옛 프레임 이름(<시트>.<방향>.<번호>)을 쓰는 곳(미니게임 · 카드 · 상점 미리보기) → 같은 순간의 새 그림 */
  const SHEET={pitcher_pitch:'pitcher.pitch',pitcher_anchor:'pitcher.stand',runner_run:'runner.run',runner_slide:'runner.slide',runner_anchor:'runner.anchor',batter_anchor:'batter.anchor',fielder_run:'fielder.run',
    fielder_anchor:'fielder.anchor',fielder_throw:'fielder.throw',fielder_field:'fielder.field',fielder_dive:'fielder.sliding_catch',fielder_sliding_catch:'fielder.sliding_catch',catcher_anchor:'catcher.stand',catcher_catch_back:'catcher.catch_back',
    catcher_throw_back:'catcher.throw_back',batter_swing_back:'batter.swing_back',batter_ready:'batter.idle'};
  function alias(id){
    if(id in OLD) return OLD[id];
    const m=/^(\w+)\.([A-Z_-]+)\.(\d+)$/.exec(id); let r=null;
    if(m&&SHEET[m[1]]){
      const name=m[1]==='catcher_anchor'&&m[2]==='UP'?'catcher.anchor':SHEET[m[1]], tl=T[name+'.'+m[2]]||T[name+'.UP'], n=+m[3];
      if(tl){ const c=D.clips[name], step=c.old||12, k=c.loop?tl.keys[Math.floor(n*tl.keys.length/step)%tl.keys.length]:pick(tl,(c.at&&c.at[n]!=null?c.at[n]:(n+.5)*tl.duration/step)); r=F[k.frame]; }
    }
    return OLD[id]=r;
  }

  // ── 경기에서 부르는 곳
  const kitOf=rival=>rival?'red':'blue';
  /* 지금 장착한 상점 의상(아군 전체). 상의 하나를 입으면 그 세트, 따로 고른 부위만 그 상품(v255 규칙) */
  let fitNow=null, fitAt=-1e9;
  function fit(){
    const t=performance.now(); if(t-fitAt<250) return fitNow; fitAt=t;
    try{ const e=wearEquipped(), top=e.top&&wearProduct(e.top); if(!top||!D.wear||!D.wear[top.set]) return fitNow=null;
      const of=k=>{ const p=e[k]&&wearProduct(e[k]); return p&&D.wear[p.set]?p.set:top.set; }, f={set:top.set,kind:top.slot==='jacket'?'jacket':'classic',cap:of('cap'),helmet:of('helmet'),bat:of('bat'),glove:of('glove'),catcher:of('catcher')};
      f.key=[f.set,f.kind,f.cap,f.helmet,f.bat,f.glove,f.catcher].join(','); return fitNow=f; }catch(_){ return fitNow=null; }
  }
  const NOTHING=[];
  function itemsOf(a,role,name){ try{ const pos=typeof Try6!=='undefined'&&Try6.position(a,role); return pos?GearUI.items(pos,name):NOTHING; }catch(_){ return NOTHING; } }
  function lookFor(a,role,name,rival){
    const id=(typeof c9RosterId==='function'&&c9RosterId(a,role))||'user';
    return look({role:name,id:D.people[id]?id:'user',kit:kitOf(rival),fit:rival?null:fit(),items:rival?NOTHING:itemsOf(a,role,name)});
  }
  function cell(a,role,pose){ const f=pose.frame; if(!f||!f.dot) return null; return draw(lookFor(a,role,f.dot[0],actorIsRival(a,role)),f.dot[1]); }
  /* 경기 밖(미니게임 · 카드 · 상점 미리보기): 프레임 + 팀 색 + 선수 + 의상 + 장비를 직접 준다 */
  function plain(fr,rival,id,o){ return fr&&fr.dot?draw(look({role:fr.dot[0],id:id&&D.people[id]?id:'user',kit:kitOf(rival),fit:o&&o.fit||null,items:o&&o.items||NOTHING}),fr.dot[1]):null; }

  /* 그림 안의 자리(128 칸 좌표) — 'bat' = 방망이 끝(x,y)과 손잡이(gx,gy) · 'glove' = 글러브 가운데 · 'ball' = 손에 든 공. 연출을 맞추는 데 쓴다 */
  const spots=new Map();
  function spot(fr,what){
    if(!fr||!fr.dot) return null; const [role,pic]=fr.dot, key=role+pic+what; if(spots.has(key)) return spots.get(key);
    const B=have('body/stock'); if(!B) return null; const b=B[ROLE[role]], u=b.u, q=4+10*pic, x0=u[q], y0=u[q+1], w=u[q+2], h=u[q+3], P=[], G=[]; let p=b.off[pic];
    for(let y=0;y<h;y++) for(let x=0;x<w;x++,p++){ const m=MAT[u[p]&127]; if(m===what||what==='glove'&&m==='logo') P.push([x0+x,y0+y]); else if(what==='bat'&&m==='grip') G.push([x0+x,y0+y]); }
    const mean=a=>[a.reduce((s,v)=>s+v[0],0)/a.length,a.reduce((s,v)=>s+v[1],0)/a.length]; let o=null;
    if(P.length){ const c=mean(P); o={x:c[0],y:c[1],n:P.length}; if(what==='bat'){ const g=G.length?mean(G):c; let m=-1; for(const v of P){ const d=(v[0]-g[0])**2+(v[1]-g[1])**2; if(d>m){ m=d; o.x=v[0]; o.y=v[1]; } } o.gx=g[0]; o.gy=g[1]; } }
    spots.set(key,o); return o;
  }

  // ── 자세 고르기: 새 그림에만 있는 동작은 여기서 정한다(없으면 null → v266 규칙 그대로)
  const metres=(x,y,q)=>Math.hypot((x-q.x)/FIELD_UX,(y-q.y)/FIELD_UY);
  function action(k,kind,dir){
    if(k.catcher){
      if(kind==='block') return 'catcher.block.UP';
      if(kind==='throw'||kind==='relay') return 'catcher.throw_back.'+(dir==='UP'?'BACK':dir);
      return null;
    }
    // 뜬공 · 송구처럼 떠 있는 공은 서서 받고, 땅으로 오는 공은 몸을 낮춰 받는다
    if(k.fielder&&(kind==='catch'||kind==='field'||kind==='charge')){ const b=SC.ball; return (kind!=='charge'&&b&&b.vis&&(b.z||0)>AIR_Z?'fielder.catch.':'fielder.field.')+dir; }
    return null;
  }
  const AIR_Z=9;
  /* 서 있는 자세. 선수마다 숨쉬기 박자가 어긋나게 한다. 포수는 제자리에서 앉고, 자리를 비우면 선다. 베이스를 벗어난 주자는 리드 자세 */
  function stance(a,key,dir,now){
    const s=String(a._slot||a._id||a.id||''); let h=7; for(let i=0;i<s.length;i++) h=(h*31+s.charCodeAt(i))%9973;
    const who=key.split('.')[0]; let k=key;
    if(who==='catcher'){ const q=FHOME.catcher; if(dir!=='UP'||(q&&metres(a.x,a.y,q)>1.6)) k='catcher.stand.'+dir; }
    else if(who==='runner'&&SC.runners.includes(a)&&typeof BASEPT!=='undefined'){ let m=9; for(const b of [BASEPT[1],BASEPT[2],BASEPT[3],BASEPT.home]) if(b) m=Math.min(m,metres(a.x,a.y,b)); if(m>1.7) k='runner.lead.'+dir; }
    return {key:T[k]?k:key,t:now+h*446%9973};                 // 이름이 비슷한 선수끼리도 박자가 겹치지 않게 넓게 흩는다
  }
  /* 타석: 옛 타자 그림이 서던 점(boxXY)에서 새 그림의 기준점까지(칸 수 × 화면 배율) · 방망이에 공이 닿는 높이 */
  const BOX=[18,14];
  const box=k=>({x:-BOX[0]*D.scale*k,y:-BOX[1]*D.scale*k});
  /* 연출이 맞는 순간 타자를 바로 뛰게 해도 방망이가 어깨 뒤로 넘어갈 때까지(FOLLOW ms)는 스윙 그림을 잇는다. 그동안 움직이는 거리는 반 걸음이 안 된다 */
  const SWING='batter.swing_back.BODY_RIGHT_HEAD_UP', FOLLOW=830;
  function follow(a,now){
    const c=a.act; if(c&&c.key===SWING) a._sw9=c;
    const s=a._sw9; if(!s) return null; const t=(now-s.t0)/s.dur*T[SWING].duration;
    if(t>=FOLLOW){ if(c!==s) a._sw9=null; return null; }
    return c===s&&!a._moving&&!a.run?null:clipFrame(SWING,t,false);
  }
  /* 투구가 잇달아 시작되면 앞 투구에서 돌아오는 그림이 덜 끝나 있다 — 남은 그림을 STEP ms 안에 넘겨 세트 자세로 잇는다(투구 시각은 그대로) */
  const STEP=150;
  function settle(a,now){
    const c=a.act; if(!c||!c.key||!c.key.startsWith('pitcher.pitch.')) return null;
    const q=a._dotTail, tl=T[c.key]&&T[c.key].tail, v=Math.max(1,gameSpeed); if(q&&q.key.startsWith('pitcher.pitch.')) c._from9=(c.t0-q.t0)*v;
    const p=c._from9, e=Math.max(0,(now-c.t0)*v); if(p==null||!tl||p<0||p>=tl.duration||e>=STEP) return null;
    return tail(c.key,Math.min(tl.duration-.01,p+(tl.duration-p)*e/STEP));
  }
  const meet=k=>{ const q=T['batter.swing_back.BODY_RIGHT_HEAD_UP'].keys.find(v=>v.phase==='contact'), f=F[q.frame], s=spot(f,'bat'); return boxXY().y-(f.pivot[1]-(s?(s.y+s.gy)/2:80))*D.scale*k; };
  const stride=catcher=>catcher?3.4:5.0;                    // 달리기 한 바퀴(두 걸음)에 나아가는 거리(m)

  // ── 준비: 로비에 들어온 뒤 몸 판과 기본 머리, 대전 준비 화면에서 나올 선수들의 머리까지
  function boot(){
    if(bootP&&state!=='fail') return bootP;
    if(!wanted) return Promise.resolve(false);
    state='loading';
    return bootP=Promise.all([load('body/stock'),load('head/user'),load('marks'),load('numbers')]).then(()=>{ state='on'; if(typeof POS_SPRITE!=='undefined') POS_SPRITE._ready=false; return true; },e=>{ state='fail'; console.warn('[선수 그림] 새 도트 자료를 받지 못해 v266 그림을 씁니다',e); return false; });
  }
  function cast(){                                         // 이번 경기에 나올 카드 번호
    const s=new Set(), add=d=>{ if(!d) return; for(const c of [d.pitcher,...(d.batters||[]),...(d.bullpen||[])]){ const id=typeof c==='string'?c:c&&c.id; if(id&&D.people[id]) s.add(id); } };
    try{ add(getActiveDeck()); }catch(_){} try{ const b=G.battle||{}, r=b.result||{}; [b.playerDeck,b.enemyDeck,b.aiDeck,b.oppDeck,r.deck1,r.deck2].forEach(add); }catch(_){}
    return s;
  }
  function dress(){                                        // 아군이 지금 입은 것 · 든 것의 자료
    const L=new Set(); fitAt=-1e9; const f=fit(); if(f) L.add('wear/'+f.set+'_'+f.kind);
    try{ for(const pos of GearUI.positions) for(const i of GearUI.items(pos)){ const g=D.gear&&D.gear[i]; if(!g) continue; if(g.body) L.add('gear/'+i); if(g.over) L.add('hat/'+i); if(g.base==='none') for(const id of cast()) L.add('bare/'+id), L.add('bare/user'); } }catch(_){}
    return [...L];
  }
  function ready(){ return boot().then(ok=>ok?Promise.all([...[...cast()].map(id=>'head/'+id),...dress()].map(n=>load(n).catch(()=>{}))).then(()=>true):false); }
  function use(v){ wanted=!!v; try{ if(v) localStorage.removeItem('c9_dots'); else localStorage.setItem('c9_dots','old'); }catch(_){} if(typeof POS_SPRITE!=='undefined') POS_SPRITE._ready=false; return v?ready():Promise.resolve(false); }
  return {line(v){ if(v!=null&&v!==LINE){ LINE=v; cells.clear(); } return LINE; },action,stance,stride,box,meet,follow,settle,contactAt:(620+654)/2/1461,fit,look,spot,get on(){ return on(); },get wanted(){ return wanted; },get state(){ return state; },boot,ready,use,clipFrame,tail,alias,cell,plain,has:k=>on()&&!!T[k],timeline:k=>T[k],frame:id=>F[id]||null,clips:T,load,stats:()=>({state,cells:cells.size,looks:looks.size,files:[...store.keys()].length}),_inflate:inflate,_streams:streams};
})();

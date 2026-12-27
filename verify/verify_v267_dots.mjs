// v267 새 선수 그림(DOT9) 검사 — 브라우저 없이 node 로 엔진을 그대로 돌린다(약 20초). 사용: node verify/verify_v267_dots.mjs
//   ① 자료 파일 241개: 있음 · 머리표 · 25MB 미만  ② 그림 2,261장: 비어 있지 않고 표에 적힌 테두리와 같음(이름표 · 강조 테두리 위치의 기준)  ③ 동작 길이 = v266 계약
//   ④ 선수 80명 + 유저: 얼굴이 모두 다름  ⑤ 의상 48벌 · 장비 20종: 입히면 그림이 달라짐  ⑥ 우리 팀/상대 팀 색이 다름
import fs from 'fs'; import vm from 'vm'; import path from 'path'; import {fileURLToPath} from 'url';
const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..').replace(/\\/g,'/');
class Pic{constructor(w,h){this.width=w;this.height=h;this.data=new Uint8ClampedArray(w*h*4);}}
const canvas=()=>{ const c={width:0,height:0,px:null}; c.getContext=()=>({createImageData:(w,h)=>new Pic(w,h),putImageData:d=>{c.px=new Uint8ClampedArray(d.data);},drawImage(){},clearRect(){}}); return c; };
const box={console,performance,setTimeout,clearTimeout,Promise,Uint8Array,Uint16Array,Uint32Array,Int8Array,Int16Array,DataView,Map,Set,Math,JSON,Object,Array,Number,String,Blob,Response,DecompressionStream,TextDecoder,atob,URLSearchParams,
  document:{createElement:canvas},localStorage:{getItem:()=>null,setItem(){},removeItem(){}},location:{search:'',href:'http://x/'},navigator:{},
  fetch:async u=>{ const b=fs.readFileSync(ROOT+'/'+String(u).replace(/^http:\/\/x\//,'').split('?')[0]); return {ok:true,status:200,arrayBuffer:async()=>b.buffer.slice(b.byteOffset,b.byteOffset+b.length)}; }};
box.window=box; box.globalThis=box; vm.createContext(box);
for(const f of ['05-v267a-dots-data.js','05-v267b-dots.js']) vm.runInContext(fs.readFileSync(ROOT+'/src/'+f,'utf8'),box,{filename:f});
const D=vm.runInContext('DOT9_DATA',box), E=vm.runInContext('DOT9',box);
let bad=0, n=0; const ok=(name,v,more='')=>{ n++; if(!v) bad++; console.log((v?'  ✅ ':'  ❌ ')+name+(more?' — '+more:'')); };
const t0=performance.now();
// ①
{ let big=0, sum=0, miss=[]; for(const p of Object.values(D.files)){ try{ const b=fs.readFileSync(ROOT+'/'+p); big=Math.max(big,b.length); sum+=b.length; if(b.toString('latin1',0,4)!=='C9D1') miss.push(p); }catch(e){ miss.push(p); } }
  ok('자료 파일 '+Object.keys(D.files).length+'개', !miss.length&&big<25e6, miss.length?miss.slice(0,3).join(' '):'가장 큰 파일 '+(big/1e6).toFixed(2)+'MB · 합계 '+(sum/1e6).toFixed(1)+'MB'); }
ok('준비(boot)', await E.boot(), E.state);
// 한 장 그리기: 필요한 자료를 다 받은 뒤
const draw=async(fr,o={})=>{ const {id='user',rival=false,...w}=o, L=E.look({role:fr.dot[0],id,kit:rival?'red':'blue',fit:null,items:[],...w}); await Promise.all([L.body,L.file,...L.layers,...L.hats.map(h=>'hat/'+h)].map(k=>E.load(k))); const c=E.plain(fr,rival,id,{fit:w.fit||null,items:w.items||[]}); return c&&c.px; };
const bounds=p=>{ let a=128,b=128,c=0,d=0; for(let i=0;i<16384;i++) if(p[i*4+3]){ const x=i&127,y=i>>7; if(x<a)a=x; if(x>c)c=x; if(y<b)b=y; if(y>d)d=y; } return [a,b,c+1,d+1]; };
const same=(p,q)=>{ let k=0; for(let i=0;i<p.length;i+=4) if(p[i]!==q[i]||p[i+1]!==q[i+1]||p[i+2]!==q[i+2]||p[i+3]!==q[i+3]) k++; return k; };
// ②
{ const seen=new Set(); let blank=0, off=0, alpha=0; for(const key of Object.keys(E.clips)){ const tl=E.clips[key]; for(const k of [...tl.keys,...(tl.tail?tl.tail.keys:[])]){ const fr=E.frame(k.frame), q=fr.dot.join('/'); if(seen.has(q)) continue; seen.add(q);
      const p=await draw(fr); if(!p){ blank++; continue; } for(let i=3;i<p.length;i+=4) if(p[i]&&p[i]!==255){ alpha++; break; } const b=bounds(p), e=D.ink4[fr.dot[0]][fr.dot[1]]; if(b.some((v,i)=>v!==e[i])) off++; } }
  const all=Object.values(D.ink4).reduce((s,v)=>s+v.length,0);
  ok('그림 '+seen.size+'장(표 '+all+'장)', seen.size===all&&!blank&&!off&&!alpha, '빈 그림 '+blank+' · 테두리 어긋남 '+off+' · 반투명 '+alpha); }
// ③
{ const T={'pitcher.pitch.DOWN':796,'batter.swing_back.BODY_RIGHT_HEAD_UP':1461,'fielder.throw.DOWN':750,'fielder.field.DOWN':680,'fielder.catch.DOWN':680,'fielder.sliding_catch.DOWN':636,'runner.slide.DOWN':580,'catcher.catch_back.BACK':680,'catcher.throw_back.DOWN':750};
  const w=Object.entries(T).filter(([k,v])=>!E.clips[k]||E.clips[k].duration!==v); ok('동작 길이 = v266 계약', !w.length, w.map(v=>v[0]).join(' '));
  const at=(k,p)=>{ const q=E.clips[k].keys.filter(v=>v.phase===p); return q.length?[q[0].start,q[q.length-1].start+q[q.length-1].dur].join('~'):'없음'; };
  ok('릴리스 · 임팩트 시각', at('pitcher.pitch.DOWN','release')==='582~616'&&at('batter.swing_back.BODY_RIGHT_HEAD_UP','contact')==='620~654', at('pitcher.pitch.DOWN','release')+' · '+at('batter.swing_back.BODY_RIGHT_HEAD_UP','contact')); }
// ④⑤⑥
const face=E.clipFrame('fielder.anchor.DOWN',0).frame, base=await draw(face), at=k=>E.clipFrame(k,0).frame, mound=at('pitcher.stand.DOWN');
{ const S=new Set(); for(const id of Object.keys(D.people)) S.add(Buffer.from(await draw(id[0]==='p'?mound:face,{id})).toString('base64')); const G=new Set(); for(const id of Object.keys(D.people)) G.add(Buffer.from(await draw(at('fielder.field.DOWN'),{id})).toString('base64')); ok('수비할 때 얼굴도 모두 다름(투수 포함)', G.size===Object.keys(D.people).length, G.size+'가지'); ok('선수 얼굴 '+Object.keys(D.people).length+'명 모두 다름', S.size===Object.keys(D.people).length, S.size+'가지'); }
{ let k=0, eq=[]; const S=new Set(); for(const set of Object.keys(D.wear)) for(const kind of ['classic','jacket']){ k++; const p=await draw(face,{fit:{set,kind,cap:set,helmet:set,bat:set,glove:set,catcher:set,key:set+kind}}); if(same(p,base)<200) eq.push(set+'_'+kind); S.add(Buffer.from(p).toString('base64')); } ok('상점 의상 '+k+'벌', !eq.length&&S.size===k, eq.length?eq.join(' '):S.size+'가지'); }
{ const where={fire:'batter.idle.BODY_RIGHT_HEAD_UP',wave:'batter.idle.BODY_RIGHT_HEAD_UP',bolt:'batter.idle.BODY_RIGHT_HEAD_UP',shell:'catcher.stand.DOWN',rocket:'catcher.stand.DOWN',diver:'catcher.stand.DOWN'}, eq=[]; for(const g of Object.keys(D.gear)){ const f=at(where[g]||'fielder.anchor.DOWN'); if(same(await draw(f,{items:[g]}),await draw(f))<30) eq.push(g); } ok('포지션 장비 '+Object.keys(D.gear).length+'종', !eq.length, eq.join(' ')); }
ok('상대 팀은 다른 색', same(await draw(face,{rival:true}),base)>500);
console.log((bad?'❌ ':'✅ ')+(n-bad)+'/'+n+' · '+((performance.now()-t0)/1000).toFixed(1)+'초'); process.exit(bad?1:0);

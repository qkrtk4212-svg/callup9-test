// CALLUP9 8 clubs · V8.5 · 128px RGBA · load once per game.
// Registered head samples and exposed hair silhouettes only. The body, gear and compositing order stay native.
const FieldFaces=(()=>{
 const dirs=['DOWN','DOWN-RIGHT','RIGHT','UP-RIGHT','UP','UP-LEFT','LEFT','DOWN-LEFT'];
 const rows=[4,3,2,1,0,7,6,5];
 function canvas(w,h){let c=document.createElement('canvas');c.width=w;c.height=h;return c}
 function read(c){return c.getContext('2d',{willReadFrequently:true})}
 async function decode(url){const im=new Image();im.src=url;await im.decode();return im}
 async function load(data){
  const uv=Object.create(null), raw=[], heads=Object.create(null),oldHeads=Object.create(null), actions=data.actions, ids=new Set(data.ids), tex=Object.create(null);
  for(const [key,s] of Object.entries(data.uv)){
    const str=atob(s),a=[];
    for(let i=0;i<str.length;i+=5){
      const dst=str.charCodeAt(i)*256+str.charCodeAt(i+1), src=str.charCodeAt(i+2)*256+str.charCodeAt(i+3);
      for(let j=0;j<str.charCodeAt(i+4);j++)a.push(dst+j,src+j)
    }
    uv[key]=new Uint16Array(a)
  }
  const tmp=canvas(128,128),ctx=read(tmp);
  for(const src of data.base){
    ctx.clearRect(0,0,128,128);ctx.drawImage(await decode(src),0,0);
    raw.push(new Uint32Array(ctx.getImageData(0,0,128,128).data.buffer))
  }
  const sheet=canvas(640,1280),sc=read(sheet);
  for(const [i,club] of data.clubs.entries()){
    if(data.oldAtlasUrls){
      const old=await decode(data.oldAtlasUrls[i]); sc.clearRect(0,0,640,1280);sc.drawImage(old,0,0);
      for(const [j,id] of club.playerIds.entries())oldHeads[id]=raw.map((_,d)=>new Uint32Array(sc.getImageData(d*128,j*128,128,128).data.buffer))
    }
    const image=await decode(data.atlasUrls?.[i]||club.atlas);
    if(image.naturalWidth!==640||image.naturalHeight!==club.playerIds.length*128)throw Error('Invalid atlas '+club.id);
    sc.clearRect(0,0,640,1280);sc.drawImage(image,0,0);
    for(const [j,id] of club.playerIds.entries()){
      if(!ids.has(id)||heads[id])throw Error('Invalid ID '+id);
      heads[id]=raw.map((_,d)=>new Uint32Array(sc.getImageData(d*128,j*128,128,128).data.buffer))
    }
  }
  if(Object.keys(heads).length!==ids.size)throw Error('Missing cards');
  sheet.width=tmp.width=1;
  const active=new Map(), comp=new Map(), pending=new Map();
  function mapFor(dir,key,t){
    const d=dir>4?8-dir:dir;
    return uv[dirs[d]+'/'+key+'/'+t]
  }
  function lookup(id,dir,key,t,prior=false){
    if(!heads[id]||!Number.isInteger(dir)||dir<0||dir>7)return null;
    const k=(prior?'old|':'')+id+'|'+key+'|'+dir+'|'+t;
    let val=active.get(k);
    if(val)return val;
    const m=mapFor(dir,key,t);if(!m)return null;
    const mirror=dir>4,di=mirror?8-dir:dir, orig=raw[di],repl=(prior?oldHeads:heads)[id][di];
    const entries=[];
    for(let j=0;j<m.length;j+=2){
      const q=m[j+1];
      if(orig[q]!==repl[q])entries.push(m[j]^(mirror?127:0),repl[q])
    }
    const gap=!prior&&di===4&&data.aperture?.[dirs[di]+'/'+key+'/'+t];
    if(gap)for(const code of gap){
       const col=data.tones[id][code>>>14];
       entries.push(code&16383,0xff000000|((col&255)<<16)|(col&65280)|(col>>>16))
    }
    const edge=!prior&&data.edge?.[dirs[di]+'/'+key+'/'+t]?.[data.cuts[id]];
    if(edge){
      const bin=atob(edge);
      for(let j=0;j<bin.length;j+=2){
        const code=bin.charCodeAt(j)*256+bin.charCodeAt(j+1);
        entries.push((code&16383)^(mirror?127:0), (code&16384)?0xff170a09:0)
      }
    }
    val=new Uint32Array(entries);
    if(active.size>=144)active.delete(active.keys().next().value);
    active.set(k,val);
    return val;
  }
  function apply(cell,id,dir,key,t,prior=false){
    const list=lookup(id,dir,key,t,prior);
    if(!list||cell.width!==128||cell.height!==128)return 0;
    const out=new Uint32Array(cell.data.buffer,cell.data.byteOffset,16384);
    let changes=0;
    for(let j=0;j<list.length;j+=2){
      const dst=list[j],ink=list[j+1];
      if(cell.data[dst*4+3]===255&&out[dst]!==ink){out[dst]=ink;changes++}
    }
    return changes
  }
  // Only the offline review page needs these sheets. Gameplay supplies the loaded texture.
  async function prepare(key,kit='blue'){
    const name=key+(kit==='red'?'.red':'');
    if(tex[name])return tex[name];
    if(!pending.has(name))pending.set(name,decode(data.sheets[name]).then(im=>{
      if(Object.keys(tex).length>=4)delete tex[Object.keys(tex)[0]];
      tex[name]=im;pending.delete(name);return im
    }));
    return pending.get(name)
  }
  function pose(id,dir,key,t,kit='blue',prior=false){
    const action=actions[key];if(action.direction)dir=4;
    const k=[id,dir,key,t,kit,prior].join('/');
    if(comp.has(k))return comp.get(k);
    const im=tex[key+(kit==='red'?'.red':'')];if(!im)throw Error('prepare first '+key);
    const dest=canvas(128,128),g=read(dest);
    g.drawImage(im,t*128,rows[dir]*128,128,128,0,0,128,128);
    if(id){
      const b=g.getImageData(0,0,128,128);
      dest.changes=apply(b,id,dir,key,t,prior);g.putImageData(b,0,0)
    }
    if(comp.size>=84)comp.delete(comp.keys().next().value);
    comp.set(k,dest);
    return dest
  }
  return {raw,uv,heads,dirs,rows,actions,mapFor,apply,pose,prepare,tex}
 }
 return {load,canvas,dirs,rows}
})();

// CALLUP9 V8.5. Supply actorPackPose(...).id and the registered player card ID.
// Call after resolving the team's original sheet and before c9DrawPlayerCell.
const LeagueFaces = (() => {
 function bind(lib, limit = 72) {
   const actions=Object.fromEntries(Object.entries(lib.actions).map(([k,v])=>[v.prefix,k]));
   const tiles = new Map(), sheetIds = new WeakMap();
   let serial = 0;
   function cell(image, frame, poseId, cardId) {
     if (!Object.hasOwn(lib.heads,cardId) || !poseId || !image || !frame || frame.w!==128 || frame.h!==128) return null;
     const parts = poseId.split('.');
     const clip=actions[parts[0]], meta=lib.actions[clip];
     if (!meta || (meta.direction && meta.direction!==parts[1])) return null;
     const dir=meta.direction?4:lib.dirs.indexOf(parts[1]), t=Number(parts[2]);
     if (parts.length!==3 || !clip || dir<0 || !Number.isInteger(t) || t<0 || !meta.seq.includes(t) || frame.texture!==meta.texture ||
         frame.x!==t*128 || frame.y!==lib.rows[dir]*128) return null;
     if (!sheetIds.has(image)) sheetIds.set(image,++serial);
     const key=[sheetIds.get(image),cardId,poseId].join('/');
     let rec=tiles.get(key);
     if (rec) { tiles.delete(key); tiles.set(key,rec); return rec }
     const surface=FieldFaces.canvas(128,128);
     const ctx=surface.getContext('2d',{willReadFrequently:true});
     if(!ctx) return null;
     ctx.drawImage(image,frame.x,frame.y,128,128,0,0,128,128);
     const buf=ctx.getImageData(0,0,128,128);
     const changes=lib.apply(buf,cardId,dir,clip,t);
     if(!changes) return null;
     ctx.putImageData(buf,0,0);
     rec={image:surface,frame:{...frame,x:0,y:0},changes};
     if(tiles.size>=limit)tiles.delete(tiles.keys().next().value);
     tiles.set(key,rec);
     return rec;
   }
   return {cell,clear:()=>tiles.clear()};
 }
 return {bind};
})();

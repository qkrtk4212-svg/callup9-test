/* Short landscape phones only. Camera framing and original-map backdrop, no game-state edits. */
(function installShortLandscapeCamera(){
  'use strict';
  if(window.__c9WideCamera)return;
  const oldIdle=idleZoom,oldBounds=refreshViewZoomBounds,oldEffective=effectiveViewZoom,oldPoint=camIdlePoint,oldDraw=drawScene;
  function active(){
    const e=document.getElementById('field-canvas');if(!e)return false;
    const w=e.clientWidth,h=e.clientHeight;
    return w>=700&&h<=540&&w/h>=1.65;
  }
  function fit(){
    if(!(bgScale>0)||!cvW)return null;
    const dpr=cvW/Math.max(1,cv.clientWidth);
    const points=[FHOME.lf,FHOME.cf,FHOME.rf,FHOME.catcher,PLATE];
    const head=110*vS*SPR_K*BG_SPR_K,foot=18*vS*SPR_K*BG_SPR_K;
    const left=Math.min(...points.map(p=>TX(p.x)))-head*.46;
    const right=Math.max(...points.map(p=>TX(p.x)))+head*.46;
    const top=Math.min(...points.map(p=>TY(p.y)))-head;
    const bottom=Math.max(...points.map(p=>TY(p.y)))+foot;
    // Clear the real scorebug and lower commentary; central home plate stays visible.
    const targetTop=22*dpr,targetBottom=Math.max(targetTop+110*dpr,(_coverFieldH||cvH)-14*dpr);
    let z=Math.min((cvW-44*dpr)/Math.max(1,right-left),(targetBottom-targetTop)/Math.max(1,bottom-top));
    z=Math.max(.12,Math.min(2,z));
    if(Math.abs(z-1)<.0002)z=.9998;
    return {z,x:(left+right)*.5,y:(top+bottom)*.5,tx:cvW*.62,ty:(targetTop+targetBottom)*.5};
  }
  idleZoom=function(){
    const f=active()&&fit();if(f)return f.z;
    const e=document.getElementById('field-canvas');
    // The original zoom control can reach 160%; use that verified overview as the roomy-screen default.
    if(e&&e.clientWidth>=700&&e.clientHeight>540)return Math.min(oldIdle(),1.6);
    return oldIdle();
  };
  refreshViewZoomBounds=function(){
    if(!active())return oldBounds();
    const f=fit();if(!f)return oldBounds();
    refreshMapBounds();
    // The old square-map cover minimum cannot dictate a short landscape camera.
    // The surrounding original world renders where available; backdrop below fills any remainder.
    // v248 [사용자 지시] 축소해도 맵 바깥이 보이면 안 된다 — 가로·세로 둘 다 맵이 덮는 배율(oldBounds 의 cover 하한) 아래로 내려가지 않는다.
    oldBounds();const cover=_viewZoomMin;
    _viewZoomMin=Math.max(f.z*.7,cover);_autoZoomFloor=_viewZoomMin;_zoomMinDyn=Math.max(ZOOM_MIN,Math.min(ZOOM_MAX,_viewZoomMin/f.z));
    if(userZoom<_zoomMinDyn)userZoom=_zoomMinDyn;
    if(_uzTarget<_zoomMinDyn)_uzTarget=_zoomMinDyn;
  };
  effectiveViewZoom=function(camZ){
    if(!active())return oldEffective(camZ);
    const f=fit();if(!f)return oldEffective(camZ);
    return Math.max(_viewZoomMin,(camZ==null?camZoom:camZ)*userZoom);   // v248: 맵 cover 하한
  };
  camIdlePoint=function(){
    const f=active()&&fit();if(!f)return oldPoint();
    return {x:(f.z*f.x-f.tx)/(f.z-1),y:(f.z*f.y-f.ty)/(f.z-1)};
  };
  drawScene=function(advanceCamera){
    if(!active()||!ctx||!STADIUM||!STADIUM.complete||!STADIUM.naturalWidth)return oldDraw(advanceCamera);
    const rawFill=ctx.fillRect;
    // Reuse the currently loaded stadium image only. No painted extension or generated asset.
    ctx.fillRect=function(x,y,w,h){
      if(x===0&&y===0&&w===cvW&&h===cvH&&this.fillStyle==='#08101c'){
        rawFill.call(this,x,y,w,h);
        const im=STADIUM,k=Math.max(cvW/im.naturalWidth,cvH/im.naturalHeight);
        this.save();this.globalAlpha=.42;this.imageSmoothingEnabled=true;
        this.drawImage(im,(cvW-im.naturalWidth*k)*.5,(cvH-im.naturalHeight*k)*.5,im.naturalWidth*k,im.naturalHeight*k);
        this.restore();return;
      }
      return rawFill.call(this,x,y,w,h);
    };
    try{return oldDraw(advanceCamera);}finally{ctx.fillRect=rawFill;}
  };
  function refit(){
    try{
      _forceResync=true;
      if(typeof cv!=='undefined'&&cv&&cv.clientWidth){
        syncSize();
        if(active()&&_camIdleOn){const p=camIdlePoint();camFX=p.x;camFY=p.y;camZoom=idleZoom();_camTgtX=camFX;_camTgtY=camFY;_camTgtZ=camZoom;_cdur=0;}
        drawScene(false);updateZoomUI();
      }
    }catch(e){console.warn('Landscape camera refit',e);}
  }
  window.addEventListener('resize',()=>requestAnimationFrame(refit));
  window.__c9WideCamera={active,fit,refit};
  requestAnimationFrame(refit);
})();

/* ══════════════════════════════════════════════════════════════
   11-devtools.js — 개발용 진단 오버레이 (v145)

   왜 필요한가
     웹뷰에서는 DevTools 콘솔을 볼 수 없다. JS 에러가 나도 화면이 조용히 멈추거나
     일부 기능만 죽어서, 원인을 찾으려면 PC 브라우저로 재현해야 했다.
     이 파일은 **에러를 화면에 바로 띄운다.**

   끄는 법
     DEV_TOOLS = false 로 두면 아무것도 하지 않는다(운영 빌드).
     실행 중에는 DevTools.disable() / DevTools.enable() 로도 전환된다.

   주의
     여기서 발생한 오류가 게임을 막으면 안 되므로 전 경로를 try/catch 로 감쌌다.
   ══════════════════════════════════════════════════════════════ */

const DEV_TOOLS = true;      // 운영 빌드에서는 false

const DevTools = (function(){
  let on = DEV_TOOLS, box = null, count = 0;
  const log = [];

  function ensure(){
    if(box || !on) return box;
    try{
      box = document.createElement('div');
      box.id = 'dev-errbox';
      box.innerHTML = '<div class="de-hd"><b>JS 오류</b>'
        + '<span class="de-n">0</span>'
        + '<button class="de-copy" type="button">복사</button>'
        + '<button class="de-x" type="button">닫기</button></div>'
        + '<div class="de-body"></div>';
      document.body.appendChild(box);
      box.querySelector('.de-x').onclick = ()=>{ box.style.display='none'; };
      box.querySelector('.de-copy').onclick = ()=>{
        try{ navigator.clipboard.writeText(log.join('\n\n')); }catch(e){}
      };
    }catch(e){ box = null; }
    return box;
  }

  function push(kind, msg, where){
    if(!on) return;
    try{
      count++;
      const line = '[' + kind + '] ' + msg + (where ? ('\n  ' + where) : '');
      log.push(line);
      if(log.length > 30) log.shift();
      const b = ensure(); if(!b) return;
      b.style.display = '';
      b.querySelector('.de-n').textContent = count;
      const body = b.querySelector('.de-body');
      const row = document.createElement('div');
      row.className = 'de-row';
      row.textContent = line;
      body.insertBefore(row, body.firstChild);
      while(body.children.length > 12) body.removeChild(body.lastChild);
    }catch(e){}
  }

  try{
    window.addEventListener('error', function(e){
      const w = e.filename ? (String(e.filename).split('/').pop() + ':' + e.lineno) : '';
      push('오류', e.message || String(e.error || ''), w);
    });
    window.addEventListener('unhandledrejection', function(e){
      const r = e.reason;
      push('Promise', (r && (r.message || r)) ? String(r.message || r) : '알 수 없음',
           (r && r.stack) ? String(r.stack).split('\n')[1] : '');
    });
  }catch(e){}

  return {
    enable(){ on = true; },
    disable(){ on = false; if(box) box.style.display='none'; },
    isOn: ()=>on,
    count: ()=>count,
    dump: ()=>log.slice(),
    // 수동 기록 — 재현 어려운 지점에 심어 두고 쓴다
    note(msg){ push('메모', String(msg), ''); }
  };
})();

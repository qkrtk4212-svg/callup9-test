/* ══ v258 연출 효과 켬/끔 — 한 자리 ═══════════════════════════════════════════════
   [사용자 지시 2026-12-18] 아이폰 사파리에서 로비 캐릭터 · 콘페티 · 승패 연출이 안 돈다 → 진단: 기기의 '동작 줄이기'
     (prefers-reduced-motion) 를 켠 기기면 게임이 연출을 통째로 껐다(src 37곳 · styles 26개 파일 40블록).
     → 기기 설정 대신 게임 안 스위치 하나가 정한다: 내 프로필 → 설정 → 화면 → '연출 효과'(기본 켬).
   · c9Reduced() — 예전 matchMedia('(prefers-reduced-motion: reduce)').matches 자리가 부른다. 부를 때마다 지금 값을 돌려준다.
   · html.c9-rm — 예전 CSS @media (prefers-reduced-motion: reduce) 블록이 이 클래스 선택자로 바뀌었다(끔일 때만 붙는다).
   · 저장: G.player.settings.motion(세이브와 같이 간다) + localStorage 'callup9motion'(세이브를 읽기 전 첫 화면 · 오프닝 문서가 본다).
   · 바뀌면 window 에 'c9motion' 이벤트 — 로비(콘페티 · 배너 넘김 · 주루 빛)와 치어리더 로비 캐릭터가 듣는다.
   ⚠ 경기장 치어리더(C9Cheer)는 이 설정과 무관하게 계속 움직인다(사용자 지시 "인게임은 계속 노출").
   ⚠ 이 파일은 G 보다 먼저 돈다 — G 접근은 전부 try 안(합본은 한 스크립트라 선언 전 접근이 ReferenceError). */
const C9Motion = (()=>{
  const KEY = 'callup9motion';
  function stored(){
    try{ const s = G.player.settings; if(s && typeof s.motion === 'boolean') return s.motion; }catch(e){}
    try{ if(localStorage.getItem(KEY) === '0') return false; }catch(e){}
    return true;
  }
  let cur = stored();
  // 켤 때(c9-rm 을 뗄 때) — 끔 동안 animation:none 이던 한 번짜리 등장 애니메이션(화면 scrIn2 · 설정 창 v167PopIn 등)은
  //  이름이 되살아나며 0부터 다시 돈다 → 보고 있던 창과 뒤 화면이 깜빡인다(v258 검토). 방금 다시 시작된 유한 애니메이션은
  //  바로 끝 상태로 보낸다. 스위치 자체의 켬 애니메이션(.st-sw 안)과 무한 반복(콘페티 · 타자 대기 등)은 그대로 둔다.
  function settle(){
    try{ document.getAnimations().forEach(a=>{ try{
      if(!a.animationName || a.playState !== 'running' || (a.currentTime || 0) > 60) return;
      const t = a.effect && a.effect.getComputedTiming(); if(!t || t.iterations === Infinity) return;
      const el = a.effect.target; if(el && el.closest && el.closest('.st-sw')) return;
      a.finish();
    }catch(e){} }); }catch(e){}
  }
  function apply(){ try{ const h = document.documentElement, was = h.classList.contains('c9-rm'); h.classList.toggle('c9-rm', !cur); if(was && cur) settle(); }catch(e){} }
  function mirror(){ try{ localStorage.setItem(KEY, cur ? '1' : '0'); }catch(e){} }
  function emit(){ try{ window.dispatchEvent(new CustomEvent('c9motion', { detail:{ on:cur } })); }catch(e){} }
  function set(v){
    v = !!v;
    try{ G.player.settings = G.player.settings || {}; G.player.settings.motion = v; }catch(e){}
    const changed = (v !== cur); cur = v; mirror(); apply();
    if(changed) emit();
  }
  // 세이브를 읽은 뒤(02-state applyProfile) 한 번 — 세이브 값이 첫 화면 값(localStorage)과 다르면 맞춘다
  function sync(){ const v = stored(); const changed = (v !== cur); cur = v; apply(); mirror(); if(changed) emit(); }
  // 저장 데이터 초기화 때 — 설정도 기본(켬)으로. 설정 탭의 초기화는 새로고침을 안 하므로 메모리 값도 같이 되돌린다
  //  (안 그러면 다음 saveGame 이 motion:false 를 다시 쓰고 미러는 비어 다음 실행의 오프닝과 게임 판정이 어긋났다 — v258 검토)
  function forget(){
    try{ localStorage.removeItem(KEY); }catch(e){}
    try{ if(G.player && G.player.settings) delete G.player.settings.motion; }catch(e){}
    const changed = !cur; cur = true; apply(); if(changed) emit();
  }
  apply();
  return { on: ()=>cur, reduced: ()=>!cur, set, sync, forget };
})();
function c9Reduced(){ return C9Motion.reduced(); }

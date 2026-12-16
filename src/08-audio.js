/* ══════════════════════════════════════════════════════════════
   08-audio.js — 사운드 · 햅틱 (v132)

   상용 모바일 게임과의 가장 큰 체감 차이가 '무음'이었다.
   다만 병합본이 이미 50MB 라 오디오 파일을 더할 수 없다.
   → Web Audio API 로 **런타임 합성**한다. 추가 에셋 0KB.

   설계 원칙
   - 오실레이터 + 노이즈 버퍼 + ADSR 엔벨로프만 사용한다. 샘플 파일 없음.
   - 모바일 웹뷰는 사용자 제스처 전에는 소리를 못 낸다.
     첫 pointerdown/keydown 에서 컨텍스트를 깨우고, 그전 요청은 조용히 버린다.
   - 소리는 '게임 피드백'이지 배경음악이 아니다. BGM 은 넣지 않는다
     (엠팍 웹뷰는 다른 탭·앱과 함께 쓰이는 환경이라 배경음이 방해가 된다).
   - 모든 재생은 try/catch 로 감싼다. 오디오 실패가 게임 진행을 막으면 안 된다.
   ══════════════════════════════════════════════════════════════ */

const SFX = (function(){
  let ctx = null, master = null, sfxLim = null, ready = false, unlocked = false;
  let noiseBuf = null;

  function settings(){
    try{
      if(!G.player.settings) G.player.settings = {};
      const s = G.player.settings;
      if(typeof s.sound  !== 'boolean') s.sound  = true;
      if(typeof s.haptic !== 'boolean') s.haptic = true;
      return s;
    }catch(e){ return {sound:false, haptic:false}; }
  }

  function ensure(){
    if(ready) return true;
    try{
      const AC = window.AudioContext || window.webkitAudioContext;
      if(!AC) return false;
      /* v155: 오디오 버퍼를 크게 잡는다.
         게이트 탭 직후 오프닝 iframe(33KB HTML + base64 이미지)이 로드되면서
         메인 스레드가 수백 ms 막힌다. 버퍼가 작으면 오디오 스레드가 굶어
         **언더런(지지직거리는 글리치)** 이 난다 — 이건 파형 분석으로는 재현되지 않는다.
         'playback' 힌트는 지연을 늘리는 대신 글리치 저항력을 크게 높인다.
         효과음이 수십 ms 늦어지지만 이 게임에서는 체감되지 않는다. */
      try{ ctx = new AC({latencyHint:'playback'}); }
      catch(e){ ctx = new AC(); }
      master = ctx.createGain();
      /* v156: 효과음이 전반적으로 작다는 지적.
         마스터를 0.5 → 0.82 로 올리고, 컴프레서 threshold 를 낮춰
         큰 소리는 완만히 받아 주되 평균 음량은 확실히 키운다. */
      master.gain.value = 0.82;
      /* v151: 효과음도 여러 개가 겹치면 합이 1.0 을 넘는다.
         BGM 과 같은 설정의 리미터를 거쳐 출력한다. */
      sfxLim = ctx.createDynamicsCompressor();
      // v155: BGM 과 같은 이유로 완만하게. 3ms attack 은 저역 파형을 찌그러뜨린다.
      sfxLim.threshold.setValueAtTime(-5, ctx.currentTime);
      sfxLim.knee.setValueAtTime(12, ctx.currentTime);
      sfxLim.ratio.setValueAtTime(4, ctx.currentTime);
      sfxLim.attack.setValueAtTime(0.018, ctx.currentTime);
      sfxLim.release.setValueAtTime(0.28, ctx.currentTime);
      sfxLim.connect(ctx.destination);
      master.connect(sfxLim);
      // 화이트노이즈 1초 — 타격·환호·포구에 재사용한다
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
      const d = noiseBuf.getChannelData(0);
      for(let i=0;i<d.length;i++) d[i] = Math.random()*2 - 1;
      ready = true;
      return true;
    }catch(e){ return false; }
  }

  // 첫 사용자 제스처에서 깨운다(자동재생 정책)
  function unlock(){
    if(unlocked){
      try{ if(ctx && ctx.state === 'suspended') ctx.resume(); }catch(e){}
      try{ if(typeof BGM!=='undefined') BGM.onUnlock(); }catch(e){}
      return;
    }
    if(!ensure()) return;
    unlocked = true;
    try{ if(ctx.state === 'suspended') ctx.resume(); }catch(e){}
    try{ if(typeof BGM!=='undefined') BGM.onUnlock(); }catch(e){}
  }

  function on(){ return settings().sound && unlocked && ready; }

  // ── 금관(FM) 한 음 — 팡파르용 ── v135
  //  BGM 의 brass() 와 같은 원리. 승리·티어업 팡파르를 스포츠 게임답게 만든다.
  function brass(o){
    if(!on()) return;
    try{
      const t0 = ctx.currentTime + (o.delay||0), f = o.f0, dur = o.dur;
      const out = ctx.createGain();
      out.gain.setValueAtTime(0.0001, t0);
      out.gain.exponentialRampToValueAtTime(o.vol||0.12, t0+0.030);
      out.gain.exponentialRampToValueAtTime((o.vol||0.12)*0.6, t0+0.18);
      out.gain.exponentialRampToValueAtTime(0.0001, t0+dur);
      out.connect(master);
      const lp = ctx.createBiquadFilter();
      lp.type='lowpass'; lp.Q.value=0.7;
      lp.frequency.setValueAtTime(700, t0);
      lp.frequency.exponentialRampToValueAtTime(4600, t0+0.05);
      lp.frequency.exponentialRampToValueAtTime(2000, t0+Math.min(dur,0.5));
      lp.connect(out);
      [0,+6,-6].forEach((cents,i)=>{
        const car=ctx.createOscillator(), mod=ctx.createOscillator(), mg=ctx.createGain(), cg=ctx.createGain();
        car.type='sine'; mod.type='sine';
        car.frequency.setValueAtTime(f,t0); car.detune.setValueAtTime(cents,t0);
        mod.frequency.setValueAtTime(f,t0);
        mg.gain.setValueAtTime(f*0.4,t0);
        mg.gain.exponentialRampToValueAtTime(f*5.6, t0+0.032);
        mg.gain.exponentialRampToValueAtTime(f*1.2,  t0+Math.min(dur,0.42));
        mod.connect(mg); mg.connect(car.frequency);
        cg.gain.value = (i===0?0.62:0.24);
        car.connect(cg); cg.connect(lp);
        car.start(t0); mod.start(t0);
        car.stop(t0+dur+0.05); mod.stop(t0+dur+0.05);
      });
    }catch(e){}
  }

  // ── 기본 빌딩 블록 ──
  function tone(o){
    if(!on()) return;
    try{
      const t0 = ctx.currentTime + (o.delay||0);
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = o.type || 'sine';
      osc.frequency.setValueAtTime(o.f0, t0);
      if(o.f1) osc.frequency.exponentialRampToValueAtTime(Math.max(1,o.f1), t0 + o.dur);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(o.vol||0.2, t0 + (o.atk||0.006));
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + o.dur);
      osc.connect(g); g.connect(master);
      osc.start(t0); osc.stop(t0 + o.dur + 0.02);
    }catch(e){}
  }
  function noise(o){
    if(!on()) return;
    try{
      const t0 = ctx.currentTime + (o.delay||0);
      const src = ctx.createBufferSource();
      src.buffer = noiseBuf;
      src.loop = true;
      const bp = ctx.createBiquadFilter();
      bp.type = o.filter || 'bandpass';
      bp.frequency.setValueAtTime(o.f0, t0);
      if(o.f1) bp.frequency.exponentialRampToValueAtTime(Math.max(1,o.f1), t0 + o.dur);
      bp.Q.value = o.q || 1;
      const g = ctx.createGain();
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(o.vol||0.2, t0 + (o.atk||0.008));
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + o.dur);
      src.connect(bp); bp.connect(g); g.connect(master);
      src.start(t0); src.stop(t0 + o.dur + 0.02);
    }catch(e){}
  }

  /* ══════ v148: 타격감 있는 임팩트 빌더 ══════
     기존 타격음은 지속 33ms·저역 16%·어택 7ms 로 '툭' 하고 끝났다.
     실제 배트 타격은 네 겹으로 들린다.
       ① 트랜지언트  1~2ms  아주 짧은 고역 스파이크 = '크랙'
       ② 크랙 바디    ~70ms  2.8k→1k 밴드패스 = 나무 울림
       ③ 몸통        ~160ms 450→160Hz = 타구의 무게
       ④ 서브        ~220ms 사인 140→45Hz = 배에 닿는 저역
     여기에 짧은 테일을 붙이고, 매번 주파수를 ±8% 흔들어 반복 피로를 없앤다. */
  const jit = (v, amt)=> v * (1 + (Math.random()*2-1)*(amt||0.08));

  function impact(o){
    if(!on()) return;
    const g = o.gain==null ? 1 : o.gain;
    const t0 = (o.delay||0);
    try{
      // ① 트랜지언트 — 어택을 1ms 대로 만든다
      noise({filter:'highpass', f0:jit(o.tf||7000), dur:0.018, vol:0.44*g*(o.tv||1),
             atk:0.0012, delay:t0});
      // ② 크랙 바디
      noise({filter:'bandpass', f0:jit(o.cf||2800), f1:jit(o.cf2||1000), q:1.1,
             dur:o.cd||0.075, vol:0.34*g, atk:0.002, delay:t0});
      // ③ 몸통
      noise({filter:'bandpass', f0:jit(o.bf||400), f1:jit(o.bf2||130), q:0.9,
             dur:o.bd||0.18, vol:0.46*g, atk:0.004, delay:t0+0.004});
      // ④ 서브 — 무게. 타격감의 대부분이 여기서 나온다
      tone({type:'sine', f0:jit(o.sf||130), f1:jit(o.sf2||42),
            dur:o.sd||0.26, vol:0.78*g, atk:0.002, delay:t0+0.002});
      // ④-b 서브 하모닉 — 작은 스피커에서도 저역이 인지되게(미싱 펀더멘털)
      tone({type:'triangle', f0:jit((o.sf||130)*2), f1:jit((o.sf2||42)*2),
            dur:(o.sd||0.26)*0.7, vol:0.26*g, atk:0.003, delay:t0+0.002});
      /* v158: **나무 배트 공명**.
         지금까지는 노이즈 레이어만 있어 '퍽' 하는 둔탁한 소리였다.
         나무 배트의 '딱!' 은 노이즈가 아니라 **배트 몸통이 짧게 울리는 공명**에서 온다.
         금속 배트는 링이 길고 높지만(1~2kHz, 200ms+), 나무는 **낮고 짧다**(600Hz대, 50ms).
         비조화 비율(1 : 1.9 : 3.95)로 쌓아야 '나무'로 들린다 — 정수배로 쌓으면 악기음이 된다. */
      if(o.wood!==false){
        const wf = o.wf || 620;
        [[1.00, 0.62, 0.055],[1.90, 0.34, 0.042],[3.95, 0.17, 0.030]].forEach(function(w){
          tone({type:'sine', f0:jit(wf*w[0], 0.05), f1:jit(wf*w[0]*0.94, 0.03),
                dur:w[2]*(o.wd||1), vol:0.62*g*w[1]*(o.wv==null?1:o.wv),
                atk:0.0012, delay:t0+0.001});
        });
      }
      // 테일 — 공간감(잔향 대용)
      if(o.tail!==false)
        noise({filter:'lowpass', f0:jit(1400), f1:jit(400), q:0.6,
               dur:o.td||0.20, vol:0.10*g, atk:0.02, delay:t0+0.02});
    }catch(e){}
  }

  // 배트가 공기를 가르는 소리 — 스윙 전체에 깔린다
  function whoosh(o){
    if(!on()) return;
    const g=(o&&o.gain)||1, d=(o&&o.dur)||0.16;
    try{
      noise({filter:'bandpass', f0:jit(700), f1:jit(2600), q:0.8,
             dur:d, vol:0.16*g, atk:d*0.55, delay:(o&&o.delay)||0});
    }catch(e){}
  }

  function drum2(kind, vol){
    try{ noise({filter:'highpass', f0:7000, dur:0.04, vol:vol, atk:0.002}); }catch(e){}
  }
  // 짧은 박수 한 번(rally 빌드업용)
  function drumHit(delay, kind, vol){
    try{ noise({filter:'bandpass', f0:1700, q:1.2, dur:0.06, vol:vol, atk:0.002, delay:delay}); }catch(e){}
  }
  // 관중 — 규모와 길이를 조절해 상황별로 쓴다
  function crowd(o){
    if(!on()) return;
    const g=(o&&o.gain)||1, d=(o&&o.dur)||1.1;
    try{
      noise({filter:'lowpass', f0:jit(500,0.05), f1:jit(2400,0.05), q:0.6,
             dur:d, vol:0.17*g, atk:d*0.28, delay:(o&&o.delay)||0});
      noise({filter:'bandpass', f0:jit(1300,0.05), q:0.5,
             dur:d*0.9, vol:0.07*g, atk:d*0.35, delay:((o&&o.delay)||0)+0.04});
    }catch(e){}
  }

  // ── 사운드 사전 ──
  //  야구 소리는 전부 '짧은 노이즈 + 필터 스윕' 조합으로 만든다.
  const BANK = {
    tap:      ()=>{ tone({type:'triangle', f0:660, f1:520, dur:0.05, vol:0.10}); },
    back:     ()=>{ tone({type:'triangle', f0:420, f1:300, dur:0.07, vol:0.09}); },
    toggle:   ()=>{ tone({type:'square',   f0:880, f1:1180, dur:0.05, vol:0.06}); },
    error:    ()=>{ tone({type:'sawtooth', f0:200, f1:130, dur:0.16, vol:0.10}); },
    coin:     ()=>{ tone({type:'square', f0:988, dur:0.06, vol:0.07});
                    tone({type:'square', f0:1319, dur:0.09, vol:0.07, delay:0.05}); },
    // ── 타격 계열 (v148: 4겹 임팩트 + 강도 차등 + 매번 미세 변주) ──
    // 평범한 안타
    hit:      (o)=>{ const g=(o&&o.gain)||1;
                     whoosh({gain:0.7*g, dur:0.13});
                     impact({gain:0.95*g, delay:0.06, wf:640, wv:1.0});
                     crowd({gain:0.22*g, dur:0.7, delay:0.20}); },
    // 홈런 — 가장 두껍게. 저역을 더 내리고 몸통을 길게 끈다
    homer:    (o)=>{ const g=(o&&o.gain)||1;
                     whoosh({gain:0.9*g, dur:0.15});
                     impact({gain:0.95*g, delay:0.06, tf:8200, tv:1.25,
                             cf:3400, cf2:1100, cd:0.10,
                             bf:520, bf2:120, bd:0.30,
                             sf:150, sf2:38, sd:0.42, td:0.40,
                             wf:580, wd:1.6, wv:1.25});   // 홈런: 배트가 길고 깊게 울린다
                     [784,1047].forEach((f,i)=> brass({f0:f, dur:0.34, vol:0.10*g, delay:0.22+i*0.09}));
                     crowd({gain:1.05*g, dur:2.0, delay:0.30}); },
    // 헛스윙 — 임팩트 없이 바람만. 타격음과의 대비가 타격감을 만든다
    miss:     (o)=>{ const g=(o&&o.gain)||1;
                     whoosh({gain:1.15*g, dur:0.19});
                     noise({filter:'highpass', f0:4200, dur:0.05, vol:0.06*g, atk:0.03}); },
    // 포구 — 가죽 미트
    // 포수 미트 — 강속구가 꽂히는 날카로운 '팡'
    mitt:     (o)=>{ const g=(o&&o.gain)||1;
                     impact({wood:false, gain:0.70*g, tf:6800, tv:0.85, cf:2200, cf2:800, cd:0.05,
                             bf:520, bf2:200, bd:0.10, sf:150, sf2:75, sd:0.12,
                             td:0.10}); },
    // 관중 환호 — 넓은 대역 노이즈를 천천히 열고 닫는다
    cheer:    (d)=>{ noise({filter:'lowpass', f0:600, f1:2200, dur:1.1, vol:0.16, q:0.6, atk:0.25, delay:d||0}); },
    // 뽑기
    reveal:   ()=>{ tone({type:'sine', f0:520, f1:1040, dur:0.16, vol:0.12}); },
    rare:     ()=>{ [0,0.08,0.16].forEach((d,i)=> tone({type:'sine', f0:660*Math.pow(1.26,i), dur:0.22, vol:0.11, delay:d}));
                    BANK.cheer(0.1); },
    // 결과
    // v135: 승리 팡파르를 금관으로. 스포츠 게임의 그 소리.
    win:      ()=>{ [523,659,784].forEach((f,i)=> brass({f0:f, dur:0.34, vol:0.11, delay:i*0.11}));
                    [1047,1047].forEach((f,i)=> brass({f0:f, dur:i?0.62:0.20, vol:0.13, delay:0.33+i*0.22}));
                    brass({f0:784, dur:0.62, vol:0.075, delay:0.55});     // 화음
                    BANK.cheer(0.15); },
    lose:     ()=>{ [392,330,262].forEach((f,i)=> tone({type:'triangle', f0:f, dur:0.34, vol:0.11, delay:i*0.13})); },
    draw:     ()=>{ [440,554].forEach((f,i)=> tone({type:'triangle', f0:f, dur:0.28, vol:0.11, delay:i*0.11})); },
    tierup:   ()=>{ [523,659,784,1047].forEach((f,i)=> brass({f0:f, dur:0.26, vol:0.10, delay:i*0.09}));
                    brass({f0:1319, dur:0.70, vol:0.12, delay:0.36});
                    brass({f0:1047, dur:0.70, vol:0.07, delay:0.36}); },
    // v134 추가
    tierdown: ()=>{ [784,659,523,392].forEach((f,i)=> tone({type:'square', f0:f, dur:0.28, vol:0.09, delay:i*0.11})); },

    /* ── v147: 경기 연출 프레임에 직접 붙는 효과음 ──
       v145 는 타석 '결과 집계' 시점에 소리를 냈다. 화면의 실제 접촉·포구 프레임과 어긋난다.
       v146 크로스체크에서 확인된 지적을 받아들여, 렌더러가 프레임마다 부르는 키를 갖춘다.
       음원 파일은 쓰지 않는다(합성 유지). gain 옵션으로 세기를 조절한다. */
    bat_hit:  (o)=>{ BANK.hit(o); },
    // v148 [수정] 06-render 의 animateHit 이 이 두 키를 부르는데 정의가 없어
    //   **홈런과 장타에 소리가 나지 않고 있었다.** 별칭을 연결한다.
    bat_homer:(o)=>{ BANK.homer(o); },
    bat_extra:(o)=>{ BANK.bat_solid(o); },
    // 장타 — 안타와 홈런 사이. 몸통을 더 길게
    bat_solid:(o)=>{ const g=(o&&o.gain)||1;
                     whoosh({gain:0.8*g, dur:0.14});
                     impact({gain:0.92*g, delay:0.06, cf:3100, bf:490, bf2:140,
                             bd:0.22, sf:145, sf2:42, sd:0.30, td:0.28,
                             wf:610, wd:1.25, wv:1.12});
                     crowd({gain:0.46*g, dur:1.1, delay:0.24}); },
    // 파울·빗맞은 타구 — 고역이 죽고 둔탁하다
    bat_foul: (o)=>{ const g=(o&&o.gain)||1;
                     whoosh({gain:0.6*g, dur:0.12});
                     impact({gain:0.72*g, delay:0.05, tf:4200, tv:0.55, wf:700, wd:0.5, wv:0.6,
                             cf:1500, cf2:600, cd:0.05,
                             bf:380, bf2:150, bd:0.11,
                             sf:120, sf2:55, sd:0.13, td:0.10}); },
    // 헛스윙(경기 프레임용)
    bat_miss: (o)=>{ BANK.miss(o); },
    // 번트 — 배트를 대기만 한다. 스윙 바람이 없고 공명도 짧고 낮다
    bat_bunt: (o)=>{ const g=(o&&o.gain)||1;
                     impact({gain:0.50*g, tf:4600, tv:0.45,
                             cf:1300, cf2:520, cd:0.035,
                             bf:340, bf2:140, bd:0.075,
                             sf:110, sf2:55, sd:0.10,
                             wf:520, wd:0.55, wv:0.85, td:0.08}); },
    // 담장 직격
    wall_hit: (o)=>{ const g=(o&&o.gain)||1;
                     impact({wood:false, gain:0.9*g, tf:3000, tv:0.7, cf:900, cf2:300, cd:0.09,
                             bf:260, bf2:90, bd:0.24, sf:95, sf2:40, sd:0.30, td:0.30}); },
    // 타구 바운드
    ball_bounce:(o)=>{ const g=(o&&o.gain)||1;
                     impact({gain:0.5*g, tf:5200, tv:0.5, cf:1600, cf2:700, cd:0.04,
                             bf:340, bf2:150, bd:0.08, sf:110, sf2:60, sd:0.10,
                             tail:false}); },
    /* ══ v214 [사용자 지시] "사구 시 선수 몸에 맞는 타격 같은 느낌이 있었으면 좋겠음" ══
       배트 접촉(bat_hit)은 나무 공명(wood:true)과 고역 크랙이 살아 있다. 몸에 맞는 공은
       그 반대다 — **나무가 없고**, 고역이 죽고, 저역이 짧게 '퍽' 하고 끝난다.
       합성 파라미터만 바꾼다(음원 파일 추가 없음, offline-first).
         · wood:false  — 배트 크랙 제거
         · tf 1500/tv 0.35 — 고역 트랜지언트를 눌러 '딱' 이 아니라 '퍽' 으로
         · bf 210→70   — 몸통 저역을 낮고 짧게(bd 0.13)
         · tail:false  — 울림이 남지 않는다(살에 맞은 소리는 공명하지 않는다) */
    hbp:      (o)=>{ const g=(o&&o.gain)||1;
                     impact({wood:false, gain:0.95*g, tf:1500, tv:0.35,
                             cf:700, cf2:260, cd:0.045,
                             bf:210, bf2:70, bd:0.13,
                             sf:90, sf2:38, sd:0.16, td:0.12, tail:false}); },
    // 관중 — 상황별 규모
    crowd_swell:(o)=>{ crowd({gain:((o&&o.gain)||1)*0.55, dur:1.5}); },
    crowd_roar: (o)=>{ crowd({gain:((o&&o.gain)||1)*1.25, dur:1.9}); },

    /* ── v150: 상황별 효과음 ──
       야구 중계에서 소리가 바뀌는 지점은 '플레이'가 아니라 '국면'이다.
       볼넷·삼진·병살·득점·역전처럼 흐름이 꺾이는 순간마다 관중이 다르게 반응한다. */
    // 볼넷 — 심판 콜 뒤 관중이 웅성인다(환호도 야유도 아닌 어중간한 반응)
    walk:     (o)=>{ const g=(o&&o.gain)||1;
                     tone({type:'square', f0:523, f1:440, dur:0.16, vol:0.14*g});
                     crowd({gain:0.60*g, dur:0.9, delay:0.10}); },
    // 삼진 — 단호한 콜 + 환호
    strikeout:(o)=>{ const g=(o&&o.gain)||1;
                     impact({gain:0.55*g, tf:6000, tv:0.8, cf:1900, cf2:700, cd:0.05,
                             bf:480, bf2:190, bd:0.10, sf:140, sf2:70, sd:0.13, td:0.10});
                     [659,523].forEach((f,i)=> tone({type:'square', f0:f, dur:0.16, vol:0.11*g, delay:0.06+i*0.08}));
                     crowd({gain:0.55*g, dur:1.1, delay:0.14}); },
    // 병살 — 두 번의 아웃이 연달아. 임팩트를 겹쳐 '쾅-쾅'
    doubleplay:(o)=>{ const g=(o&&o.gain)||1;
                     impact({gain:0.6*g, cf:1700, bf:430, bd:0.09, sd:0.12, td:0.08});
                     impact({gain:0.75*g, delay:0.20, cf:1500, bf:400, bd:0.11, sd:0.15, td:0.12});
                     [523,659,784].forEach((f,i)=> brass({f0:f, dur:0.22, vol:0.09*g, delay:0.34+i*0.06}));
                     crowd({gain:0.70*g, dur:1.2, delay:0.30}); },
    // 삼중살 — 병살 위에 한 겹 더. 세 번의 아웃이 연달아 완성된다
    tripleplay:(o)=>{ const g=(o&&o.gain)||1;
                     impact({wood:false, gain:0.55*g, cf:1800, bf:440, bd:0.09, sd:0.12, td:0.08});
                     impact({wood:false, gain:0.68*g, delay:0.19, cf:1600, bf:410, bd:0.11, sd:0.15, td:0.11});
                     impact({wood:false, gain:0.92*g, delay:0.40, cf:1400, bf:380, bf2:110,
                             bd:0.24, sf:130, sf2:40, sd:0.34, td:0.30});
                     [523,659,784,1047,1319].forEach((f,i)=> brass({f0:f, dur:0.34, vol:0.11*g, delay:0.52+i*0.075}));
                     crowd({gain:1.25*g, dur:2.1, delay:0.44}); },
    // 야유 — 실책·볼넷 남발. 저역 웅성거림
    boo:      (o)=>{ const g=(o&&o.gain)||1;
                     noise({filter:'lowpass', f0:280, f1:620, q:0.5, dur:1.3, vol:0.42*g, atk:0.30});
                     tone({type:'sawtooth', f0:98, f1:82, dur:1.0, vol:0.14*g, atk:0.25}); },
    // 찬스·위기 — 긴장이 고조된다(관중이 조용해졌다 커짐)
    rally:    (o)=>{ const g=(o&&o.gain)||1;
                     crowd({gain:1.05*g, dur:2.0});
                     for(let i=0;i<9;i++) drumHit(0.055*i, 'clapish', 0.20*g*(0.4+i*0.09)); },
    // 이닝 종료 — 짧은 정리음
    inning_end:(o)=>{ const g=(o&&o.gain)||1;
                     [392,523].forEach((f,i)=> tone({type:'triangle', f0:f, dur:0.22, vol:0.16*g, delay:i*0.10}));
                     drum2('h', 0.16*g); },
    // 투수 교체 — 장내 방송 느낌의 차임
    pitcher_change:(o)=>{ const g=(o&&o.gain)||1;
                     [784,659,523,659].forEach((f,i)=> tone({type:'sine', f0:f, dur:0.36, vol:0.15*g, delay:i*0.14})); },
    // 역전 — 큰 함성 + 금관
    lead_change:(o)=>{ const g=(o&&o.gain)||1;
                     [523,659,784,1047].forEach((f,i)=> brass({f0:f, dur:0.32, vol:0.14*g, delay:i*0.08}));
                     crowd({gain:1.3*g, dur:1.6, delay:0.10}); },
    /* ── v154: 요청된 국면 강화 ── */
    // 풀카운트 — 3볼 2스트라이크. 숨을 죽이는 긴장
    fullcount:(o)=>{ const g=(o&&o.gain)||1;
                     tone({type:'sine', f0:196, f1:294, dur:0.55, vol:0.150*g, atk:0.08});
                     tone({type:'sine', f0:294, f1:392, dur:0.55, vol:0.110*g, atk:0.10, delay:0.05});
                     for(let i=0;i<5;i++) noise({filter:'bandpass', f0:1700, q:1.4, dur:0.05,
                                                 vol:0.11*g*(0.5+i*0.12), atk:0.003, delay:0.10*i});
                     crowd({gain:0.34*g, dur:1.3, delay:0.10}); },
    // 담장을 넘어간다 — 홈런 타구가 뻗는 동안
    homer_fly:(o)=>{ const g=(o&&o.gain)||1;
                     noise({filter:'bandpass', f0:900, f1:2600, q:0.7, dur:0.70, vol:0.22*g, atk:0.26});
                     tone({type:'sine', f0:262, f1:523, dur:0.70, vol:0.100*g, atk:0.26}); },
    // 벤치클리어링 경고 강화 — 사이렌 + 술렁임
    warn2:    (o)=>{ const g=(o&&o.gain)||1;
                     [0,0.30,0.60].forEach(d=>{
                       tone({type:'sawtooth', f0:520, f1:900, dur:0.26, vol:0.24*g, delay:d});
                       tone({type:'sawtooth', f0:524, f1:906, dur:0.26, vol:0.15*g, delay:d+0.012}); });
                     noise({filter:'lowpass', f0:300, f1:700, q:0.5, dur:1.5, vol:0.38*g, atk:0.35}); },
    // 도루 시도 강화 — 다급한 신호 + 관중 술렁임
    steal_go: (o)=>{ const g=(o&&o.gain)||1;
                     [1046,1318,1568].forEach((f,i)=> tone({type:'square', f0:f, dur:0.08, vol:0.24*g, delay:i*0.055}));
                     noise({filter:'bandpass', f0:2600, f1:900, q:1.1, dur:0.20, vol:0.26*g, atk:0.01, delay:0.02});
                     crowd({gain:0.40*g, dur:1.0, delay:0.08}); },
    // 끝내기 — 최대 반응
    walkoff:  (o)=>{ const g=(o&&o.gain)||1;
                     impact({gain:0.95*g, tf:8000, cf:3200, bf:500, bf2:120, bd:0.28,
                             sf:150, sf2:38, sd:0.40, td:0.38});
                     [523,659,784,1047,1319].forEach((f,i)=> brass({f0:f, dur:0.40, vol:0.11*g, delay:0.18+i*0.09}));
                     crowd({gain:1.4*g, dur:2.4, delay:0.16}); },
    // 글러브에 꽂히는 소리(내야 포구). 미트보다 둔탁하다.
    catch:    (o)=>{ const g=(o&&o.gain)||1;
                     impact({wood:false, gain:0.60*g, tf:5600, tv:0.6, cf:1500, cf2:520, cd:0.045,
                             bf:420, bf2:180, bd:0.09, sf:130, sf2:70, sd:0.11,
                             td:0.09}); },
    // 송구 릴리스 — 공이 손을 떠나는 바람 소리
    throw:    (o)=>{ const g=(o&&o.gain)||1;
                     noise({filter:'highpass', f0:4200, f1:1100, dur:0.11, vol:0.10*g, atk:0.015}); },
    // 아웃 판정 — 심판 콜에 해당하는 짧고 단호한 신호
    out:      (o)=>{ const g=(o&&o.gain)||1;
                     tone({type:'square', f0:392, f1:294, dur:0.15, vol:0.13*g});
                     noise({filter:'bandpass', f0:1200, f1:400, dur:0.11, vol:0.13*g, q:1.1});
                     tone({type:'sine', f0:110, f1:60, dur:0.14, vol:0.10*g}); },
    // 슬라이딩 — 흙이 쓸리는 긴 노이즈
    slide:    (o)=>{ const g=(o&&o.gain)||1;
                     noise({filter:'bandpass', f0:1500, f1:280, dur:0.34, vol:0.26*g, q:0.6, atk:0.008});
                     noise({filter:'lowpass', f0:600, f1:180, dur:0.26, vol:0.14*g, atk:0.02});
                     tone({type:'sine', f0:120, f1:55, dur:0.20, vol:0.08*g}); },
    // 주루 발소리
    base_step:(o)=>{ const g=(o&&o.gain)||1;
                     noise({f0:600, f1:180, dur:0.05, vol:0.10*g, q:1.6}); },
    // 득점 — 관중이 터진다
    run_score:(o)=>{ const g=(o&&o.gain)||1;
                     [784,988,1175].forEach((f,i)=> tone({type:'triangle', f0:f, dur:0.26, vol:0.10*g, delay:i*0.07}));
                     BANK.cheer(0.05); },
    // 도루 성공 / 실패
    steal_safe:(o)=>{ const g=(o&&o.gain)||1;
                     BANK.slide({gain:0.8*g});
                     [880,1175,1568].forEach((f,i)=> tone({type:'square', f0:f, dur:0.16, vol:0.23*g, delay:0.12+i*0.07}));
                     crowd({gain:0.75*g, dur:1.3, delay:0.16}); },
    steal_out: (o)=>{ const g=(o&&o.gain)||1;
                     BANK.slide({gain:0.7*g});
                     BANK.out({gain:0.9*g});
                     tone({type:'sawtooth', f0:392, f1:196, dur:0.26, vol:0.11*g, delay:0.10}); },
    // 투구 — 공을 던지는 바람 소리(고역 노이즈 하강) + 짧은 릴리스
    pitch:    ()=>{ noise({filter:'highpass', f0:5200, f1:1400, dur:0.12, vol:0.09, atk:0.02}); },
    // 미트에 꽂히는 강속구(스트라이크 판정용, 포구보다 날카롭다)
    strike:   ()=>{ noise({f0:1400, f1:400, dur:0.08, vol:0.22, q:1.6});
                    tone({type:'triangle', f0:220, f1:110, dur:0.07, vol:0.10}); },
    // 도루 시도 알림 — 다급한 2연음
    steal:    ()=>{ tone({type:'square', f0:1046, dur:0.07, vol:0.10});
                    tone({type:'square', f0:1318, dur:0.09, vol:0.10, delay:0.07});
                    noise({f0:2600, f1:900, dur:0.16, vol:0.10, q:1.1, delay:0.02}); },
    // 미니게임 — 시작 / 성공 / 실패
    mgStart:  ()=>{ [659,880].forEach((f,i)=> tone({type:'square', f0:f, dur:0.10, vol:0.09, delay:i*0.08})); },
    mgGood:   ()=>{ [880,1175,1568].forEach((f,i)=> tone({type:'square', f0:f, dur:0.12, vol:0.10, delay:i*0.06})); },
    mgBad:    ()=>{ tone({type:'sawtooth', f0:330, f1:160, dur:0.24, vol:0.11});
                    noise({f0:800, f1:200, dur:0.18, vol:0.10, q:0.9}); },
    // 벤치클리어링 경고 — 사이렌 2회
    warn:     ()=>{ [0,0.26].forEach(d=>{ tone({type:'sawtooth', f0:520, f1:880, dur:0.22, vol:0.10, delay:d});
                                          tone({type:'sawtooth', f0:524, f1:884, dur:0.22, vol:0.06, delay:d+0.01}); }); },
    // 난투 — 둔탁한 충돌 연타
    brawl:    ()=>{ for(let i=0;i<5;i++){
                      noise({f0:900-i*90, f1:200, dur:0.09, vol:0.20, q:1.2, delay:i*0.075});
                      tone({type:'triangle', f0:150-i*8, f1:70, dur:0.08, vol:0.12, delay:i*0.075}); }
                    BANK.cheer(0.15); }
  };

  // ── 햅틱 ──
  const HAPTIC = { tap:8, hit:18, homer:[24,40,24], win:[30,60,30], lose:40, rare:[18,30,18], error:[12,60,12],
                   tierdown:[20,40,20], steal:[10,30,10], warn:[30,50,30,50,30], brawl:[16,24,16,24,16,24],
                   mgGood:[14,20,14], mgBad:35,
                   bat_hit:16, out:12, slide:10, run_score:[20,30,20], steal_safe:[12,20,12],
                   strikeout:[14,22,14], doubleplay:[16,24,16,24], walkoff:[30,60,30,60,30],
                   lead_change:[20,40,20], fullcount:[10,40,10], steal_go:[10,16,10],
                   warn2:[30,50,30,50,30], tripleplay:[16,24,16,24,26,60] };
  function buzz(key){
    try{
      if(!settings().haptic) return;
      if(!navigator.vibrate) return;          // iOS 웹뷰는 미지원
      const p = HAPTIC[key];
      if(p) navigator.vibrate(p);
    }catch(e){}
  }

  function play(key, opt){
    try{
      const f = BANK[key];
      if(f) f(opt);
      buzz(key);
    }catch(e){}
  }

  // v148: 효과음을 오프라인으로 렌더해 파형을 돌려준다(품질 측정·회귀용).
  //   실시간 재생과 같은 코드 경로를 쓰되 컨텍스트만 갈아끼운다.
  async function renderOffline(key, opt, dur){
    const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
    if(!AC) return null;
    const SR = 44100, oc = new AC(1, Math.floor(SR*(dur||1.2)), SR);
    const sv = {ctx, master, noiseBuf, ready, unlocked};
    try{
      ctx = oc;
      // 실제 재생 경로와 같은 마스터 게인을 써야 측정값이 현실과 일치한다
      master = oc.createGain(); master.gain.value = 0.82; master.connect(oc.destination);
      noiseBuf = oc.createBuffer(1, SR, SR);
      const d = noiseBuf.getChannelData(0);
      for(let i=0;i<d.length;i++) d[i] = Math.random()*2-1;
      ready = true; unlocked = true;
      const f = BANK[key]; if(f) f(opt);
      const buf = await oc.startRendering();
      return Array.from(buf.getChannelData(0));
    }catch(e){ return null; }
    finally{ ctx=sv.ctx; master=sv.master; noiseBuf=sv.noiseBuf; ready=sv.ready; unlocked=sv.unlocked; }
  }

  return {
    unlock, play,
    _render: renderOffline,
    // 검증용 — 리미터를 거친 실제 SFX 출력을 분석 노드에 물린다
    _tap:(node)=>{ try{ ensure(); if(sfxLim){ sfxLim.connect(node); return true; } }catch(e){} return false; },
    _warm:()=>{ try{ return ensure(); }catch(e){ return false; } },
    _keys: ()=>Object.keys(BANK),
    // v133: BGM 모듈이 같은 AudioContext 를 공유한다.
    //   브라우저는 페이지당 AudioContext 개수를 제한하므로 새로 만들면 안 된다.
    ctx: ()=>{ ensure(); return ctx; },
    isUnlocked: ()=>unlocked && ready,
    isOn: ()=>settings().sound,
    setSound(v){ settings().sound = !!v; if(v){ unlock(); play('toggle'); } },
    setHaptic(v){ settings().haptic = !!v; if(v) buzz('tap'); },
    hapticOn: ()=>settings().haptic,
    supported: ()=>!!(window.AudioContext || window.webkitAudioContext),
    hapticSupported: ()=>!!navigator.vibrate
  };
})();

// v137: 자동재생 정책 대응 강화
//  ① 로드 직후 한 번 열어 본다. 웹뷰 설정에 따라 제스처 없이도 열리는 경우가 있다.
//  ② 열리지 않으면 첫 제스처를 기다린다.
//  ③ **오프닝은 srcdoc iframe 안에서 재생**된다. iframe 안을 눌러도 부모의 오디오가 열리도록
//     iframe 문서에도 같은 리스너를 건다(같은 출처라 접근 가능).
(function(){
  const tryUnlock = ()=>{ try{ SFX.unlock(); }catch(e){} };
  ['pointerdown','keydown','touchstart','click'].forEach(ev=>{
    window.addEventListener(ev, tryUnlock, {once:false, passive:true, capture:true});
  });
  // iframe(오프닝) 내부 입력도 부모로 연결
  function bindFrames(){
    try{
      document.querySelectorAll('iframe').forEach(f=>{
        if(f.__sfxBound) return;
        const d = f.contentDocument;
        if(!d) return;
        ['pointerdown','touchstart','click','keydown'].forEach(ev=>
          d.addEventListener(ev, tryUnlock, {passive:true, capture:true}));
        f.__sfxBound = true;
      });
    }catch(e){ /* 교차 출처면 접근 불가 — 무시 */ }
  }
  const boot = ()=>{
    tryUnlock();
    bindFrames();
    // iframe 은 늦게 로드될 수 있어 잠깐 재시도한다
    let n=0; const iv=setInterval(()=>{ bindFrames(); if(++n>20) clearInterval(iv); }, 250);
  };
  if(document.readyState==='complete' || document.readyState==='interactive') setTimeout(boot,0);
  else window.addEventListener('DOMContentLoaded', boot);
})();

// 전역 탭 사운드 — 버튼을 일일이 고치지 않고 위임으로 처리한다.
//  경기 캔버스처럼 소리가 어울리지 않는 곳은 제외한다.
document.addEventListener('pointerdown', (e)=>{
  try{
    const el = e.target && e.target.closest && e.target.closest('button,.pt-btn,.tchip,.tcard,.shop-card,.card[onclick],.dslot,.deck-tab,.tr-card');
    if(!el || el.disabled) return;
    if(el.closest('#s-game')) return;                 // 경기 화면은 전용 사운드가 따로 있다
    SFX.play(el.classList.contains('back-b') ? 'back' : 'tap');
  }catch(err){}
}, {passive:true, capture:true});

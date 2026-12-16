/* ══════════════════════════════════════════════════════════════
   09-bgm.js — BGM 엔진 v2 (v136)

   v135 까지의 문제: 4마디 단일 루프 · 2성부 · 금관은 스탭만 · 필인/다이내믹 없음.
   → 전면 재작성.

   ── 설계 ──
   1) 구조: 16마디(A · A′ · B · A″). 섹션마다 변주가 걸린다. 4마디마다 드럼 필인.
   2) 성부 4개: 금관 리드 / 대선율 / 화음 패드 / 베이스 (+드럼).
      **금관이 주선율을 분다.** 스탭은 강조 지점에만 쓴다.
   3) 작곡 방식: 모티프 전개. 트랙마다 모티프 하나를 정의하고
      엔진이 코드 진행에 맞춰 이조·전위·장식·화성 부가를 수행한다.
      (64스텝 배열을 트랙마다 손으로 쓰면 데이터만 커지고 음악적 일관성이 떨어진다)
   4) 음색: PeriodicWave 로 악기 배음을 직접 정의(트럼펫/스트링/리드) + FM 금관 레이어.
      ConvolverNode 합성 리버브와 성부별 스테레오 배치로 공간을 만든다.
      샘플 파일이 없으므로 '32비트 세대 샘플 음원'과 동일할 수는 없다.
      합성으로 도달 가능한 상한(배음 설계 · 공간계 · 섹션 디튠)까지 올린 것이다.
   5) 추가 에셋 0KB.
   ══════════════════════════════════════════════════════════════ */

const BGM = (function(){
  const TICK = 25, LOOKAHEAD = 0.14;
  let ctx=null, dry=null, wet=null, conv=null, lim=null, hpf=null, ready=false;
  let timer=null, playing=false, curKey=null, step=0, nextTime=0, fileMode=false, fileEl=null;
  let held=false;   // v157: 게이트 전환 중 어떤 트랙도 시작되지 않게 잠근다
  // v139: 트랙마다 전용 버스를 두고 교차 페이드한다.
  //   이전에는 모든 트랙이 같은 dry/wet 에 직결돼 있어, 트랙을 바꿔도
  //   이전 트랙의 예약된 음이 그대로 울리고 새 트랙이 겹쳐 '뚝 끊기고 덧붙는' 느낌이었다.
  let bus=null;

  function settings(){
    try{
      if(!G.player.settings) G.player.settings = {};
      const s=G.player.settings;
      if(typeof s.bgm !== 'boolean') s.bgm = true;
      return s;
    }catch(e){ return {bgm:false}; }
  }
  const on = ()=>settings().bgm;
  const hz = m => 440 * Math.pow(2, (m-69)/12);

  /* ── 스케일 · 코드 ── */
  const MAJ=[0,2,4,5,7,9,11], MIN=[0,2,3,5,7,8,10];
  const QUAL={ maj:[0,4,7], min:[0,3,7], dom7:[0,4,7,10], min7:[0,3,7,10],
               maj7:[0,4,7,11], sus4:[0,5,7], dim:[0,3,6] };
  function scaleNote(key, mode, deg){
    const sc = mode==='min'?MIN:MAJ;
    const oct = Math.floor(deg/7), d = ((deg%7)+7)%7;
    return key + sc[d] + oct*12;
  }
  function chordTones(ch){ return QUAL[ch.t].map(i=>ch.r+i); }
  /* v150: 패드 보이싱.
     기존에는 3화음을 **선율과 같은 옥타브**에 그대로 깔았다.
     선율이 코드톤이 아닌 스케일음을 지날 때(특히 B섹션의 반전 선율)
     3음과 반음으로 부딪혀 '화음이 안 맞는' 소리가 났다.
     스포츠 트랙(stab)은 **3음을 빼고 근음+5도+옥타브**로 쌓는다.
     장·단조를 규정하지 않으므로 어떤 선율음과도 부딪히지 않는다(파워코드 원리).
     발라드 계열은 화성감이 필요하므로 3화음을 유지하되 한 옥타브 내린다. */
  function padVoicing(ch, tr){
    const t = chordTones(ch);
    if(tr && tr.stab){
      const root=t[0], fifth=t[2]!=null?t[2]:root+7;
      return [root-12, fifth-12, root];      // 근음+5도+옥타브, 선율 아래로
    }
    return t.map(n=>n-12);                   // 3화음을 한 옥타브 아래로
  }
  function snap(n, ch){
    const tones = chordTones(ch);
    let best=n, bd=99;
    for(let o=-24;o<=24;o+=12) tones.forEach(t=>{
      const c=t+o, d=Math.abs(c-n); if(d<bd){bd=d;best=c;}
    });
    return bd<=2 ? best : n;
  }

  /* ── 음색(PeriodicWave) 배음 설계 ──
     trumpet: 고차 배음까지 살아 밝다 / strings: 톱니 근사 / reed: 홀수 배음 강조 */
  const SPEC = {
    trumpet:[0, 1.00, 0.72, 0.58, 0.46, 0.36, 0.27, 0.20, 0.14, 0.10, 0.07, 0.05],
    strings:[0, 1.00, 0.50, 0.34, 0.25, 0.20, 0.16, 0.13, 0.11, 0.09, 0.075, 0.06, 0.05],
    reed:   [0, 1.00, 0.10, 0.62, 0.08, 0.40, 0.06, 0.26, 0.05, 0.16]
  };
  const WAVES = {};
  function wave(name){
    if(WAVES[name]) return WAVES[name];
    const h = SPEC[name]; const re=new Float32Array(h.length), im=new Float32Array(h.length);
    for(let i=0;i<h.length;i++) im[i]=h[i];
    WAVES[name] = ctx.createPeriodicWave(re, im, {disableNormalization:false});
    return WAVES[name];
  }

  function ensure(){
    if(ready) return true;
    try{
      if(typeof SFX==='undefined' || !SFX.ctx) return false;
      ctx = SFX.ctx(); if(!ctx) return false;
      dry = ctx.createGain(); dry.gain.value = 1;
      wet = ctx.createGain(); wet.gain.value = 1;
      const len = Math.floor(ctx.sampleRate*1.6);
      const ir = ctx.createBuffer(2, len, ctx.sampleRate);
      for(let c=0;c<2;c++){
        const d = ir.getChannelData(c);
        for(let i=0;i<len;i++){
          const t = i/len;
          d[i] = (Math.random()*2-1) * Math.pow(1-t, 2.6) * (i<ctx.sampleRate*0.012 ? 0.35 : 1);
        }
      }
      conv = ctx.createConvolver(); conv.buffer = ir;
      conv.connect(wet);
      /* v151: 리미터.
         절정에서 임팩트·화음·심벌·팀파니가 동시에 터지면 합이 1.0 을 넘어 파형이 잘린다.
         실측 피크가 **1.747** 이었다 — 소리가 '찢어지는' 원인이 이것이다.
         출력 직전에 컴프레서를 리미터로 걸어 넘치는 부분만 눌러 준다.
         threshold -6dB / ratio 20 / attack 3ms — 순간 피크만 잡고 음색은 건드리지 않는다. */
      lim = ctx.createDynamicsCompressor();
      /* v155 [수정] 리미터가 왜곡의 원인이었다.
         attack 3ms 는 저역 한 주기(98Hz = 10.2ms)보다 짧다.
         파형 한 주기 **안에서** 게인이 변하면 파형 자체가 찌그러진다 = 하모닉 왜곡.
         오프라인 렌더 분석에서 4008~4014ms 에 −0.502 → +0.402 같은
         0.9 크기의 부호 반전 점프가 집중돼 있었다.
         → attack 을 저역 두 주기(24ms)보다 길게, ratio 를 낮추고 knee 를 넓혀
           '눌러서 막는' 리미터가 아니라 '완만히 받아 주는' 컴프레서로 바꾼다. */
      lim.threshold.setValueAtTime(-3, ctx.currentTime);
      lim.knee.setValueAtTime(14, ctx.currentTime);
      lim.ratio.setValueAtTime(5, ctx.currentTime);
      lim.attack.setValueAtTime(0.026, ctx.currentTime);
      lim.release.setValueAtTime(0.32, ctx.currentTime);
      /* v154: 40Hz 이하는 어떤 폰 스피커도 못 낸다. 남겨 두면 왜곡만 만든다. */
      hpf = ctx.createBiquadFilter();
      hpf.type='highpass'; hpf.frequency.setValueAtTime(48, ctx.currentTime); hpf.Q.setValueAtTime(0.7, ctx.currentTime);
      hpf.connect(ctx.destination);
      lim.connect(hpf);
      dry.connect(lim); wet.connect(lim);
      ready = true; return true;
    }catch(e){ return false; }
  }

  /* ── 보이스 ── */
  // 현재 트랙 버스 생성 — dry 로 직결 + 리버브 센드
  function newBus(wetAmt){
    const g = ctx.createGain(); g.gain.value = 0.0001;
    const sd = ctx.createGain(); sd.gain.value = (wetAmt||0.24);
    g.connect(dry); g.connect(sd); sd.connect(conv);
    return {g, sd};
  }
  function fadeBus(b, to, sec){
    try{
      const t=ctx.currentTime;
      b.g.gain.cancelScheduledValues(t);
      b.g.gain.setValueAtTime(Math.max(0.0001, b.g.gain.value), t);
      b.g.gain.linearRampToValueAtTime(Math.max(0.0001,to), t+sec);
    }catch(e){}
  }
  function retireBus(b, sec){
    if(!b) return;
    fadeBus(b, 0.0001, sec);
    setTimeout(()=>{ try{ b.g.disconnect(); b.sd.disconnect(); }catch(e){} }, (sec+0.6)*1000);
  }
  function busFor(pan, send){
    const g = ctx.createGain();
    const target = bus ? bus.g : dry;
    let p = null;
    try{ if(ctx.createStereoPanner){ p = ctx.createStereoPanner(); p.pan.value = pan||0; } }catch(e){ p=null; }
    if(p){ g.connect(p); p.connect(target); }
    else { g.connect(target); }
    return g;
  }

  function brass(t, midi, dur, vol, pan){
    if(midi==null) return;
    try{
      const f = hz(midi);
      const out = busFor(pan, true);
      // v141: ADSR 의 S(서스테인) 구간을 명시한다.
      //   기존엔 어택 후 dur 까지 계속 감쇠해, 긴 음이 중간에 사라지고
      //   음과 음 사이가 비어 '단음이 툭툭 끊기는' 인상을 줬다.
      const rel = Math.min(0.14, dur*0.28);
      out.gain.setValueAtTime(0.0001, t);
      out.gain.exponentialRampToValueAtTime(vol, t+0.028);          // A
      out.gain.exponentialRampToValueAtTime(vol*0.82, t+0.13);      // D
      out.gain.setValueAtTime(vol*0.82, Math.max(t+0.14, t+dur-rel));// S — 유지
      out.gain.exponentialRampToValueAtTime(0.0001, t+dur);         // R

      const lp = ctx.createBiquadFilter();
      lp.type='lowpass'; lp.Q.value=0.8;
      lp.frequency.setValueAtTime(760, t);
      lp.frequency.exponentialRampToValueAtTime(4600, t+0.05);
      lp.frequency.exponentialRampToValueAtTime(2300, t+Math.min(dur*0.5,0.42));
      lp.frequency.setValueAtTime(2300, Math.max(t+0.45, t+dur-0.1));
      lp.connect(out);

      const lfo=ctx.createOscillator(), lfoG=ctx.createGain();
      lfo.type='sine'; lfo.frequency.setValueAtTime(5.3, t);
      lfoG.gain.setValueAtTime(0.0001, t);
      lfoG.gain.exponentialRampToValueAtTime(f*0.005, t+Math.min(dur*0.6,0.4));
      lfo.connect(lfoG);

      [0,+6].forEach((cents,i)=>{
        const car=ctx.createOscillator(), mod=ctx.createOscillator(), mg=ctx.createGain(), cg=ctx.createGain();
        car.type='sine'; mod.type='sine';
        car.frequency.setValueAtTime(f,t); car.detune.setValueAtTime(cents,t);
        mod.frequency.setValueAtTime(f,t);
        mg.gain.setValueAtTime(f*0.4,t);
        mg.gain.exponentialRampToValueAtTime(f*5.4, t+0.032);
        mg.gain.exponentialRampToValueAtTime(f*1.2,  t+Math.min(dur,0.42));
        mod.connect(mg); mg.connect(car.frequency); lfoG.connect(car.frequency);
        cg.gain.value = i? 0.30 : 0.60;
        car.connect(cg); cg.connect(lp);
        car.start(t); mod.start(t); car.stop(t+dur+0.05); mod.stop(t+dur+0.05);
      });
      const pw=ctx.createOscillator(), pg=ctx.createGain();
      pw.setPeriodicWave(wave('trumpet')); pw.frequency.setValueAtTime(f,t);
      pw.detune.setValueAtTime(-4,t);
      pg.gain.setValueAtTime(0.0001,t);
      pg.gain.exponentialRampToValueAtTime(0.34, t+0.035);
      pg.gain.exponentialRampToValueAtTime(0.0001, t+dur);
      lfoG.connect(pw.frequency);
      pw.connect(pg); pg.connect(lp);
      pw.start(t); pw.stop(t+dur+0.05);
      lfo.start(t); lfo.stop(t+dur+0.05);
    }catch(e){}
  }

  function voice(t, midi, dur, kind, vol, pan, send){
    if(midi==null) return;
    try{
      const f=hz(midi);
      const out=busFor(pan, send!==false);
      const atk = kind==='pad' ? 0.12 : (kind==='bass' ? 0.006 : 0.014);
      const rel = kind==='bass' ? Math.min(0.10,dur*0.4) : Math.min(0.12, dur*0.3);
      out.gain.setValueAtTime(0.0001,t);
      out.gain.exponentialRampToValueAtTime(vol, t+atk);
      if(kind!=='bass'){                       // 지속 악기는 서스테인을 유지한다
        out.gain.exponentialRampToValueAtTime(vol*0.85, t+Math.min(0.2, dur*0.3));
        out.gain.setValueAtTime(vol*0.85, Math.max(t+0.21, t+dur-rel));
      }
      out.gain.exponentialRampToValueAtTime(0.0001, t+dur);

      const lp=ctx.createBiquadFilter(); lp.type='lowpass';
      lp.frequency.value = kind==='bass' ? 900 : (kind==='pad' ? 2600 : 3400);
      lp.Q.value=0.6; lp.connect(out);

      const n = kind==='pad' ? 2 : 1;
      for(let i=0;i<n;i++){
        const o=ctx.createOscillator(), g=ctx.createGain();
        if(kind==='bass'){ o.type='triangle'; }
        else if(kind==='pad'){ o.setPeriodicWave(wave('strings')); }
        else { o.setPeriodicWave(wave('reed')); }
        o.frequency.setValueAtTime(f,t);
        o.detune.setValueAtTime(i? 7 : -3, t);
        g.gain.value = n>1 ? 0.5 : 1;
        o.connect(g); g.connect(lp);
        o.start(t); o.stop(t+dur+0.03);
      }
      if(kind==='bass'){
        const s=ctx.createOscillator(), sg=ctx.createGain();
        s.type='sine'; s.frequency.setValueAtTime(f/2,t);
        sg.gain.value=0.45; s.connect(sg); sg.connect(lp);
        s.start(t); s.stop(t+dur+0.03);
      }
    }catch(e){}
  }

  let noiseBuf=null;
  /* v149: 스포츠 경기장 타악기.
     응원가의 리듬감은 킥·스네어가 아니라 **박수와 발구르기**에서 나온다.
       clap  — 여러 사람이 동시에 치는 박수(짧은 노이즈를 미세하게 흩뿌린다)
       stomp — 관중석 발구르기(저역 임팩트)
     둘 다 소리 하나가 아니라 '군중'이어야 하므로 3~5겹을 1~9ms 어긋나게 겹친다. */
  function clap(t, vol){
    try{
      if(!noiseBuf){
        noiseBuf = ctx.createBuffer(1, Math.floor(ctx.sampleRate*0.5), ctx.sampleRate);
        const d=noiseBuf.getChannelData(0);
        for(let i=0;i<d.length;i++) d[i]=Math.random()*2-1;
      }
      const out=busFor(0.05, true);
      for(let i=0;i<4;i++){
        const src=ctx.createBufferSource(); src.buffer=noiseBuf;
        const bp=ctx.createBiquadFilter(); bp.type='bandpass';
        bp.frequency.value=1500+Math.random()*900; bp.Q.value=1.2;
        const g=ctx.createGain();
        const dt=i*0.0035+Math.random()*0.003;      // 군중이 살짝 어긋나는 느낌
        g.gain.setValueAtTime(0.0001, t+dt); g.gain.linearRampToValueAtTime(vol*(i?0.5:1.0), t+dt+0.0012);
        g.gain.exponentialRampToValueAtTime(0.0001, t+dt+0.075);
        src.connect(bp); bp.connect(g); g.connect(out);
        src.start(t+dt); src.stop(t+dt+0.1);
      }
    }catch(e){}
  }
  function stomp(t, vol){
    try{
      const out=busFor(0, true);
      const o=ctx.createOscillator(), g=ctx.createGain();
      o.type='sine'; o.frequency.setValueAtTime(95,t);
      o.frequency.exponentialRampToValueAtTime(38, t+0.10);
      g.gain.setValueAtTime(0.0001,t); g.gain.linearRampToValueAtTime(vol*1.9,t+0.0015);
      g.gain.exponentialRampToValueAtTime(0.0001,t+0.16);
      o.connect(g); g.connect(out); o.start(t); o.stop(t+0.18);
      if(noiseBuf){
        const src=ctx.createBufferSource(); src.buffer=noiseBuf;
        const lp=ctx.createBiquadFilter(); lp.type='lowpass'; lp.frequency.value=420;
        const ng=ctx.createGain();
        ng.gain.setValueAtTime(vol*0.7,t); ng.gain.exponentialRampToValueAtTime(0.0001,t+0.09);
        src.connect(lp); lp.connect(ng); ng.connect(out);
        src.start(t); src.stop(t+0.12);
      }
    }catch(e){}
  }
  function drum(t, kind, vol){
    try{
      if(!noiseBuf){
        noiseBuf = ctx.createBuffer(1, Math.floor(ctx.sampleRate*0.5), ctx.sampleRate);
        const d=noiseBuf.getChannelData(0);
        for(let i=0;i<d.length;i++) d[i]=Math.random()*2-1;
      }
      const out=busFor(0, kind==='s'||kind==='c');
      if(kind==='p'){ clap(t, vol*1.15); return; }      // 박수
      if(kind==='m'){ stomp(t, vol*1.0); return; }       // 발구르기
      if(kind==='k'){
        const o=ctx.createOscillator(), g=ctx.createGain();
        o.type='sine'; o.frequency.setValueAtTime(160,t);
        o.frequency.exponentialRampToValueAtTime(44, t+0.11);
        g.gain.setValueAtTime(0.0001,t); g.gain.linearRampToValueAtTime(vol*2.4, t+0.0015);
        g.gain.exponentialRampToValueAtTime(0.0001,t+0.13);
        o.connect(g); g.connect(out); o.start(t); o.stop(t+0.15); return;
      }
      const src=ctx.createBufferSource(); src.buffer=noiseBuf;
      const f=ctx.createBiquadFilter(), g=ctx.createGain();
      if(kind==='s'){ f.type='bandpass'; f.frequency.value=1900; f.Q.value=0.9;
                      g.gain.setValueAtTime(0.0001,t); g.gain.linearRampToValueAtTime(vol*1.6,t+0.0015);
                      g.gain.exponentialRampToValueAtTime(0.0001,t+0.10); }
      else if(kind==='t'){ f.type='bandpass'; f.frequency.value=420; f.Q.value=1.4;
                      g.gain.setValueAtTime(0.0001,t); g.gain.linearRampToValueAtTime(vol*1.5,t+0.0015);
                      g.gain.exponentialRampToValueAtTime(0.0001,t+0.13); }
      else if(kind==='c'){ f.type='highpass'; f.frequency.value=5200;
                      g.gain.setValueAtTime(0.0001,t); g.gain.linearRampToValueAtTime(vol*1.1,t+0.003);
                      g.gain.exponentialRampToValueAtTime(0.0001,t+0.55); }
      else { f.type='highpass'; f.frequency.value=7200;
             g.gain.setValueAtTime(0.0001,t); g.gain.linearRampToValueAtTime(vol*0.5,t+0.0012);
             g.gain.exponentialRampToValueAtTime(0.0001,t+0.035); }
      src.connect(f); f.connect(g); g.connect(out);
      src.start(t); src.stop(t+0.6);
    }catch(e){}
  }

  /* ── 리듬 템플릿 (16스텝) ── */
  /* v149: 리듬 템플릿.
     k=킥 s=스네어 h=하이햇 t=탐 c=심벌 **p=박수 m=발구르기**
     스포츠 트랙은 16분 하이햇 위에 당김 킥과 박수 백비트를 얹는다. */
  const DRUM = {
    ballad : 'k---h---s---h---',
    basic  : 'k-h-s-h-k-h-s-h-',
    drive  : 'k-hhs-h-k-hhs-hh',
    march  : 'k-k-s---k-k-s---',
    sparse : 'k-------s-------',
    // ── 스포츠 계열 ──
    sports : 'khhps-hhkhhps-hh',   // 16분 하이햇 + 박수 백비트 + 당김 킥
    stadium: 'mhhps-hhmhhpshhp',   // 발구르기 + 박수 (응원가 골격)
    anthem : 'm-hpk-hps-hpk-hp',   // 웅장한 행진 + 박수
    chant  : 'm--pm--pm--pm-pp',   // 관중 콜 (쿵-쿵-짝)
    fillA  : 'k-h-s-h-k-h-tttt',
    fillB  : 'k-h-s-h-ttttttcc',
    fillC  : 's-s-t-t-tttt--c-',
    fillS  : 'k-hps-hpttttppcc',   // 스포츠 필인
    fillM  : 'm-hpm-hpttttmmcc'
  };
  const BASSR = {
    whole  : [0,null,null,null,null,null,null,null,null,null,null,null,null,null,null,null],
    half   : [0,null,null,null,null,null,null,null,2,null,null,null,null,null,null,null],
    quarter: [0,null,null,null,2,null,null,null,0,null,null,null,4,null,null,null],
    eighth : [0,null,2,null,0,null,4,null,0,null,2,null,4,null,2,null],
    walk   : [0,null,1,null,2,null,3,null,4,null,3,null,2,null,1,null]
  };

  /* ══════ 큐 기반 스코어 (v140) ══════
     오프닝·카드뽑기는 '곡'이 아니라 **연출에 붙는 스코어**다.
     마디/BPM 격자에 억지로 맞추면 큐와 어긋나므로, 연출의 실제 시각(ms)에
     직접 이벤트를 배치한다. 각 시각은 연출 코드에서 실측한 값이다.

     ── 오프닝 실측 큐 ──
       0ms    스테이지 등장 · 선수 클로즈업
       640ms  카드 스윕
       1400ms 카드 플립
       3380 / 3580 / 3780 / 3980ms  조명 4개 점등(200ms 간격)
       4730ms 타이틀(로고) 등장
     ── 카드뽑기 프리FX 실측 큐 ──
       0ms    카드 등장(gpRise)
       980ms  버스트(gpBurst)
       1460 / 1540 / 1620ms  링 3개 확산(gpRing)
       2150ms 종료 → 결과 화면                                        */
  const CUE = {
    opening: {
      endAt: 5830, next: 'title', wet: 0.34,
      /* v142: 절대 시각에 음을 흩어 놓아 박자감이 없던 것을 그리드로 정렬했다.
         조명 4개가 정확히 200ms 간격이므로 이를 8분음표로 삼는다(BPM 150).
         조명1(3380ms)에서 역산하면 **580ms 부터 200ms 그리드**가 떨어진다.
         카드 플립(1400)은 그리드 1380 과 20ms 차이 — 사실상 일치.
         타이틀(4730)만 그리드 밖이라 그 시각에 직접 총주를 찍는다. */
      ev: [
        // ① 0~580ms — 고개를 든다. 저역 팀파니만. 선율 없음.
        {t:0,    k:'pad',  n:48, d:5.4, v:0.050},   // C2 → C3: 폰에서 재생 가능한 대역
        {t:0,    k:'tom',  n:43, v:0.40},
        {t:200,  k:'tom',  n:43, v:0.18},
        {t:380,  k:'tom',  n:45, v:0.30},
        // v153: 기존 {t:480, roll d:0.10} 은 4타가 25ms 간격 = 40Hz 반복 버즈였다.
        //   짧은 롤은 롤로 들리지 않는다. 저역 팀파니 한 방으로 대체한다.
        {t:470,  k:'tom',  n:43, v:0.22},
        // ② 580ms — 카드 스윕. 선율 진입(8분 그리드).
        {t:580,  k:'note', n:60, d:0.40, v:0.135}, {t:580, k:'bass', n:36, d:0.45, v:0.082},
        {t:580,  k:'hat',  v:0.05}, {t:580, k:'pad', n:48, d:2.6, v:0.032},
        {t:980,  k:'note', n:64, d:0.20, v:0.120}, {t:980,  k:'hat', v:0.04},
        {t:1180, k:'note', n:67, d:0.20, v:0.122},
        {t:1380, k:'note', n:72, d:0.40, v:0.140},
        {t:1380, k:'tom',  n:36, v:0.26}, {t:1380, k:'bass', n:36, d:0.4, v:0.072},
        {t:1780, k:'note', n:71, d:0.20, v:0.116}, {t:1780, k:'hat', v:0.04},
        {t:1980, k:'note', n:69, d:0.20, v:0.116},
        {t:2180, k:'note', n:67, d:0.40, v:0.120}, {t:2180, k:'bass', n:41, d:0.45, v:0.070},
        {t:2580, k:'note', n:65, d:0.20, v:0.118}, {t:2580, k:'hat', v:0.04},
        {t:2780, k:'note', n:67, d:0.20, v:0.122},
        {t:2980, k:'note', n:69, d:0.20, v:0.126}, {t:2980, k:'bass', n:43, d:0.45, v:0.072},
        {t:2980, k:'pad',  n:53, d:1.0, v:0.034},
        {t:3180, k:'note', n:71, d:0.20, v:0.132},
        // ③ 조명 4개 — **선율이 아니라 저역 타악기**. 음정을 조금씩 올려 압박을 만든다.
        {t:3380, k:'tom',  n:36, v:0.391}, {t:3380, k:'hat', v:0.0425},
        {t:3580, k:'tom',  n:38, v:0.442}, {t:3580, k:'hat', v:0.0425},
        {t:3780, k:'tom',  n:40, v:0.493}, {t:3780, k:'hat', v:0.051},
        {t:3980, k:'tom',  n:43, v:0.476}, {t:3980, k:'cym', v:0.3825},
        {t:3980, k:'bass', n:43, d:0.7,  v:0.0646},
        // ④ 3980~4730 — 크레셴도. 저역 트레몰로가 절정까지 밀어 올린다.
        {t:4080, k:'trem', n:43, d:0.64, v:0.289, rate:15},   // 조명 직후부터 끊기지 않게
        {t:4080, k:'pad',  n:43, d:0.70, v:0.0374},
        {t:4380, k:'tom',  n:43, v:0.442},
           // 마지막 가속
        {t:4400, k:'roll', d:0.52, v:0.20},   // v156: 짧은 롤 2개 → 긴 스웰 1개   // 착지(4960)까지 끊기지 않게
        // ⑤ 타이틀 착지 — v147 에서 4730 → 4960ms 로 교정했다.
        //    #logo 애니메이션은 4730ms 에 '시작'해 230ms 뒤 4960ms 에 끝난다(실측).
        //    시각적으로 '쿵' 하고 안착하는 순간이 4960ms 이므로 총주를 그쪽에 맞춘다.
        //    4730ms 에는 도약감만 남기는 짧은 라이저를 둔다.
        {t:4700, k:'riser', d:0.22, v:0.1105},
        {t:4960, k:'impact', v:0.3016},
        {t:4960, k:'chord', n:[72,76,79,84], d:1.6, v:0.06844},
        {t:4960, k:'cym',  v:0.464},
        {t:4960, k:'tom',  n:36, v:0.3364},
        {t:4960, k:'bass', n:36, d:1.4, v:0.05104},
        {t:5210, k:'bell', n:88, d:1.4, v:0.0319},
        {t:5420, k:'pad',  n:60, d:1.2, v:0.0261},

        /* ══ v151 보강(권장안 A+B+C+D) — 3안 비교 후 채택 ══
           측정 결과 이 안만 도입→선율→전개→조명→크레셴도→절정이 **단조 상승**했다.
           최대안의 심장박동 펄스는 도입을 키워 곡선을 꺾어 제외했고,
           여운 벨만 가져왔다. */

        // A. 고역 — 셰이커를 8분으로 깔아 리듬과 반짝임을 만든다(좁은 대역이라 거칠지 않다)
        {t:580,  k:'shk', v:0.075}, {t:780,  k:'shk', v:0.052},
        {t:980,  k:'shk', v:0.068}, {t:1180, k:'shk', v:0.052},
        {t:1380, k:'shk', v:0.075}, {t:1580, k:'shk', v:0.052},
        {t:1780, k:'shk', v:0.068}, {t:1980, k:'shk', v:0.052},
        {t:2180, k:'shk', v:0.075}, {t:2380, k:'shk', v:0.052},
        {t:2580, k:'shk', v:0.068}, {t:2780, k:'shk', v:0.052},
        {t:2980, k:'shk', v:0.075}, {t:3180, k:'shk', v:0.060},
        // 벨 아르페지오 — 선율 1옥타브 위
        /* v152: 아르페지오를 5회 → 2회로 줄였다.
           수시로 흩뿌리면 선율을 가려 조잡해진다. **의미 있는 두 지점**에만 남긴다.
             · 1440ms 카드 플립 — 카드가 뒤집히는 순간의 반짝임
             · 5010ms 타이틀 착지 직후 — 절정의 여운 */
        {t:1440, k:'arp', n:[91,88,84],  step:0.09, d:0.55, v:0.030},
        {t:5010, k:'arp', n:[96,100,103],step:0.07, d:0.90, v:0.02204},
        // 크레셴도 심벌 스웰
        {t:4100, k:'swell', d:0.82, v:0.06375},

        // B. 성부 — 스트링이 화성 진행을 들리게 한다
        {t:580,  k:'str', n:[48,55,60], d:1.60, v:0.030, pan:-0.34},
        {t:2180, k:'str', n:[45,52,57], d:1.60, v:0.030, pan:-0.34},
        {t:4980, k:'str', n:[48,60,67], d:1.40, v:0.0232, pan:-0.26},
        // 선율 아래 3도 병행 대선율
        {t:980,  k:'harm', n:60, d:0.22, v:0.042}, {t:1180, k:'harm', n:64, d:0.22, v:0.044},
        {t:1380, k:'harm', n:67, d:0.40, v:0.050}, {t:1780, k:'harm', n:67, d:0.20, v:0.040},
        {t:1980, k:'harm', n:65, d:0.20, v:0.040}, {t:2180, k:'harm', n:64, d:0.40, v:0.044},
        {t:2580, k:'harm', n:60, d:0.20, v:0.040}, {t:2780, k:'harm', n:62, d:0.20, v:0.042},
        {t:2980, k:'harm', n:64, d:0.20, v:0.044}, {t:3180, k:'harm', n:67, d:0.24, v:0.048},

        // C. 조명 구간 — 타악기는 그대로 두고 **바닥 화성**만 깐다.
        //    화음이 한 단계씩 올라가 긴장이 쌓인다 (C → Dm → Em → G)
        {t:3380, k:'str', n:[48,55,60], d:0.62, v:0.0306, pan:-0.30},
        {t:3580, k:'str', n:[50,57,62], d:0.62, v:0.0323, pan:-0.30},
        {t:3780, k:'str', n:[52,59,64], d:0.62, v:0.034, pan:-0.30},
        {t:3980, k:'str', n:[55,62,67], d:1.00, v:0.0374, pan:-0.30},
        // 크레셴도 금관 페달톤 — 공백을 없앤다
        {t:4180, k:'harm', n:72, d:0.68, v:0.0442, pan:0.24},
        {t:4560, k:'harm', n:74, d:0.36, v:0.0476, pan:0.24},

        // F(부분). 절정 뒤 잔향 긴 벨로 마무리
        {t:5420, k:'bell', n:84, d:1.6, v:0.02204},
        {t:5560, k:'bell', n:91, d:1.5, v:0.0174}
      ]
    },
    gachaPre: {
      endAt: 2200, next: 'lobby', wet: 0.32,
      /* v142: 기대감을 쌓다가 버스트(980ms)에서 '빵' 터지게.
         빌드업은 저역 트레몰로 + 상승 노이즈로 하고 선율은 넣지 않는다.
         터지는 순간 임팩트·심벌·팀파니·금관 총주를 한꺼번에 친다. */
      ev: [
        // ① 0~900ms — 기대감. 심박 + 트레몰로 + 상승
        {t:0,    k:'pad',  n:33, d:1.05, v:0.048},
        {t:0,    k:'tom',  n:33, v:0.30},
        {t:260,  k:'tom',  n:33, v:0.24},
        {t:460,  k:'tom',  n:33, v:0.30},
        {t:560,  k:'trem', n:33, d:0.42, v:0.26, rate:18},
        {t:620,  k:'riser', d:0.36, v:0.16},
        {t:820,  k:'roll', d:0.16, v:0.20},
        // ② 980ms — **오픈 이펙트에 맞춰 폭발**
        {t:980,  k:'impact', v:0.52},
        {t:980,  k:'cym',  v:0.80},
        {t:980,  k:'tom',  n:36, v:0.60},
        {t:980,  k:'chord', n:[69,72,76,81], d:0.62, v:0.100},   // 링 자리를 비우려 짧게
        {t:980,  k:'bass', n:45, d:1.0, v:0.082},
        {t:1080, k:'bell', n:88, d:1.1, v:0.060},
        // ③ 링 3개 — 반짝이는 벨 상행(금관과 음색을 나눠 또렷하게)
        {t:1460, k:'bell', n:84, d:0.70, v:0.115}, {t:1460, k:'hat', v:0.09}, {t:1460, k:'tom', n:40, v:0.20},
        {t:1540, k:'bell', n:88, d:0.70, v:0.130}, {t:1540, k:'hat', v:0.09}, {t:1540, k:'tom', n:43, v:0.22},
        {t:1620, k:'bell', n:91, d:0.90, v:0.145}, {t:1620, k:'cym', v:0.42},
        // ④ 해소
        {t:1800, k:'chord', n:[69,76,81], d:0.9, v:0.070},
        {t:1800, k:'bass',  n:45, d:0.9, v:0.070}
      ]
    }
  };

  // 음정 있는 저역 타악기(팀파니) — 조명 점등처럼 '음'이 아니라 '울림'이 필요한 자리에 쓴다
  function tomTone(t, midi, vol){
    try{
      const f = hz(midi||36);
      const out = busFor(0, true);
      /* v152: 게인을 t 에 곧바로 vol 로 세우면 파형에 불연속이 생겨 '틱' 하는 클릭이 난다.
         특히 오프닝 t=0 의 팀파니가 첫 소리라 '찢어지는' 소리로 들렸다.
         1.5ms 램프를 넣으면 타격감은 그대로면서 클릭만 사라진다(사람은 1.5ms 를 못 듣는다). */
      out.gain.setValueAtTime(0.0001, t);
      out.gain.linearRampToValueAtTime(vol, t+0.0015);
      out.gain.exponentialRampToValueAtTime(0.0001, t+0.42);   // 0.62 → 0.42: 저역 누적 방지
      /* v154: 폰 스피커는 100Hz 이하를 사실상 재생하지 못한다.
         C2(65Hz) 사인을 크게 넣으면 소리가 나는 대신 **스피커가 왜곡**해 '찢어지는' 잡음이 된다.
         실측에서 도입부 저역(20~300Hz)이 중역보다 32,000배였다.
         → 기음은 유지하되 **2·3배음을 함께 울려** 작은 스피커에서도 음정이 인지되게 한다
           (미싱 펀더멘털). 기음 자체는 줄여 왜곡 여지를 없앤다. */
      const o=ctx.createOscillator(), g=ctx.createGain();
      o.type='sine'; o.frequency.setValueAtTime(f*1.7, t);
      o.frequency.exponentialRampToValueAtTime(f, t+0.07);
      g.gain.value=0.55; o.connect(g); g.connect(out);
      o.start(t); o.stop(t+0.5);
      [[2, 0.42],[3, 0.20]].forEach(function(h){
        const oh=ctx.createOscillator(), gh=ctx.createGain();
        oh.type='sine';
        oh.frequency.setValueAtTime(f*1.7*h[0], t);
        oh.frequency.exponentialRampToValueAtTime(f*h[0], t+0.07);
        gh.gain.setValueAtTime(0.0001, t);
        gh.gain.linearRampToValueAtTime(h[1], t+0.0015);
        gh.gain.exponentialRampToValueAtTime(0.0001, t+0.30);
        oh.connect(gh); gh.connect(out);
        oh.start(t); oh.stop(t+0.35);
      });
      // 가죽 울림(노이즈 바디)
      if(!noiseBuf){
        noiseBuf = ctx.createBuffer(1, Math.floor(ctx.sampleRate*0.5), ctx.sampleRate);
        const d=noiseBuf.getChannelData(0);
        for(let i=0;i<d.length;i++) d[i]=Math.random()*2-1;
      }
      const src=ctx.createBufferSource(); src.buffer=noiseBuf;
      /* v153: 가죽 울림이 '찢어지는' 저역 럼블로 들리던 문제.
         Q 1.1 은 대역이 너무 넓어 노이즈가 그대로 드러났고, 볼륨의 55% 를 0.2초나 유지했다.
         감쇠가 0.62초라 팀파니 3개가 겹치면서 저역 노이즈가 누적됐다.
         → 대역을 좁히고(Q 3.2) 양을 줄이고(20%) 짧게 끊고(0.09s),
           드럼에 불필요한 400Hz 이상을 로우패스로 잘라낸다. */
      const bp=ctx.createBiquadFilter(); bp.type='bandpass'; bp.frequency.value=f*2.2; bp.Q.value=3.2;
      const lp2=ctx.createBiquadFilter(); lp2.type='lowpass'; lp2.frequency.value=420;
      const ng=ctx.createGain();
      ng.gain.setValueAtTime(0.0001,t); ng.gain.linearRampToValueAtTime(vol*0.20, t+0.0015);
      ng.gain.exponentialRampToValueAtTime(0.0001,t+0.09);
      src.connect(bp); bp.connect(lp2); lp2.connect(ng); ng.connect(out);
      src.start(t); src.stop(t+0.2);
    }catch(e){}
  }
  // 벨(글로켄슈필) — 반짝이는 고역. 링 확산 같은 자리에 쓴다
  function bell(t, midi, dur, vol){
    try{
      const f=hz(midi), out=busFor(0.1, true);
      out.gain.setValueAtTime(0.0001, t);
      out.gain.linearRampToValueAtTime(vol, t+0.002);
      out.gain.exponentialRampToValueAtTime(0.0001, t+(dur||1.0));
      [1, 2.76, 5.4].forEach((r,i)=>{
        const o=ctx.createOscillator(), g=ctx.createGain();
        o.type='sine'; o.frequency.setValueAtTime(f*r, t);
        g.gain.value = [1,0.42,0.18][i];
        o.connect(g); g.connect(out); o.start(t); o.stop(t+(dur||1.0)+0.05);
      });
    }catch(e){}
  }
  // 저역 임팩트 — '빵' 터지는 순간
  function impact(t, vol){
    try{
      const out=busFor(0, true);
      out.gain.setValueAtTime(0.0001, t);
      out.gain.linearRampToValueAtTime(vol, t+0.002);
      out.gain.exponentialRampToValueAtTime(0.0001, t+0.9);
      const o=ctx.createOscillator(), g=ctx.createGain();
      o.type='sine'; o.frequency.setValueAtTime(120,t);
      o.frequency.exponentialRampToValueAtTime(28, t+0.28);
      g.gain.value=1.4; o.connect(g); g.connect(out); o.start(t); o.stop(t+0.9);
      const src=ctx.createBufferSource(); src.buffer=noiseBuf;
      const hp=ctx.createBiquadFilter(); hp.type='lowpass'; hp.frequency.setValueAtTime(6000,t);
      hp.frequency.exponentialRampToValueAtTime(500, t+0.35);
      const ng=ctx.createGain(); ng.gain.setValueAtTime(0.0001,t);
      ng.gain.linearRampToValueAtTime(vol*0.9, t+0.0015);
      ng.gain.exponentialRampToValueAtTime(0.0001,t+0.5);
      src.connect(hp); hp.connect(ng); ng.connect(out);
      src.start(t); src.stop(t+0.6);
    }catch(e){}
  }
  // 저역 트레몰로 — 기대감 빌드업
  /* v156: 감쇠 0.42초짜리 팀파니를 초당 24번 치면 10개가 동시에 울려 저역이 진흙탕이 된다.
     타격 반복을 버리고 **저역 스웰 + 성긴 액센트**로 바꾼다.
     긴장은 '많이 치는 것'이 아니라 '점점 커지는 것'에서 온다. */
  function tremolo(t, midi, dur, vol, rate){
    try{
      // 저역 지속 스웰
      const out=busFor(0, true);
      const o=ctx.createOscillator(), g=ctx.createGain();
      o.type='sine'; o.frequency.setValueAtTime(hz(midi)/2, t);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol*0.55, t+dur*0.9);
      g.gain.exponentialRampToValueAtTime(0.0001, t+dur+0.12);
      // 얕은 떨림 — AM 전용 게인으로 분리해 음수가 되지 않게 한다
      const am=ctx.createGain(); am.gain.value = 0.80;
      const lfo=ctx.createOscillator(), lg=ctx.createGain();
      lfo.type='sine'; lfo.frequency.setValueAtTime(7, t);
      lfo.frequency.linearRampToValueAtTime(11, t+dur);
      lg.gain.value=0.16; lfo.connect(lg); lg.connect(am.gain);
      o.connect(am); am.connect(g); g.connect(out);
      o.start(t); o.stop(t+dur+0.18); lfo.start(t); lfo.stop(t+dur+0.18);
      // 성긴 액센트 — 4분음표 정도 간격으로만
      const n=Math.max(2, Math.min(4, Math.round(dur/0.16)));
      for(let i=0;i<n;i++) tomTone(t + i*(dur/n), midi, vol*(0.30+0.55*i/n));
    }catch(e){}
  }

  /* ══════ v151: 오프닝 보강 음색 ══════
     '조잡해지지 않을 것'이 제약이라 원칙을 둔다.
       · 노이즈 계열은 대역을 좁게 잡고 짧게 끊는다(찢어짐 방지)
       · 새 성부는 기존과 **다른 옥타브·다른 팬**에 둔다(뭉침 방지) */
  function shaker(t, vol){
    try{
      if(!noiseBuf){
        noiseBuf = ctx.createBuffer(1, Math.floor(ctx.sampleRate*0.5), ctx.sampleRate);
        const d=noiseBuf.getChannelData(0);
        for(let i=0;i<d.length;i++) d[i]=Math.random()*2-1;
      }
      const out=busFor(0.28, true);
      const src=ctx.createBufferSource(); src.buffer=noiseBuf;
      const bp=ctx.createBiquadFilter(); bp.type='bandpass';
      // v152: 6.8kHz 는 거칠게 들렸다. 대역을 낮추고 Q 를 높여 더 좁게 — 부드러운 '치' 소리
      bp.frequency.value=5200; bp.Q.value=3.4;
      const g=ctx.createGain();
      g.gain.setValueAtTime(0.0001,t);
      g.gain.exponentialRampToValueAtTime(vol, t+0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, t+0.060);
      src.connect(bp); bp.connect(g); g.connect(out);
      src.start(t); src.stop(t+0.08);
    }catch(e){}
  }
  function cymSwell(t, dur, vol){
    try{
      const out=busFor(0, true);
      const src=ctx.createBufferSource(); src.buffer=noiseBuf; src.loop=true;
      const hp=ctx.createBiquadFilter(); hp.type='highpass';
      hp.frequency.setValueAtTime(3800,t);
      hp.frequency.exponentialRampToValueAtTime(6500, t+dur);
      const g=ctx.createGain();
      g.gain.setValueAtTime(0.0001,t);
      g.gain.exponentialRampToValueAtTime(vol, t+dur*0.92);
      g.gain.exponentialRampToValueAtTime(0.0001, t+dur+0.18);
      src.connect(hp); hp.connect(g); g.connect(out);
      src.start(t); src.stop(t+dur+0.25);
    }catch(e){}
  }
  function strings(t, notes, dur, vol, pan){
    try{
      (notes||[]).forEach((n,i)=>{
        const out=busFor((pan==null?-0.3:pan)+(i%2?0.06:-0.06), true);
        const vv=vol*(1-i*0.10);
        out.gain.setValueAtTime(0.0001,t);
        out.gain.exponentialRampToValueAtTime(vv, t+0.22);   // 긴 어택 = 튀지 않는다
        out.gain.setValueAtTime(vv*0.9, Math.max(t+0.25, t+dur-0.25));
        out.gain.exponentialRampToValueAtTime(0.0001, t+dur);
        const lp=ctx.createBiquadFilter(); lp.type='lowpass'; lp.frequency.value=2400; lp.Q.value=0.6;
        lp.connect(out);
        for(let k=0;k<2;k++){
          const o=ctx.createOscillator(), g=ctx.createGain();
          o.setPeriodicWave(wave('strings'));
          o.frequency.setValueAtTime(hz(n), t);
          o.detune.setValueAtTime(k?7:-5, t);
          g.gain.value=0.5; o.connect(g); g.connect(lp);
          o.start(t); o.stop(t+dur+0.05);
        }
      });
    }catch(e){}
  }
  function arp(t, notes, step, dur, vol){
    try{ (notes||[]).forEach((n,i)=> bell(t+i*(step||0.09), n, dur||0.5, vol*(1-i*0.06))); }catch(e){}
  }

  /* 부드러운 드럼롤 — 지속 노이즈 + 완만한 진폭 변조 */
  function rollSwell(t, dur, vol){
    try{
      if(!noiseBuf){
        noiseBuf = ctx.createBuffer(1, Math.floor(ctx.sampleRate*0.5), ctx.sampleRate);
        const d=noiseBuf.getChannelData(0);
        for(let i=0;i<d.length;i++) d[i]=Math.random()*2-1;
      }
      const out=busFor(0, true);
      const src=ctx.createBufferSource(); src.buffer=noiseBuf; src.loop=true;
      const bp=ctx.createBiquadFilter(); bp.type='bandpass';
      bp.frequency.setValueAtTime(1500, t);
      bp.frequency.linearRampToValueAtTime(2400, t+dur);   // 점점 밝아진다
      bp.Q.value=0.8;
      const g=ctx.createGain();
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(vol, t+dur*0.88);  // 크레셴도
      g.gain.exponentialRampToValueAtTime(0.0001, t+dur+0.10);
      /* v157 [수정] LFO 를 엔벨로프 게인에 **직접** 더하면 게인이 음수로 내려가
         28Hz 주기로 위상이 반전된다 = 극심한 버즈. 이게 '더 심해진 버즈음'의 정체였다.
         → AM 전용 게인을 따로 두고 0.72 를 중심으로 ±0.22 만 흔든다(0.50~0.94, 항상 양수). */
      const am=ctx.createGain(); am.gain.value = 0.72;
      const lfo=ctx.createOscillator(), lg=ctx.createGain();
      lfo.type='sine'; lfo.frequency.setValueAtTime(26, t);
      lfo.frequency.linearRampToValueAtTime(34, t+dur);
      lg.gain.value = 0.22;
      lfo.connect(lg); lg.connect(am.gain);
      src.connect(bp); bp.connect(am); am.connect(g); g.connect(out);
      src.start(t); src.stop(t+dur+0.16);
      lfo.start(t); lfo.stop(t+dur+0.16);
    }catch(e){}
  }

  function cueVoice(t, e){
    const V = e.v || 0.08;
    switch(e.k){
      case 'note':  brass(t, e.n, e.d||0.4, V, 0); break;
      case 'chord': (e.n||[]).forEach((n,i)=> brass(t, n, e.d||1.0, V*(1-i*0.10), (i%2?0.18:-0.18))); break;
      case 'bass':  voice(t, e.n, e.d||0.5, 'bass', V, 0, false); break;
      case 'pad':   voice(t, e.n, e.d||2.0, 'pad',  V, -0.28); break;
      case 'timp':  drum(t, 'k', V); drum(t, 't', V*0.55); break;   // 팀파니 = 킥+탐
      case 'cym':   drum(t, 'c', V); break;
      case 'hat':   drum(t, 'h', V); break;
      case 'roll': {
        /* v156: 개별 타격을 촘촘히 반복하면 '드르륵'이 아니라 **기계음**이 된다.
           17ms 간격은 59Hz 반복 = 가청 버즈라 오류음처럼 들린다.
           진짜 드럼롤은 멀리서 들으면 **연속된 노이즈**다.
           → 필터된 노이즈를 한 줄기로 깔고 진폭만 살짝 흔들어(AM) 롤 질감을 만든다. */
        rollSwell(t, e.d||0.4, V);
        break; }
      case 'tom':   tomTone(t, e.n, V); break;
      case 'shk':   shaker(t, V); break;
      case 'swell': cymSwell(t, e.d||0.8, V); break;
      case 'str':   strings(t, e.n, e.d||1.0, V, e.pan); break;
      case 'arp':   arp(t, e.n, e.step, e.d, V); break;
      case 'harm':  brass(t, e.n, e.d||0.4, V, e.pan==null?-0.3:e.pan); break;
      case 'bell':  bell(t, e.n, e.d||1.0, V); break;
      case 'impact':impact(t, V); break;
      case 'trem':  tremolo(t, e.n||33, e.d||0.9, V, e.rate); break;
      case 'riser': {                                               // 상승 노이즈
        const dur=e.d||0.3, n=Math.round(dur/0.03);
        for(let i=0;i<n;i++) drum(t + i*(dur/n), 'h', V*(0.3+0.7*i/n));
        break; }
    }
  }

  // 큐 트랙 재생 — 절대 시각으로 전부 예약하고, 끝나면 다음 트랙으로 넘긴다
  let cueTimer=null;
  function startCue(key){
    const c = CUE[key]; if(!c) return false;
    if(!ensure()) return false;
    if(gateOpen()){ curKey=key; return true; }
    if(typeof SFX!=='undefined' && !SFX.isUnlocked()){ curKey=key; showLockHint(true); return true; }
    showLockHint(false);
    playing=false;
    if(timer){ clearTimeout(timer); timer=null; }
    if(cueTimer){ clearTimeout(cueTimer); cueTimer=null; }
    retireBus(bus, 0.35);
    bus = newBus(c.wet||0.28);
    fadeBus(bus, 1.0, 0.10);
    curKey = key;
    const t0 = ctx.currentTime + 0.06;
    c.ev.forEach(e=>{ try{ cueVoice(t0 + (e.t/1000), e); }catch(err){} });
    if(c.next) cueTimer = setTimeout(()=>{ curKey=null; start(c.next); }, c.endAt);
    return true;
  }

  /* ── 트랙 정의 (9종) ── */
  const T = {
    // (구 opening 루프 트랙은 v140 에서 큐 스코어 CUE.opening 으로 대체)
    title: {
      bpm:118, mode:'maj', key:60, bars:16, stab:true, octBass:true,
      fill0:'fillS', fill1:'fillM', fill3:'fillS',
      prog :[{r:48,t:'maj'},{r:57,t:'min'},{r:53,t:'maj'},{r:55,t:'dom7'}],
      progB:[{r:53,t:'maj'},{r:55,t:'maj'},{r:52,t:'min'},{r:57,t:'min7'}],
      ph:'title', motif:{steps:[0,3,6,8,12,14], degs:[4,3,2,4,5,4]},
      bassPat:'eighth', drumPat:'anthem',
      mix:{lead:0.070, counter:0.030, pad:0.028, bass:0.074, drum:0.058, stab:0.040, wet:0.26}
    },
    lobby: {
      bpm:134, mode:'maj', key:65, bars:16, stab:true, octBass:true,
      fill0:'fillS', fill1:'fillS', fill3:'fillM',
      prog :[{r:53,t:'maj'},{r:60,t:'maj'},{r:57,t:'min'},{r:58,t:'maj'}],
      progB:[{r:58,t:'maj'},{r:55,t:'min7'},{r:53,t:'maj'},{r:60,t:'dom7'}],
      ph:'lobby', motif:{steps:[0,2,4,7,8,12,14], degs:[0,1,2,4,2,1,0]},
      bassPat:'eighth', drumPat:'sports',
      mix:{lead:0.055, counter:0.028, pad:0.024, bass:0.072, drum:0.054, stab:0.034, wet:0.22}
    },
    gacha: {
      bpm:142, mode:'min', key:57, bars:16, stab:true, octBass:true,
      fill0:'fillS', fill1:'fillS', fill3:'fillS',
      prog :[{r:57,t:'min'},{r:55,t:'maj'},{r:53,t:'maj'},{r:52,t:'min'}],
      progB:[{r:53,t:'maj'},{r:57,t:'min'},{r:55,t:'maj'},{r:52,t:'dom7'}],
      ph:'gacha', motif:{steps:[0,2,4,6,8,10,12,14], degs:[0,2,4,2,0,2,4,6]},
      bassPat:'eighth', drumPat:'sports',
      mix:{lead:0.050, counter:0.030, pad:0.022, bass:0.074, drum:0.056, stab:0.032, wet:0.24}
    },
    prematch: {
      bpm:126, mode:'min', key:62, bars:8, stab:true, octBass:true,
      fill0:'fillM', fill1:'fillM', fill3:'fillS',
      prog :[{r:50,t:'min'},{r:50,t:'min'},{r:57,t:'min'},{r:57,t:'dom7'}],
      progB:[{r:55,t:'min'},{r:53,t:'maj'},{r:50,t:'min'},{r:57,t:'dom7'}],
      ph:'prematch', motif:{steps:[0,6,8,14], degs:[0,-1,0,2]},
      bassPat:'quarter', drumPat:'chant',
      mix:{lead:0.055, counter:0.024, pad:0.030, bass:0.078, drum:0.064, stab:0.038, wet:0.28}
    },
    game: {      // 계속 재생. 중역을 비우고 리듬 중심으로 — 중계와 겹치지 않게
      bpm:152, mode:'min', key:57, bars:16, stab:true, octBass:true,
      fill0:'fillS', fill1:'fillM', fill3:'fillS',
      prog :[{r:57,t:'min'},{r:53,t:'maj'},{r:60,t:'maj'},{r:55,t:'maj'}],
      progB:[{r:53,t:'maj'},{r:55,t:'maj'},{r:57,t:'min'},{r:52,t:'min7'}],
      ph:'game', motif:{steps:[0,8,12], degs:[0,2,4]},
      bassPat:'eighth', drumPat:'stadium',
      mix:{lead:0.040, counter:0.018, pad:0.016, bass:0.070, drum:0.058, stab:0.030, wet:0.18}
    },
    win: {
      bpm:134, mode:'maj', key:60, bars:8, stab:true, octBass:true,
      fill0:'fillS', fill1:'fillS', fill3:'fillM',
      prog :[{r:60,t:'maj'},{r:55,t:'maj'},{r:57,t:'min'},{r:53,t:'maj'}],
      progB:[{r:53,t:'maj'},{r:55,t:'dom7'},{r:60,t:'maj'},{r:60,t:'maj'}],
      ph:'win', motif:{steps:[0,2,4,8,12], degs:[4,5,6,7,7]},
      bassPat:'eighth', drumPat:'stadium',
      mix:{lead:0.080, counter:0.034, pad:0.030, bass:0.076, drum:0.062, stab:0.044, wet:0.30}
    },
    draw: {
      bpm:114, mode:'min', key:57, bars:8, octBass:true,
      prog :[{r:57,t:'min7'},{r:53,t:'maj7'},{r:55,t:'sus4'},{r:55,t:'maj'}],
      progB:[{r:53,t:'maj'},{r:57,t:'min'},{r:52,t:'min7'},{r:55,t:'dom7'}],
      ph:'draw', motif:{steps:[0,4,10,12], degs:[2,1,0,2]},
      bassPat:'quarter', drumPat:'march',
      mix:{lead:0.058, counter:0.026, pad:0.030, bass:0.066, drum:0.044, wet:0.30}
    },
    lose: {
      bpm:104, mode:'min', key:57, bars:8,
      prog :[{r:57,t:'min'},{r:53,t:'maj'},{r:52,t:'min'},{r:57,t:'min'}],
      progB:[{r:53,t:'maj'},{r:50,t:'min7'},{r:55,t:'sus4'},{r:57,t:'min'}],
      ph:'lose', motif:{steps:[0,6,12], degs:[2,0,-1]},
      bassPat:'whole', drumPat:'sparse',
      mix:{lead:0.050, counter:0.022, pad:0.032, bass:0.058, drum:0.030, wet:0.34}
    }
  };

  /* ══════ 선율 프레이즈 (v141) ══════
     모티프 몇 음만 찍던 방식은 음 사이가 비어 '단음이 툭툭' 하는 인상을 줬다.
     → 2마디(32스텝) 프레이즈를 직접 작곡해 넣는다.
       숫자 = 새 음(스케일 도수, 0=으뜸음)  ·  T = 앞 음을 계속 끎(타이)  ·  _ = 쉼표
     프레이즈 두 개(질문 pa / 대답 pb)로 4마디를 만들고, 섹션마다 조합을 바꾼다.
       A = pa+pb   A′ = pa(8도 위)+pb   B = pb(반전)+pa(반전)   A″ = pa+pb(종지 상행)   */
  const T_ = -99, _ = null;
  const PH = {
    lobby: {   // F major — 밝고 걷는 듯한 마을 풍
      pa:[0,T_,2,4, 5,T_,T_,T_, 4,T_,2,T_, 0,T_,T_,T_,
          2,T_,4,5, 7,T_,T_,T_, 5,T_,4,2, 4,T_,T_,T_],
      pb:[5,T_,4,T_, 2,T_,0,T_, -1,T_,0,T_, 2,T_,T_,T_,
          4,T_,5,T_, 7,T_,9,T_, 7,T_,5,4, 2,T_,T_,T_]
    },
    title: {   // C major — 웅장하되 리듬을 세운다(점8분·당김)
      pa:[4,T_,T_,4, T_,3,T_,2, 4,T_,T_,4, T_,5,T_,T_,
          4,T_,3,T_, 2,T_,2,T_, 0,T_,2,4,  5,T_,T_,T_],
      pb:[5,T_,T_,5, T_,6,T_,5, 4,T_,T_,4, T_,2,T_,T_,
          4,T_,5,T_, 7,T_,7,T_, 6,5,4,T_,  4,T_,T_,T_]
    },
    gacha: {   // A minor — 두근거리는 아르페지오
      pa:[0,2,4,2, 0,T_,4,T_, 2,4,7,4, 2,T_,T_,T_,
          4,5,7,5, 4,T_,7,T_, 5,7,9,7, 5,T_,T_,T_],
      pb:[7,T_,5,T_, 4,T_,2,T_, 4,T_,5,T_, 7,T_,T_,T_,
          9,T_,7,T_, 5,T_,4,T_, 2,T_,0,T_, 2,T_,T_,T_]
    },
    prematch: { // D minor — 관중 콜에 맞춘 절제된 긴장
      pa:[0,T_,T_,0, T_,T_,-1,T_, 0,T_,T_,0, T_,2,T_,T_,
          1,T_,T_,1, T_,T_,0,T_,  -1,T_,0,T_, T_,T_,T_,T_],
      pb:[2,T_,T_,T_, 4,T_,2,T_, 1,T_,T_,T_, 0,T_,T_,T_,
          4,T_,T_,T_, 2,T_,1,T_, 0,T_,T_,T_, T_,T_,T_,T_]
    },
    game: {    // A minor — 응원 콜 리듬. 짧게 끊어 반복하고 중역은 비운다
      pa:[0,T_,0,T_, T_,T_,2,T_, 4,T_,T_,T_, T_,T_,2,T_,
          0,T_,0,T_, T_,T_,-1,T_, 0,T_,T_,T_, T_,T_,T_,T_],
      pb:[4,T_,4,T_, T_,5,T_,4, 2,T_,T_,T_, T_,T_,T_,T_,
          2,T_,2,T_, T_,T_,4,T_, 2,T_,0,T_, T_,T_,T_,T_]
    },
    win: {     // C major — 승리 팡파르. 당김으로 들뜨게
      pa:[4,T_,5,6, T_,T_,7,T_, 7,T_,T_,7, T_,6,T_,T_,
          5,T_,4,5, T_,T_,6,T_, 6,5,4,T_,  4,T_,T_,T_],
      pb:[7,T_,T_,T_, 6,T_,5,T_, 4,T_,5,T_, 6,T_,T_,T_,
          7,T_,9,T_, 8,T_,7,T_, 6,T_,T_,T_, 7,T_,T_,T_]
    },
    draw: {    // A minor — 담담
      pa:[2,T_,T_,T_, 1,T_,T_,T_, 0,T_,T_,T_, T_,T_,T_,T_,
          1,T_,T_,T_, 2,T_,T_,T_, 1,T_,0,T_, T_,T_,T_,T_],
      pb:[4,T_,T_,T_, 2,T_,T_,T_, 1,T_,0,T_, T_,T_,T_,T_,
          2,T_,T_,T_, 4,T_,2,T_, 0,T_,T_,T_, T_,T_,T_,T_]
    },
    lose: {    // A minor — 짧고 낮게
      pa:[2,T_,T_,T_, T_,T_,1,T_, 0,T_,T_,T_, T_,T_,T_,T_,
          -1,T_,T_,T_, 0,T_,T_,T_, -2,T_,T_,T_, T_,T_,T_,T_],
      pb:[0,T_,T_,T_, -1,T_,T_,T_, -2,T_,-1,T_, 0,T_,T_,T_,
          -1,T_,T_,T_, -2,T_,T_,T_, -3,T_,T_,T_, T_,T_,T_,T_]
    }
  };
  // 프레이즈 → 음 목록(시작 스텝 · 지속 스텝 · 도수). 타이를 길이로 환산한다.
  function phraseNotes(arr){
    const out=[];
    for(let i=0;i<arr.length;i++){
      const v=arr[i];
      if(v===_ || v===T_) continue;
      let len=1;
      while(i+len<arr.length && arr[i+len]===T_) len++;
      out.push({s:i, len, deg:v});
    }
    return out;
  }
  const PHN = {};
  Object.keys(PH).forEach(k=>{ PHN[k]={pa:phraseNotes(PH[k].pa), pb:phraseNotes(PH[k].pb)}; });

  /* ── 섹션 변주: A / A′ / B / A″ ── */
  function sectionOf(bar, bars){
    if(bars<=8) return bar<2?0:(bar<4?1:(bar<6?2:3));
    const q = Math.floor(bar/4);
    return q>3?3:q;
  }
  // 프레이즈에서 이 마디(16스텝)에 해당하는 음들을 꺼낸다. {s, len, midi} 목록.
  function melodyFor(tr, bar, sec){
    const prog = (sec===2 && tr.progB) ? tr.progB : tr.prog;
    const ch = prog[bar % prog.length];
    const ph = PHN[tr.ph]; if(!ph) return {notes:[], ch};
    // 섹션별 프레이즈 조합 (4마디 = 2프레이즈)
    const half = bar % 4 < 2 ? 0 : 1;             // 앞 2마디 / 뒤 2마디
    let src, shift=0, invert=false, cadence=false;
    if(sec===0){ src = half? ph.pb : ph.pa; }
    else if(sec===1){ src = half? ph.pb : ph.pa; shift = half?0:7; }        // A′: 앞 프레이즈 8도 위
    else if(sec===2){ src = half? ph.pa : ph.pb; invert = true; }           // B : 반전 대비
    else { src = half? ph.pb : ph.pa; cadence = half; }                     // A″: 종지 상행
    const inBar = (bar % 2 === 0) ? 0 : 16;       // 프레이즈는 2마디(32스텝)
    const notes = [];
    src.forEach(n=>{
      if(n.s < inBar || n.s >= inBar+16) return;
      let deg = n.deg + shift;
      if(invert) deg = 4 - n.deg;
      if(cadence && n.s >= inBar+12) deg += 3;
      let midi = scaleNote(tr.key, tr.mode, deg);
      // v150: 강박(4스텝)만 스냅하면 8분음표 자리의 비화성음이 패드와 길게 부딪힌다.
      //   음가가 2스텝 이상인 음은 전부 코드톤으로 맞춘다. 16분 경과음만 자유롭게 둔다.
      if((n.s % 4)===0 || n.len >= 2) midi = snap(midi, ch);
      notes.push({s:n.s - inBar, len:n.len, midi});
    });
    return {notes, ch};
  }
  function velocity(i){
    if(i%16===0) return 1.0;
    if(i%8===0)  return 0.92;
    if(i%4===0)  return 0.84;
    if(i%2===0)  return 0.74;
    return 0.62;
  }

  /* ── 스케줄러 ── */
  function schedule(){
    const tr = T[curKey]; if(!tr) return;
    const stepDur = 60/tr.bpm/4;
    const totalSteps = tr.bars*16;
    while(nextTime < ctx.currentTime + LOOKAHEAD){
      if(tr.loop===false && step >= totalSteps){
        const nx = tr.next; playing=false;
        if(timer){ clearTimeout(timer); timer=null; }
        // 오프닝 마지막 음이 남아 있는 동안 다음 곡을 겹쳐 들여보낸다(자연스러운 이음)
        if(nx) setTimeout(()=>{ curKey=null; start(nx); }, 60);
        return;
      }
      const i = step % totalSteps;
      const bar = Math.floor(i/16), s = i%16;
      const sec = sectionOf(bar, tr.bars);
      const { notes, ch } = melodyFor(tr, bar, sec);
      const v = velocity(s), mix = tr.mix, entry = tr.entry || {};
      const here = notes.find(n=>n.s===s);       // 이 스텝에서 시작하는 음

      // v141: 음가(len)만큼 소리를 끌어 레가토를 만든다(+살짝 겹쳐 끊김 방지)
      if((entry.lead||0) <= bar && here)
        brass(nextTime, here.midi, stepDur*(here.len + 0.35), mix.lead*v, 0);

      if((entry.counter||0) <= bar){
        if(sec===3 && here)
          voice(nextTime, here.midi-4, stepDur*(here.len+0.2), 'counter', mix.counter*v, 0.35);
        else if(s%4===2){
          const t2 = chordTones(ch);
          voice(nextTime, t2[Math.floor(s/2)%t2.length]+12, stepDur*3.2, 'counter', mix.counter*0.7*v, 0.35);
        }
      }
      if((entry.pad||0) <= bar && s===0)
        padVoicing(ch, tr).forEach((n,k)=>
          voice(nextTime, n, stepDur*15, 'pad', mix.pad*(1-k*0.12), -0.32));

      if((entry.bass||0) <= bar){
        const pat = BASSR[tr.bassPat], d = pat[s];
        if(d!=null){
          const t2 = chordTones(ch);
          const n = (d < t2.length ? t2[d] : t2[0]+12) - 12;
          voice(nextTime, n, stepDur*1.8, 'bass', mix.bass*v, 0, false);
          // v149: 옥타브 위를 겹쳐 베이스 라인이 또렷하게 들리게 한다(스포츠 트랙 한정)
          if(tr.octBass && s%4===0)
            voice(nextTime, n+12, stepDur*1.2, 'bass', mix.bass*0.42*v, 0, false);
        }
      }
      /* v149: 금관 스탭 — 스포츠 중계의 그 '빰! 빰!'.
         엇박(3·7·11·15 스텝)에 코드톤을 짧게 꽂아 리듬을 만든다.
         선율과 겹치지 않게 옥타브를 올리고 길이를 짧게 끊는다. */
      if(tr.stab && (s===6 || s===14 || (sec===3 && (s===2||s===10)))){
        const ct = chordTones(ch);
        ct.slice(0,3).forEach((n,k)=>
          brass(nextTime, n+12, stepDur*1.1, (tr.mix.stab||0.035)*(1-k*0.15)*v, k%2?0.22:-0.22));
      }
      const dp = Array.isArray(tr.drumPat) ? tr.drumPat[bar % tr.drumPat.length]
               : ((bar%4===3) ? (sec===3?(tr.fill3||'fillC'):(sec===1?(tr.fill1||'fillB'):(tr.fill0||'fillA'))) : tr.drumPat);
      const dc = DRUM[dp][s];
      if(dc && dc!=='-') drum(nextTime, dc, mix.drum*v);
      if(s===0 && bar%4===0 && bar>0) drum(nextTime, 'c', mix.drum*0.9);

      nextTime += stepDur; step++;
    }
  }
  function tick(){ if(!playing) return; try{ schedule(); }catch(e){} timer=setTimeout(tick, TICK); }

  // (구 fade(): 마스터 게인을 직접 흔들던 방식. v139 에서 버스별 페이드로 대체돼 제거)

  /* 오디오 잠금 안내 — 자동재생 정책상 첫 터치 전에는 소리를 낼 수 없다.
     아무 안내 없이 무음이면 '소리가 없는 게임'으로 오해된다. 잠겨 있는 동안만 배지를 띄운다. */
  function showLockHint(v){
    try{
      let el = document.getElementById('bgm-lock-hint');
      if(v){
        if(!el){
          el = document.createElement('div');
          el.id = 'bgm-lock-hint';
          el.textContent = '🔊 화면을 누르면 소리가 켜집니다';
          document.body.appendChild(el);
        }
        el.style.display='';
      } else if(el){ el.remove(); }
    }catch(e){}
  }

  function fileSrc(key){
    try{ const el=document.getElementById('bgm-src-'+key); return el?el.getAttribute('data-src'):null; }
    catch(e){ return null; }
  }
  function stopAll(){
    playing=false;
    if(timer){ clearTimeout(timer); timer=null; }
    if(cueTimer){ clearTimeout(cueTimer); cueTimer=null; }
    if(fileEl){ try{ fileEl.pause(); }catch(e){} }
    retireBus(bus, 0.45); bus=null;
  }
  // 시작 게이트가 떠 있는 동안은 어떤 트랙도 울리지 않는다.
  //  (게이트 전 무음 → 탭과 동시에 오프닝부터 시작하는 것이 의도된 흐름)
  function gateOpen(){
    try{ return !!(window.TapGate && window.TapGate.isOpen()); }catch(e){ return false; }
  }
  function start(key){
    if(!on()) return;
    /* v157: 게이트 탭 순간 SFX.unlock() → onUnlock() 이 기본값 **로비**를 켜고 있었다.
       그 뒤 stop() 이 0.45초 페이드아웃하는 동안 '다른 멜로디가 잠깐 들리는' 현상이 났다.
       전환 중에는 아예 시작되지 않도록 잠근다. */
    if(held){ curKey = key; return; }
    if(CUE[key]) { startCue(key); return; }
    if(!T[key]) return;
    if(gateOpen()){ curKey = key; return; }
    if(!ensure()) return;
    // 오디오가 아직 잠겨 있으면(자동재생 정책) 트랙만 예약하고 대기한다.
    //   첫 제스처에서 SFX.unlock() → BGM.onUnlock() 이 이 트랙을 재생한다.
    if(typeof SFX!=='undefined' && !SFX.isUnlocked()){ curKey=key; showLockHint(true); return; }
    showLockHint(false);
    if(curKey===key && (playing||fileMode)) return;
    curKey = key;
    const src = fileSrc(key);
    if(src){
      fileMode=true; playing=false;
      if(timer){ clearTimeout(timer); timer=null; }
      try{
        if(!fileEl){ fileEl=new Audio(); fileEl.loop=true; fileEl.volume=0; }
        if(fileEl.src!==src) fileEl.src=src;
        fileEl.play().catch(function(){ fileMode=false; curKey=null; start(key); });
        fileEl.onerror=function(){ fileMode=false; curKey=null; start(key); };
        let v=0; const iv=setInterval(function(){ v=Math.min(0.35,v+0.03); fileEl.volume=v; if(v>=0.35) clearInterval(iv); },60);
      }catch(e){}
      return;
    }
    fileMode=false;
    if(fileEl){ try{ fileEl.pause(); }catch(e){} }
    // v137: 기존 스케줄러를 끊지 않으면 setTimeout 체인이 누적돼 곡이 겹친다.
    playing = false;
    if(timer){ clearTimeout(timer); timer=null; }
    // v139: 교차 페이드 — 이전 버스는 서서히 내리며 은퇴시키고, 새 버스를 올린다.
    //   이전 트랙의 이미 예약된 음들은 자기 엔벨로프로 사라지므로 끊김 없이 넘어간다.
    const inSec  = (key==='opening') ? 1.2 : 0.9;
    const outSec = (key==='opening') ? 0.5 : 0.8;
    retireBus(bus, outSec);
    bus = newBus(T[key].mix.wet||0.24);
    step=0; nextTime = ctx.currentTime + 0.08; playing=true;
    fadeBus(bus, 1.0, inSec);
    tick();
  }

  function forScreen(id){
    if(!on()){ stopAll(); return; }
    if(id==='title')                   return start('opening');   // 큐 스코어(연출 동기)
    /* v163: 대진(페이스오프)·매칭 화면에서 별도 곡을 틀 필요가 없다.
       **경기 트랙을 그대로** 쓰면 '시작'을 눌러도 곡이 끊기거나 다시 시작되지 않는다.
       start() 는 같은 트랙이 이미 재생 중이면 아무것도 하지 않는다(중복 재시작 방지). */
    if(id==='faceoff' || id==='match') return start('game');
    if(id==='game')                    return start('game');
    // v141: 카드뽑기 메뉴·결과는 로비 곡을 그대로 유지한다.
    //   전용 음악은 '뽑기 시퀀스(프리FX)' 에만 붙는다(BGM.cue('gachaPre')).
    if(id==='gacha' || id==='gres')    return start('lobby');
    if(id==='result'){
      let r='draw';
      try{
        const b=G.battle&&G.battle.result;
        if(b) r = b.score1>b.score2 ? 'win' : (b.score1<b.score2 ? 'lose' : 'draw');
      }catch(e){}
      return start(r);
    }
    start('lobby');
  }

  document.addEventListener('visibilitychange', function(){
    try{ if(document.hidden) stopAll();
         else if(on() && curKey){ const k=curKey; curKey=null; start(k); } }catch(e){}
  });

  return {
    forScreen, stop: stopAll, start,
    // v137 [수정] SFX.unlock() 은 모든 pointerdown 마다 호출된다.
    //   여기서 무조건 재시작하면 클릭할 때마다 곡이 새로 깔린다.
    //   '아직 안 울리고 있을 때'만 시작한다.
    hold(v){ held = !!v; if(held){ try{ stopAll(); }catch(e){} } },
    onUnlock(){ try{
      if(!on()) return;
      if(held) return;                       // 전환 중에는 아무것도 시작하지 않는다
      if(gateOpen()) return;                 // 게이트 중에는 대기
      if(playing || fileMode) return;
      const k = curKey || 'lobby'; curKey=null; start(k);
    }catch(e){} },
    isOn: on,
    setOn(v){ settings().bgm=!!v; if(v){ const k=curKey||'lobby'; curKey=null; start(k); } else stopAll(); },
    tracks: ()=>Object.keys(T).concat(Object.keys(CUE)),
    cue: (k)=>startCue(k),
    key: ()=>curKey,                         // v234: 지금 곡 이름(큐가 아직 우는지 — 콜업 연출이 닫힐 때 큐만 멈추고 이미 돌아온 로비 곡은 그대로 둔다)
    cueInfo: (k)=>CUE[k]?{endAt:CUE[k].endAt, next:CUE[k].next, events:CUE[k].ev.length,
      lastCue:Math.max.apply(null, CUE[k].ev.map(e=>e.t))}:null,
    // 검증용 — 출력 경로에 분석 노드를 물린다(크로스페이드 연속성 측정)
    // 검증용 — **리미터를 거친 실제 출력**을 본다
    _tap:(node)=>{ try{ ensure(); if(hpf){ hpf.connect(node); return true; } }catch(e){} return false; },
    _warm:()=>{ try{ return ensure(); }catch(e){ return false; } },
    /* 큐 스코어를 OfflineAudioContext 로 렌더해 **완전한 파형**을 돌려준다.
       실시간 분석(AnalyserNode)은 스펙트럼 누설 때문에 노이즈 바닥을 과대평가한다.
       파형을 직접 봐야 클리핑·불연속·왜곡을 정확히 판정할 수 있다. */
    async _renderCue(key, dur){
      const c = CUE[key]; if(!c) return null;
      const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
      if(!AC) return null;
      const SR = 44100, oc = new AC(1, Math.floor(SR*(dur||6.5)), SR);
      const sv = {ctx, dry, wet, conv, lim, hpf, bus, noiseBuf, ready};
      try{
        ctx = oc; ready = false;
        // ensure() 와 같은 그래프를 오프라인에 구성
        dry = oc.createGain(); dry.gain.value = 1;
        wet = oc.createGain(); wet.gain.value = 1;
        const len = Math.floor(SR*1.6);
        const ir = oc.createBuffer(2, len, SR);
        for(let ch=0; ch<2; ch++){
          const d = ir.getChannelData(ch);
          for(let i=0;i<len;i++){ const t=i/len;
            d[i] = (Math.random()*2-1) * Math.pow(1-t, 2.6) * (i<SR*0.012 ? 0.35 : 1); }
        }
        conv = oc.createConvolver(); conv.buffer = ir; conv.connect(wet);
        lim = oc.createDynamicsCompressor();
        lim.threshold.value=-3; lim.knee.value=14; lim.ratio.value=5;
        lim.attack.value=0.026; lim.release.value=0.32;
        hpf = oc.createBiquadFilter(); hpf.type='highpass'; hpf.frequency.value=48; hpf.Q.value=0.7;
        hpf.connect(oc.destination); lim.connect(hpf);
        dry.connect(lim); wet.connect(lim);
        noiseBuf = oc.createBuffer(1, Math.floor(SR*0.5), SR);
        const nb = noiseBuf.getChannelData(0);
        for(let i=0;i<nb.length;i++) nb[i]=Math.random()*2-1;
        ready = true;
        bus = newBus(c.wet||0.28);
        bus.g.gain.value = 1;
        const t0 = 0.02;
        c.ev.forEach(e=>{ try{ cueVoice(t0 + (e.t/1000), e); }catch(err){} });
        const buf = await oc.startRendering();
        return Array.from(buf.getChannelData(0));
      }catch(e){ return null; }
      finally{ ctx=sv.ctx; dry=sv.dry; wet=sv.wet; conv=sv.conv; lim=sv.lim; hpf=sv.hpf;
               bus=sv.bus; noiseBuf=sv.noiseBuf; ready=sv.ready; }
    },
    // 진단용 — 요소를 하나씩 끄고 원인을 좁힌다
    _diag:(opt)=>{ try{
      ensure();
      if(opt.wet!=null && wet) wet.gain.setValueAtTime(opt.wet, ctx.currentTime);
      if(opt.limiter!=null && lim){
        // ratio 1 = 사실상 우회
        lim.ratio.setValueAtTime(opt.limiter ? 5 : 1, ctx.currentTime);
        lim.threshold.setValueAtTime(opt.limiter ? -3 : 0, ctx.currentTime);
      }
      if(opt.hpf!=null && hpf) hpf.frequency.setValueAtTime(opt.hpf ? 48 : 10, ctx.currentTime);
      return {wet:wet?wet.gain.value:null, ratio:lim?lim.ratio.value:null, hpf:hpf?hpf.frequency.value:null};
    }catch(e){ return {err:String(e).slice(0,60)}; } },
    // 검증용 — 섹션별 선율이 실제로 달라지는지 확인한다
    // 검증용 — 해당 마디의 화음 구성음(패드가 실제로 내는 음)
    _chordAt:(k,bar)=>{ const tr=T[k]; if(!tr) return null;
      const sec=sectionOf(bar, tr.bars);
      const prog=(sec===2 && tr.progB)?tr.progB:tr.prog;
      return padVoicing(prog[bar % prog.length], tr); },
    _melody:(k,bar)=>{ const tr=T[k]; if(!tr) return null;
      const sec=sectionOf(bar, tr.bars);
      return {sec, notes:melodyFor(tr,bar,sec).notes.filter(n=>n!=null)}; },
    trackInfo: (k)=>{ const t=T[k]; return t?{bpm:t.bpm, bars:t.bars, loop:t.loop!==false,
        secs:+((t.bars*4*60/t.bpm).toFixed(2))}:null; },
    state: ()=>({on:on(), key:curKey, playing, fileMode,
                 bars:curKey&&T[curKey]?T[curKey].bars:0,
                 loop:curKey&&T[curKey]?(T[curKey].loop!==false):null})
  };
})();

/* ══════════════════════════════════════════════════════════════
   04-engine.js — 경기 시뮬레이션, 투구 단위 판정, 도루, 투수 교체, 마스터 패널
   원본 game.js 2392~4254행에서 분할 (v95).
   ※ 클래식 스크립트다. 파일 간 전역 스코프를 공유하므로 로드 순서가
     곧 의존 순서다. game.html 의 <script> 순서를 바꾸지 말 것.
     (인라인 onclick 60곳이 전역 함수를 참조해 ES module 로 못 바꾼다)
   ══════════════════════════════════════════════════════════════ */

/* ══ v211 [영상검토 ⑤] "실책을 좀 더 많이 쓸 것" ════════════════════════════════
   [왜 필요한가] 지금 라이브 경기에서 실제로 나올 수 있는 수비 미스는 **딱 하나, 3% 포구미스**다.
     악송구(errSong)는 자동 시뮬 경로(:227)에만 있어, 그 연출(animateWildThrow)은
     마스터 도구를 쓰지 않는 한 평생 한 번도 재생되지 않았다.
     그래서 수비가 기계처럼 보이고, 사용자가 말한 '공이 빠져 수비가 쫓아가는' 박자가 없다.
   [수치] 아웃 타구의 6% + 안타의 4% 악송구 ≈ 한 경기(양 팀) 실책 2.9 + 악송구 0.7.
     MLB(1.2/경기)보다 높지만 4인 라인업·압축 템포의 아케이드 야구고, 사용자가 명시적으로 요구했다.
   [일관성] 세 경로(자동시뮬 :189 / 단타석시뮬 :493 / 라이브 :2543)가 **같은 상수**를 쓴다.
     예전엔 라이브만 __oppErr(세트 효과 opp_error_pct)를 무시해, 그 카드가 실전에서 무효였다. */
const ERROR_RATE      = 0.06;
const WILD_THROW_RATE = 0.04;
/* 실책의 종류 — 연출(06-render animateError)이 이 값으로 완전히 다른 모션을 고른다.
   실제 야구의 실책 분포에 맞춘다: 포구미스가 가장 흔하고, 송구 실책은 과송구가 약송구보다 많다. */
const ERROR_FLAVOUR = [['muff',0.40],['overthrow',0.35],['weak',0.25]];
function rollErrorType(){ let r=Math.random(); for(const [k,p] of ERROR_FLAVOUR){ if((r-=p)<0) return k; } return 'muff'; }

// ════════════════════════════════ GAME ENGINE (시뮬레이션) ════════════════════════════════
function simulateAtBat(batter, pitcher, threshAdj, scoreAdj){
  threshAdj = threshAdj || 0; scoreAdj = scoreAdj || 0;
  // v2.4: 동급 매치 ~32% (KBO 평균), 차이 계수 0.4, clamp 범위 (10,70) 9등급 격차 수용
  // 강타자 vs 약투수 최대 ~70%, 약타자 vs 강투수 ~10%
  // threshAdj: 코스 노림 적중(+)/빗나감(−) 보정 — 출루 임계값에 가산
  // v167: 파크 팩터 — 구장마다 출루·장타·홈런 경계를 소폭 보정한다.
  //   총 효과는 득점 ±8% 안쪽으로 억제했다(구장 스킨이 승패를 좌우하면 P2W 가 된다).
  const PK = (typeof parkFactor==='function') ? parkFactor() : {onBase:0,power:0,hr:0};
  const threshold = Math.max(8, Math.min(82, 32 + (batter.atk - pitcher.def) * 0.4 + threshAdj + (PK.onBase||0)));
  const onBaseR = rand();
  if(onBaseR > threshold) return {outcome:'out', onBaseR, threshold};
  const hitR = rand();
  const score = hitR + (batter.atk - pitcher.def) * 0.25 + scoreAdj + (PK.power||0);   // scoreAdj: 노림 적중 시 장타 쪽 가산
  const hrLine = 93 - (PK.hr||0);          // 홈런 경계. 타자 친화 구장일수록 내려간다.
  let outcome;
  if(score <= 64) outcome = '1루타';       // 단타 ~64%
  else if(score <= 85) outcome = '2루타';  // 2루타 ~21%
  else if(score <= hrLine) outcome = '3루타';  // 3루타 ~8%
  else outcome = '홈런';                    // 홈런 ~7%
  return {outcome, onBaseR, hitR, score, threshold};
}

// v87: 주자 인스턴스 — 4인 타순이 순환하므로 같은 카드가 경기 중 여러 번 주자가 된다.
//   카드 객체를 베이스에 직접 놓으면 '동일 객체가 두 베이스를 점유'하는 식별성 붕괴가 생긴다
//   (120경기 소크에서 8회 실측). 출루 시마다 고유 _rid 를 가진 경량 래퍼를 생성해
//   각 출루를 독립 주자로 추적한다. 주루/도루/표시가 읽는 필드는 name·spd 뿐이다.
let RUNNER_SEQ = 0;
function toRunner(card){
  if(!card) return card;
  if(card._rid) return card;   // 이미 래퍼(악송구 2단 진루 등 재호출 보호)
  return { name:card.name, spd:(typeof card.spd==='number'?card.spd:50),
           __st:card.__st||null,                    // v111: 팀 세트 도루 보정 전파
           _rid:++RUNNER_SEQ, _card:card };
}

function applyHit(bases, batter, outcome){
  let runs = 0;
  const scored = [];
  if(outcome === '1루타'){
    if(bases[2]){runs++;scored.push(bases[2]);}
    bases[2] = bases[1];bases[1] = bases[0];bases[0] = toRunner(batter);
  } else if(outcome === '2루타'){
    if(bases[2]){runs++;scored.push(bases[2]);}
    if(bases[1]){runs++;scored.push(bases[1]);}
    bases[2] = bases[0];bases[1] = toRunner(batter);bases[0] = null;
  } else if(outcome === '3루타'){
    if(bases[2]){runs++;scored.push(bases[2]);}
    if(bases[1]){runs++;scored.push(bases[1]);}
    if(bases[0]){runs++;scored.push(bases[0]);}
    bases[2] = toRunner(batter);bases[1] = null;bases[0] = null;
  } else if(outcome === '홈런'){
    if(bases[0]){runs++;scored.push(bases[0]);}
    if(bases[1]){runs++;scored.push(bases[1]);}
    if(bases[2]){runs++;scored.push(bases[2]);}
    runs++;scored.push(batter);
    bases[0] = null;bases[1] = null;bases[2] = null;
  }
  return {runs, scored};
}

// ── v68: 아웃 시 주자 진루(실제 야구 룰) ─────────────────────────────────────
//   타자가 아웃되는 '일반' 상황(병살/실책/견제사/삼진 등 별도 처리 제외)에서
//   주자 진루를 실제 야구 규칙대로 처리한다.
//   · 내야땅볼: 타자는 1루에서 아웃(포스). 그 결과 주자는 한 베이스씩 밀려 진루하고,
//       3루 주자는 홈인(내야땅볼 타점). 단 2아웃이면 1루 포스아웃으로 이닝 종료 →
//       주자 진루/득점 없음(타임/포스 플레이라 주자가 홈을 밟아도 득점 불인정).
//   · 플라이볼: 타자 아웃. 2아웃 미만이면 3루 주자는 희생플라이로 홈인(깊은 타구 시),
//       2루 주자도 깊은 타구면 태그업으로 3루 진루 가능. 1루 주자는 대개 잔류.
//       2아웃이면 포구가 3아웃 → 진루/득점 없음.
//   · 삼진: 주자 진루 없음.
//   반환: {runs, scored, advanced} — bases 는 제자리에서 변경(mutate).
//   event 를 넘기면 연출/멘트용 플래그(rbiGroundout, sacFly, tagUp2)를 채운다.
/* ══════ 삼중살(트리플 플레이) ══════
   KBO 실적: 1982 출범 이후 2024시즌까지 **포스트시즌 포함 총 88회**.
   (2020-05-20 = 73호, 2022-06-17 = 79호 — 나무위키/기록 기사 대조)
   최근 리그 규모는 10팀 × 144경기 = **시즌 720경기**이고 연 3회 내외가 나온다.
     → 경기당 약 0.004회.

   성립 조건은 **무사(0아웃) + 최소 1·2루**다. 이 상황이 게임 한 경기에
   평균 몇 번 나오는지에 따라 조건부 확률을 정해야 실제 빈도에 수렴한다.
   TP_RATE 는 소크 테스트로 실측해 보정한다(verify/triple_play.py). */
/* 실측 보정(v161):
     성립 가능 상황(무사 1·2루 이상 + 내야땅볼/직선타)은 3000경기 실측에서
     **경기당 0.121회**였다(200경기 표본에서는 0.305로 과대 추정됐다).
     목표 경기당 0.0042회 → 조건부 확률 = 0.0042 / 0.121 ≈ **3.5%**.
   검증: verify/triple_play.py --games 3000 */
const TP_RATE = 0.022;   // 1.59배 초과분 보정

// 삼중살 성립 여부. 실제 야구처럼 **무사 + 최소 1·2루** 에서만 가능하다.
function tryTriplePlay(bases, outsBefore, outType, rnd){
  if(outsBefore !== 0) return false;                       // 무사에서만
  if(!bases[0] || !bases[1]) return false;                 // 최소 1·2루
  if(outType !== '내야땅볼' && outType !== '직선타') return false;
  const hit = (rnd ? rnd() : Math.random()) < TP_RATE;
  // 검증용 카운터(verify/triple_play.py) — 성립 가능 상황 수와 실제 발생 수를 센다
  try{ const st = (window.__tpStat = window.__tpStat || {chance:0, hit:0});
       st.chance++; if(hit) st.hit++; }catch(e){}
  return hit;
}

/* v165: 병살(GIDP) 시 잔여 주자 플레이 — 실제 야구 룰.
   병살은 아웃 2개(1루 주자 포스 + 타자)를 만든다. outsBefore===0 이면 병살 후에도
   2아웃이므로 주자 플레이가 유효하다: 3루 주자는 홈인(득점), 2루 주자는 3루로 진루.
   단, 병살타로 인한 득점은 타점으로 기록하지 않는다(KBO 야구규칙 9.04(b) — event.noRbi).
   outsBefore>=1 이면 병살 = 2·3아웃(이닝 종료) → 어떤 주자 플레이도 무효.
   ※ 기존(v68~v164)엔 무사 병살에서도 2·3루 주자를 무조건 잔류시켜,
     연출(3루주자 홈인·2루주자 진루)과 엔진 상태가 어긋났다. */
function applyDpRunnerPlays(bases, outsBefore, event){
  if(outsBefore !== 0) return 0;
  let runs = 0;
  const r2 = bases[1], r3 = bases[2];
  if(r3){
    runs++; bases[2] = null;
    event.runsScored = (event.runsScored||[]).concat([r3]);
    event.noRbi = (event.noRbi||0) + 1;     // 병살타 득점 = 타점 불인정
    event.dpRunScored = true;
  }
  if(r2){
    bases[2] = r2; bases[1] = null;
    event.advances = (event.advances||[]).concat([{runner:r2, from:2, to:3}]);
  }
  return runs;
}

function advanceRunnersOnOut(bases, outType, outsBefore, event){
  let runs = 0; const scored = []; const adv = [];
  if(outType === '삼진'){ return {runs, scored, advanced:adv}; }

  if(outType === '내야땅볼'){
    // 타자가 1루에서 아웃 = 3아웃이면(2아웃 상황) 이닝 종료, 주자 변동 없음
    if(outsBefore >= 2){ return {runs, scored, advanced:adv}; }
    // 2아웃 미만: 포스에 의한 진루 + 3루 주자 홈인
    const r1 = bases[0], r2 = bases[1], r3 = bases[2];
    if(r3){ runs++; scored.push(r3); if(event) event.rbiGroundout = true; }   // 3루→홈(타점)
    bases[2] = r2 ? r2 : null; if(r2) adv.push({runner:r2, from:2, to:3});    // 2루→3루
    bases[1] = r1 ? r1 : null; if(r1) adv.push({runner:r1, from:1, to:2});    // 1루→2루(포스)
    bases[0] = null;   // 타자는 1루에서 아웃(주자로 남지 않음)
    return {runs, scored, advanced:adv};
  }

  if(outType === '플라이볼'){
    // 2아웃이면 포구가 3아웃 → 진루/득점 없음
    if(outsBefore >= 2){ return {runs, scored, advanced:adv}; }
    const r3 = bases[2], r2 = bases[1];
    // 3루 주자: 희생플라이(깊은 타구) — 70% 태그업 홈인
    if(r3 && Math.random() < 0.70){ runs++; scored.push(r3); bases[2] = null; if(event) event.sacFly = true; }
    // 2루 주자: 3루가 비어 있고 깊은 타구면 태그업 3루(30%)
    if(r2 && !bases[2] && Math.random() < 0.30){ bases[2] = r2; bases[1] = null; adv.push({runner:r2, from:2, to:3}); if(event) event.tagUp2 = true; }
    // 1루 주자: 플라이에선 대개 잔류(모델링 생략)
    return {runs, scored, advanced:adv};
  }
  return {runs, scored, advanced:adv};
}

function simulateHalfInning(offDeck, defDeck, startPtr){
  const bases = [null, null, null];
  let runs = 0;
  let outs = 0;
  let nbat = 0;                      // 이번 반이닝 타석 수 (타순 진행용)
  const events = [];
  let reachedBase = false;          // 삼자범퇴 판정: 출루 발생 여부
  while(outs < 3 && nbat < 24){     // 3아웃까지 (안전상 최대 24타석)
    const batter = offDeck.batters[(startPtr + nbat) % 4];
    const pitcher = defDeck.pitcher;
    // v111 세트 효과: 타자 소속팀 출루/장타 보정 + 상대 팀의 출루 억제(scope:'opponent')
    const _sm = offDeck.__mods||{}, _dm = defDeck.__mods||{};
    let result = simulateAtBat(batter, pitcher,
                   (batter.__ob||0) + (_dm.oppOnbase||0),
                   (batter.__sl||0));
    const event = {batter, ...result, bases:bases.map(b=>b)};
    let isOut = false;
    if(result.outcome === 'out'){
      // v2.4: 아웃 종류 결정 — 삼진율을 투수 def에 연동 (캐치볼러 14.4% ~ 레전드 36.1%)
      const koRate = Math.max(0.05, Math.min(0.50, 0.25 + (pitcher.def - 60) * 0.003));
      const r = Math.random();
      if(r < 0.40) event.outType = '내야땅볼';
      else if(r < 0.40 + koRate) event.outType = '삼진';
      else event.outType = '플라이볼';
      // 실책 체크 (v211: ERROR_RATE)
      if(Math.random() < (ERROR_RATE + (_sm.oppError||0))){
        event.error = true;
        event.errorType = rollErrorType();
        result.outcome = '실책';
        reachedBase = true;
        const hitResult = applyHit(bases, batter, '1루타');
        runs += hitResult.runs;
        event.runsScored = hitResult.scored;
        event.basesAfterHit = bases.map(b=>b);   // 진루 직후(도루 전) 상태
      } else {
        isOut = true;                            // 정상 아웃 → 아웃카운트 증가
        /* v161: 삼중살 — 무사 + 최소 1·2루. 병살 판정보다 **앞**에 둬야 성립한다.
           이 경로는 `simulateFullGame`(자동 시뮬·스킵·AI 대전)이 쓴다. */
        if(tryTriplePlay(bases, outs, event.outType, ()=>rand()/100)){
          event.doublePlay=true; event.triplePlay=true;
          event.extraOut=true; event.extraOut2=true;
          bases[0]=null; bases[1]=null;
          outs += 2;                             // 주자 2명 포스아웃(타자 아웃은 isOut 으로 별도 가산)
        }
        // v68: 내야땅볼 + 1루 주자 + 2아웃 미만 → 일정 확률 병살(추가 아웃). 2·3루 주자 잔류.
        else if(event.outType==='내야땅볼' && bases[0] && outs<2 && rand() < (28 + (_dm.ownDP||0))){
          event.doublePlay=true; event.extraOut=true; bases[0]=null;
          const _dpRuns = applyDpRunnerPlays(bases, outs, event);   // v165: 무사 병살 → 3루주자 득점·2루주자 진루
          runs += _dpRuns;
          outs++;   // 병살 추가 아웃
        } else {
          // v68: 일반 아웃 — 실제 야구 룰대로 주자 진루/득점(내야땅볼 포스진루·타점, 플라이 희생플라이)
          const adv = advanceRunnersOnOut(bases, event.outType, outs, event);
          if(adv.runs){ runs += adv.runs; event.runsScored = (event.runsScored||[]).concat(adv.scored); }
        // v160: 아웃 상황의 주자 진루 결과를 연출에 전달한다(포스·희생플라이·태그업).
        if(adv.advanced && adv.advanced.length) event.advances = adv.advanced;
        }
        event.basesAfterHit = bases.map(b=>b);
      }
    } else {
      reachedBase = true;
      let wildThrow = false, baseOutcome = result.outcome, stage1Bases = null;
      if(result.outcome !== '홈런' && Math.random() < WILD_THROW_RATE){
        wildThrow = true;
        baseOutcome = result.outcome;                 // 악송구 전 원래 안타
        // 1차 진루(원래 안타) 결과 — 악송구 연출용
        const s1 = bases.map(b=>b);
        applyHit(s1, batter, baseOutcome);
        stage1Bases = s1.map(b=>b);
        const upgrade = {'1루타':'2루타','2루타':'3루타','3루타':'홈런'};
        result.outcome = upgrade[result.outcome];     // 악송구로 한 베이스 더 → 최종
      }
      const hitResult = applyHit(bases, batter, result.outcome);
      runs += hitResult.runs;
      event.runsScored = hitResult.scored;
      event.basesAfterHit = bases.map(b=>b);   // 진루 직후(도루 전) 최종 상태
      if(wildThrow){
        event.errSong = true;
        event.errSongBase = baseOutcome;             // 원래 안타 종류(타구 연출 기준)
        event.basesAfterHitBase = stage1Bases;       // 악송구 전 1차 진루 위치
      }
      if(bases[0] || bases[1] || bases[2]){
        // v2.5: 후위 주자 우선(목표 베이스가 빈 경우만). 홈스틸(3루→홈)은 드문 특수 상황.
        let stealIdx = -1;
        if(bases[0] && !bases[1]) stealIdx = 0;
        else if(bases[1] && !bases[2]) stealIdx = 1;
        else if(bases[2]) stealIdx = 2;
        if(stealIdx >= 0){
          const runner = bases[stealIdx];
          const isHome = stealIdx === 2;
          const battery = (defDeck.pitcher && typeof defDeck.pitcher.def==='number') ? defDeck.pitcher.def : 55;
          const attemptRate = stealAttemptPct(runner.spd, battery, isHome, runner.__st);
          if(rand() <= attemptRate){
            const stealR = rand();
            const stealTh = stealSuccessPct(runner.spd, battery, isHome, runner.__st);
            let stealSuccess = stealR <= stealTh;
            if(!stealSuccess && Math.random() < 0.015){
              stealSuccess = true;
              event.stealRelayErr = true;
            }
            event.steal = {
              runner, attempted: true, success: stealSuccess,
              fromBase: stealIdx + 1,
              isHomeSteal: isHome,
              stealR, stealTh
            };
            if(stealSuccess){
              if(stealIdx === 2){runs++;bases[2] = null;event.steal.runScored = runner;}
              else {bases[stealIdx + 1] = runner;bases[stealIdx] = null;}
            } else {
              // 도루 실패 = 견제사 (주자 아웃, 아웃카운트 +1)
              bases[stealIdx] = null;
              event.steal.pickedOff = true;
              isOut = true;
            }
          }
        }
      }
    }
    event.finalBases = bases.map(b=>b);
    event.outcome = result.outcome;
    event.isOut = isOut;
    // 만루홈런: 타격 전 만루 + 홈런
    if(event.outcome==='홈런' && event.bases[0] && event.bases[1] && event.bases[2]) event.loadedHR = true;
    // 사이클링 히트: 한 타자가 1·2·3루타·홈런 모두 1회 이상 (완성된 그 타석)
    if(['1루타','2루타','3루타','홈런'].includes(event.outcome)){
      if(!batter.hitTypes) batter.hitTypes = new Set();
      const CYC=['1루타','2루타','3루타','홈런'];
      const was = CYC.every(h=>batter.hitTypes.has(h));
      batter.hitTypes.add(event.outcome);
      if(!was && CYC.every(h=>batter.hitTypes.has(h))) event.cycleHit = true;
    }
    events.push(event);
    if(isOut) outs++;
    nbat++;
  }
  // 삼자범퇴: 출루 없이 3아웃 (정확히 3타석)
  if(!reachedBase && nbat===3 && events.length) events[events.length-1].oneTwoThree = true;
  return {runs, events, batters:nbat};
}

function simulateFullGame(deck1, deck2){
  // v113: findCard() 는 ALL_CARDS 싱글턴을 그대로 돌려준다. 여기서 복제하지 않으면
  //   applySetToDeck() 의 세트 스탯 가산이 마스터 카드에 영구 누적된다
  //   (실측: 거포제철 3세트 덱으로 자동시뮬 3경기 → b131 atk 59→68).
  //   라이브 경로(05-playback toB)는 이미 복제하고 있었다.
  const _cc = c => { if(!c) return c;
    const o={...c};
    if(Array.isArray(c.pitches)) o.pitches=c.pitches.map(p=>({...p}));
    if(Array.isArray(c.recent))  o.recent=c.recent.slice();
    if(c.hitTypes instanceof Set) o.hitTypes=new Set(c.hitTypes);
    return o; };
  const toBatters = d => ({
    pitcher: _cc(typeof d.pitcher==='string' ? findCard(d.pitcher) : d.pitcher),
    batters: d.batters.map(b=> _cc(typeof b==='string' ? findCard(b) : b)).filter(Boolean),
    // v68: 불펜도 함께 전달해야 경기 중 투수교체(availBullpen)가 동작한다.
    //   기존엔 bullpen 이 누락돼 deck1.bullpen=undefined → 교체 버튼이 항상 미노출.
    bullpen: (d.bullpen||[]).map(b=> _cc(typeof b==='string' ? findCard(b) : b)).filter(Boolean),
    usedPitchers: d.usedPitchers ? d.usedPitchers.slice() : []
  });
  const d1 = toBatters(deck1);
  const d2 = toBatters(deck2);
  // v111: 편성 7장 스캔 → 세트 발동 → 카드/덱 보정 일괄 적용 (경기 시작 1회)
  [d1,d2].forEach(applySetToDeck);
  // 사이클 추적용 타구종류 집합 초기화 (경기 단위)
  [...d1.batters, ...d2.batters].forEach(b=>{ if(b) b.hitTypes = new Set(); });
  const innings = [];
  let ptr1 = 0, ptr2 = 0;
  let s1 = 0, s2 = 0;   // 누적 점수 (1팀=원정/초, 2팀=홈/말)
  const evRuns = ev => (ev.runsScored ? ev.runsScored.length : 0) + ((ev.steal && ev.steal.runScored) ? 1 : 0);
  // 우선순위 종합: 한 플레이에 1개 special (지시서 6장 규칙)
  const evalSp = (ev, bOff, bDef, off, def, isBot, inning) => {
    const gained = off - bOff;
    const walkoff = isBot && inning>=8 && gained>0 && off>def && bOff<=bDef;  // 9회말+ 끝내기 득점
    if(walkoff)                              ev.special='walkoff';
    else if(ev.loadedHR)                     ev.special='grandslam';
    else if(ev.cycleHit)                     ev.special='cycle';
    else if(ev.outcome==='홈런')             ev.special='homerun';
    else if(gained>0 && bOff!==bDef && off===def) ev.special='tie';   // 동점
    else if(ev.oneTwoThree)                  ev.special='oneTwoThree';
  };
  for(let i = 0; i < 9; i++){
    const top = simulateHalfInning(d1, d2, ptr1); ptr1 = (ptr1 + top.batters) % 4;
    for(const ev of top.events){ const b=s1; s1+=evRuns(ev); evalSp(ev, b, s2, s1, s2, false, i); }
    const bot = simulateHalfInning(d2, d1, ptr2); ptr2 = (ptr2 + bot.batters) % 4;
    for(const ev of bot.events){ const b=s2; s2+=evRuns(ev); evalSp(ev, b, s1, s2, s1, true, i); }
    innings.push({inning: i+1, top, bot});
  }
  return {innings, score1:s1, score2:s2, deck1:d1, deck2:d2};
}

// ════════════ 실시간 진행 엔진 (작전 개입) ════════════
// 1타석 시뮬 + 작전 반영. bases를 직접 갱신하고 {event, runs, isOut} 반환.
// ════ 투구 단위 판정 엔진 (v33) — 한 구씩 볼/스트라이크/파울/인플레이를 판정해 ════
//   카운트·볼넷·삼진·볼비중이 모두 투구 단위에서 emergent하게 발생. 몬테카를로로 보정:
//   동급(atk55/def55) OBP~.354 AVG~.269 BB~10% K~21% 볼~37%, 스탯 격차도 자연 반영.
const PP_COURSE = {
  '몸쪽':    { def: 2, ballAdj: 0.02, hbp:true },
  '한가운데':{ def:-3, ballAdj:-0.07, hbp:false },
  '바깥쪽':  { def: 5, ballAdj: 0.07, hbp:false }
};
const PP_COURSES = ['몸쪽','한가운데','바깥쪽'];
const ppClamp = (v,a,b)=>Math.max(a,Math.min(b,v));
// 한 구 판정: {kind:'ball'|'hbp'|'called'|'whiff'|'foul'|'inplay'}
function ppResolvePitch(atk, pdef, course, guess, balls, strikes){
  const c = PP_COURSE[course]||PP_COURSE['한가운데']; const defEff = pdef + c.def;
  const gm = guess && guess===course, gw = guess && guess!==course;
  let pBall = ppClamp(0.43 + c.ballAdj - 0.003*(defEff-55) + (strikes===2?0.06:0), 0.15, 0.66);
  if(Math.random() < pBall){
    const pChase = 0.12 + (gw?0.10:0) + (strikes===2?0.10:0);
    if(Math.random() < pChase){ const r=Math.random(); if(r<0.55) return {kind:'whiff'}; if(r<0.85) return {kind:'foul'}; return {kind:'inplay',weak:true}; }
    if(c.hbp && Math.random()<0.03) return {kind:'hbp'};
    return {kind:'ball'};
  }
  let pSwing = ppClamp(0.50 + strikes*0.12 + (gm?0.15:0) - balls*0.03, 0.20, 0.95);
  if(Math.random() >= pSwing) return {kind:'called'};
  let pWhiff = 0.10 + (gw?0.12:0) + 0.003*(defEff-55) - (gm?0.07:0);
  if(strikes===2) pWhiff *= 0.75;
  pWhiff = ppClamp(pWhiff, 0.04, 0.42);
  if(Math.random() < pWhiff) return {kind:'whiff'};
  if(Math.random() < (0.34 + (strikes===2?0.12:0))) return {kind:'foul'};
  return {kind:'inplay',weak:false};
}
// 인플레이 타구: 안타/아웃 + 종류
// v111: obAdj(출루 %p), slAdj(장타 점수) = 팀 세트 보정. 자동시뮬의 threshAdj/scoreAdj 와 같은 척도다.
function ppResolveContact(atk, pdef, course, gm, weak, obAdj, slAdj){
  const c = PP_COURSE[course]||PP_COURSE['한가운데']; const defEff = pdef + c.def; const d = atk - defEff;
  let hitP = ppClamp(0.355 + d*0.004 + (gm?0.10:0) - (weak?0.18:0) + (obAdj||0)/100, 0.14, 0.74);
  if(Math.random() >= hitP){ return {out:true, type: (Math.random()<0.52?'내야땅볼':'플라이볼')}; }
  let sc = Math.random()*100 + d*0.25 + (gm?14:0) - (weak?20:0) + (slAdj||0);
  return {out:false, type: sc<=64?'1루타':sc<=85?'2루타':sc<=93?'3루타':'홈런'};
}
// 한 타석 전체 — 결과 + 실제 투구 시퀀스(표시용).
//   getCourse(p,balls,strikes): 이 투구의 코스(투수 선택). getGuess(): 이 투구에 타자가 노린 코스(또는 null).
function ppRunAtBat(atk, pdef, getCourse, getGuess, obAdj, slAdj){
  let balls=0, strikes=0; const seq=[]; let guessHit=false;
  for(let p=0;p<24;p++){
    const course = getCourse(p, balls, strikes);
    const guess  = getGuess(p, balls, strikes);
    const gm = guess && guess===course;
    const res = ppResolvePitch(atk, pdef, course, guess, balls, strikes);
    if(res.kind==='ball'){ seq.push({course,bs:'B'}); balls++; if(balls>=4) return {outcome:'볼넷', seq, finalB:balls, finalS:strikes}; }
    else if(res.kind==='hbp'){ seq.push({course,bs:'B'}); return {outcome:'볼넷', mistake:'사구', seq, finalB:balls, finalS:strikes}; }
    else if(res.kind==='called' || res.kind==='whiff'){ seq.push({course,bs:'S',swing:res.kind==='whiff'}); strikes++; if(strikes>=3) return {outcome:'삼진', outType:'삼진', seq, finalB:balls, finalS:strikes, k:true}; }
    else if(res.kind==='foul'){ if(strikes<2){ seq.push({course,bs:'S',swing:true}); strikes++; } else seq.push({course,bs:'F',swing:true}); }
    else { const ct=ppResolveContact(atk,pdef,course,gm,res.weak,obAdj,slAdj); return {outcome: ct.out?'out':ct.type, outType: ct.out?ct.type:null, guessHit: gm && !ct.out, seq, finalB:balls, finalS:strikes, inplay:true}; }
  }
  return {outcome:'out', outType:'내야땅볼', seq, finalB:balls, finalS:strikes};
}

function simulateOneAB(batter, pitcher, bases, tactic, pitchOverride, outsBefore){
  tactic = tactic || '강공';
  outsBefore = (typeof outsBefore==='number') ? outsBefore : 0;
  const event = {batter, bases:bases.map(b=>b), tactic};
  let runs=0, isOut=false;
  // ── 투수 스태미나: 전력투구는 체력을 크게 소모 (남발 시 후반 구위 급락) ──
  if(typeof pitcher.stamina!=='number') pitcher.stamina=100;
  const powerPitch=(tactic==='전력투구');
  const _sp=pitcher.__sp||null;   // v111: 팀 세트 체력 보정 (per/power 는 음수 = 소모 감소)
  const _cost=Math.max(1, (powerPitch?16:3) + (_sp?(powerPitch?(_sp.power||0):(_sp.per||0)):0));
  pitcher.stamina=Math.max(0, pitcher.stamina-_cost);   // 기본 -3, 전력투구 -16 (이닝 회복으로 정공법은 완투 가능)
  const fatigue=Math.max(0, 45-pitcher.stamina)*0.5;   // 체력 45% 이하부터 구위 하락
  // ── 수비 작전: 고의사구 (밀어내기 출루) ──
  if(tactic==='고의사구'){
    event.outcome='볼넷'; event.intentionalWalk=true;
    if(bases[0]){ if(bases[1]){ if(bases[2]){ runs++; event.runsScored=[bases[2]]; } bases[2]=bases[1]; } bases[1]=bases[0]; }
    bases[0]=toRunner(batter);
    event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b); event.isOut=false;
    return {event, runs, isOut:false};
  }
  // 투수 유효 구위 = 기본 - 피로 + 전력투구 보너스(15)
  let pit = {...pitcher, def: Math.max(20, Math.round(pitcher.def - fatigue + (powerPitch?15:0)))};
  // ── 공격 작전: 희생번트 ──
  if(tactic==='번트'){
    const ok = rand()<75;
    event.outcome='out'; event.outType= ok?'번트':'번트실패'; isOut=true;
    if(ok){
      if(bases[2]){ runs++; event.runsScored=[bases[2]]; bases[2]=null; }
      if(bases[1]){ bases[2]=bases[1]; bases[1]=null; }
      if(bases[0]){ bases[1]=bases[0]; bases[0]=null; }
    }
    event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b); event.isOut=true;
    return {event, runs, isOut:true};
  }
  // ── 구종+코스 선택 (v2.9): 레퍼토리·코스 기반 보정 + 실투(제구 실패). 유저 수동 선택 시 집중 보너스 ──
  ensureRepertoire(pitcher);
  const plan = pitchPlan(pitcher, batter, bases, pitchOverride);
  event.pitchName = plan.pitch.type; event.pitchArch = plan.pitch.arch; event.pitchCourse = plan.course;
  event.pitchMastery = plan.pitch.mastery; event.pitchAce = !!plan.pitch.ace; event.pitchPredict = plan.predictable; event.pitchManual = plan.manual;
  pit.def = Math.max(20, Math.round(pit.def + plan.defAdj));
  // 실투 확률 = clamp(아키타입+코스+숙련도+볼배합 − 수동보너스 − (제구−60)×0.4, 3, 35)
  // ── 투구 단위 엔진으로 타석 결과 산출 (v33) ──
  //   코스 노림: tactic이 '노림_*'면 타자가 그 코스를 노린 것(타석 내내 동일 코스 노림).
  let guessCourse = null;
  if(tactic && tactic.indexOf('노림_')===0) guessCourse = tactic.slice(3);
  const hitAndRun = (tactic==='히트앤런');
  // 투수 코스: 1구는 선택/계획 코스(plan.course), 이후는 AI 변주. (STAGE2에서 유저 매구 선택으로 대체)
  const getCourse = (p)=> p===0 ? plan.course : (Math.random()<0.30?'바깥쪽':(Math.random()<0.57?'한가운데':'몸쪽'));
  const getGuess  = ()=> guessCourse;
  // v111 세트 효과: 타자 팀 출루/장타 + 상대(수비) 팀의 출루 억제
  const _obAdj = (batter.__ob||0) + (pitcher.__oppOnbase||0);
  const ab = ppRunAtBat(batter.atk, pit.def, getCourse, getGuess, _obAdj, (batter.__sl||0));
  // 실제 투구 시퀀스/최종 카운트(표시용) — playEvent가 우선 사용.
  event._realSeq = ab.seq; event._realFinalB = ab.finalB; event._realFinalS = ab.finalS;
  const guessHit  = !!ab.guessHit;
  const guessMiss = !!guessCourse && !guessHit;
  event.guessCourse = guessCourse; event.guessHit = guessHit; event.guessMiss = guessMiss;

  // ── 볼넷/사구 ──
  if(ab.outcome==='볼넷'){
    if(ab.mistake==='사구') event.mistake='사구';
    if(bases[0]){ if(bases[1]){ if(bases[2]){ runs++; event.runsScored=[bases[2]]; } bases[2]=bases[1]; } bases[1]=bases[0]; }
    bases[0]=toRunner(batter);
    event.outcome='볼넷'; event.isOut=false;
    event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b);
    return {event, runs, isOut:false};
  }
  // ── 아웃(삼진/내야땅볼/플라이볼) — 히트앤런·실책·역효과 처리 ──
  if(ab.outcome==='out' || ab.outcome==='삼진'){
    const outType = ab.outType || '삼진';
    // 히트앤런: 주자 보내기 시도 — 아웃을 가끔 안타로 전환
    if(hitAndRun && rand()<28){
      const h=applyHit(bases,batter,'1루타'); runs+=h.runs; event.runsScored=h.scored;
      event.outcome='1루타'; event.isOut=false;
      event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b);
      return {event, runs, isOut:false};
    }
    // 실책 → 출루 (v211: ERROR_RATE)
    if(Math.random() < (ERROR_RATE + ((batter&&batter.__oppErr)||0))){
      event.error=true; event.errorType=rollErrorType();
      event.outType=outType;
      const h=applyHit(bases,batter,'1루타'); runs+=h.runs; event.runsScored=h.scored;
      event.outcome='실책'; event.isOut=false;
      event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b);
      return {event, runs, isOut:false};
    }
    event.outType=outType; isOut=true;
    // 히트앤런 역효과(주자 미리 출발): 내야땅볼 병살 / 삼진 시 도루자
    if(hitAndRun && bases[0]){
      // v213 [#28]: 라이브 경로와 같은 아웃 가드(2아웃에서는 추가 아웃이 성립하지 않는다).
      if(outType==='내야땅볼' && outsBefore<2 && rand()<55){ event.doublePlay=true; bases[0]=null; event.extraOut=true;
        runs += applyDpRunnerPlays(bases, outsBefore, event); }   // v165
      else if(outType==='삼진' && outsBefore<2 && rand()<40){ event.caughtStealing=true; bases[0]=null; event.extraOut=true; }
    } else if(tryTriplePlay(bases, outsBefore, outType, ()=>rand()/100)){
      /* v161: 삼중살(자동 시뮬 경로). 라이브와 같은 조건·확률을 쓴다.
         이 분기가 없으면 스킵·AI 대전에서는 삼중살이 절대 나오지 않는다. */
      event.doublePlay=true; event.triplePlay=true;
      event.extraOut=true; event.extraOut2=true;
      bases[0]=null; bases[1]=null;
    } else if(outType==='내야땅볼' && bases[0] && outsBefore<2 && rand() < (28 + ((pitcher&&pitcher.__ownDP)||0))){
      // v68: 일반 병살(6-4-3 등) — 1루 주자 포스아웃 + 타자 1루 아웃.
      // v165: 무사 병살이면 3루주자 득점(타점 없음)·2루주자 3루 진루(applyDpRunnerPlays).
      event.doublePlay=true; event.extraOut=true; bases[0]=null;
      runs += applyDpRunnerPlays(bases, outsBefore, event);
    } else {
      // v68: 일반 아웃 — 실제 야구 룰대로 주자 진루/득점(내야땅볼 포스진루·타점, 플라이 희생플라이)
      const adv = advanceRunnersOnOut(bases, outType, outsBefore, event);
      if(adv.runs){ runs += adv.runs; event.runsScored = (event.runsScored||[]).concat(adv.scored); }
        // v160: 아웃 상황의 주자 진루 결과를 연출에 전달한다(포스·희생플라이·태그업).
        if(adv.advanced && adv.advanced.length) event.advances = adv.advanced;
    }
    event.outcome='out'; event.isOut=true;
    event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b);
    return {event, runs, isOut:true};
  }
  // ── 안타(1·2·3루타/홈런) ──
  {
    const oc = ab.outcome;
    const h=applyHit(bases,batter,oc); runs+=h.runs; event.runsScored=h.scored; event.basesAfterHit=bases.map(b=>b);
    event.finalBases=bases.map(b=>b); event.outcome=oc; event.isOut=false;
    if(oc==='홈런' && event.bases[0]&&event.bases[1]&&event.bases[2]) event.loadedHR=true;
    if(!batter.hitTypes) batter.hitTypes=new Set();
    const CYC=['1루타','2루타','3루타','홈런']; const was=CYC.every(hh=>batter.hitTypes.has(hh));
    batter.hitTypes.add(oc);
    if(!was && CYC.every(hh=>batter.hitTypes.has(hh))) event.cycleHit=true;
    return {event, runs, isOut:false};
  }
}

// 실시간 특별메시지 판정 (우선순위, 점수 누적 기반)
function evalSpecialLive(ev, bOff, bDef, off, def, isBot, inning){
  const gained=off-bOff;
  const walkoff = isBot && inning>=8 && gained>0 && off>def && bOff<=bDef;
  if(walkoff) ev.special='walkoff';
  else if(ev.loadedHR) ev.special='grandslam';
  else if(ev.cycleHit) ev.special='cycle';
  else if(ev.outcome==='홈런') ev.special='homerun';
  else if(gained>0 && bOff!==bDef && off===def) ev.special='tie';
  else if(ev.oneTwoThree) ev.special='oneTwoThree';
  else if(ev.triplePlay) ev.special='triplePlay';   // v161: 병살보다 우선
  else if(ev.doublePlay) ev.special='doublePlay';
}

// ════ 도루 시스템 (v2.4) ════

// 견제 미니게임 — 사용자 수비 시 등장하는 연타 미니게임
// 시간 제한 1.5초, 목표 연타 수 = ceil(5 + spd × 0.08) → spd 30:7회, spd 60:10회, spd 90:12회
// Promise<boolean> — 사용자 승리(견제사 성공) 시 true, 패배(도루 성공) 시 false
// 견제 미니게임 — 도루 사인 멘트 + 컷씬 + 카운트다운 + 연타
// 난이도(목표 연타 수) = clamp(round(7 + (주자 주력 − 투수 방어력) × 0.08), 4, 13)
//   빠른 주자 vs 약한 투수 → 목표↑(견제 어려움) / 느린 주자 vs 강한 투수 → 목표↓(견제 쉬움)
// Promise<boolean> — 사용자 승리(견제사) 시 true, 패배(도루 성공) 시 false
// 미니게임 캔버스에 스프라이트 시트 프레임 1장을 그린다(앵커=발밑 중앙).
function mgDrawFrame(ctx, src, fr, cx, by, scale, flip, rot){
  src=packTexture(fr)||src;
  if(!src?.complete || !src.naturalWidth || !fr) return;
  flip=false; // Keep throwing/glove handedness from the approved artwork.
  scale*=fr.scale||1;   // v247: V8.5 프레임 배율
  const dw=fr.w*scale, dh=fr.h*scale;
  ctx.save(); ctx.translate(cx,by); if(rot)ctx.rotate(rot); if(flip)ctx.scale(-1,1);
  ctx.imageSmoothingEnabled=true;
  ctx.imageSmoothingQuality="medium";
  ctx.drawImage(src, fr.x,fr.y,fr.w,fr.h, -(fr.pivot?.[0]??fr.w/2)*scale, -(fr.pivot?.[1]??fr.h)*scale, dw, dh);
  ctx.restore();
}
const PICKOFF_BG_SRC = 'assets/pickoff-bg.jpg';   // v94: 26KB base64 인라인(35,747자 한 줄) → 파일 참조. merge.py 가 병합본에만 인라인한다.
let PICKOFF_BG=null;
(function(){ try{
    if(typeof C9Load !== 'undefined'){ const e = C9Load.entry(PICKOFF_BG_SRC, 5, false, 'game'); e.im.addEventListener('load', ()=>{ PICKOFF_BG = e.im; }); return; }   // v237: 경기 몫 큐(로비 뒤 · 다시 받기)
    const im=new Image(); im.onload=()=>{PICKOFF_BG=im;}; im.src=PICKOFF_BG_SRC; }
  catch(e){ /* 로드 실패 시 PICKOFF_BG=null 로 남고 견제 장면은 단색 배경으로 그려진다 */ } })();

async function pickoffMinigame(runner, fromBase, battery){
  try{ if(typeof SFX!=='undefined') SFX.play('mgStart'); }catch(e){}
  battery=(typeof battery==='number')?battery:60;
  const spd=(runner && typeof runner.spd==='number')?runner.spd:55;
  const adv=battery-spd;
  const zone=Math.max(0.14,Math.min(0.42, 0.27+adv*0.0035));
  const speed=Math.max(0.55,Math.min(1.7, 1.02-adv*0.0090));
  const aimLimit=3800;
  return await new Promise(resolve=>{
    const overlay=document.createElement('div'); overlay.id='pickoff-mg';
    overlay.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.92);z-index:9999;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:monospace;color:#fff;user-select:none;padding:16px;text-align:center';
    overlay.innerHTML=`
      <div style="font-size:1.35rem;font-weight:900;color:#2fb6ff;text-shadow:0 0 14px #1a6cc0;margin-bottom:2px">🎯 도루 저지 — 견제 송구!</div>
      <div id="po-state" style="font-size:.95rem;font-weight:800;color:#ffd700;margin-bottom:8px;height:1.2em">주자 도루 시도! 견제로 잡아라!</div>
      <canvas id="po-cv" width="440" height="210" style="width:min(440px,92vw);height:auto;image-rendering:auto;background:#0d1420;border:2px solid #333;border-radius:8px"></canvas>
      <div style="width:min(440px,92vw);height:7px;background:#1b2230;border:1px solid #38445e;border-radius:4px;margin:8px auto 0;overflow:hidden"><div id="po-tbar" style="height:100%;width:100%;background:linear-gradient(90deg,#ff5252,#ffd24a);transition:width 80ms linear"></div></div>
      <div style="font-size:.74rem;color:#7d8ca5;margin:5px 0 2px">견제 타이밍 <span id="po-tnum" style="color:#ffd24a">3.8s</span></div>
      <div style="width:min(440px,92vw);height:28px;background:#1b2230;border:2px solid #38445e;border-radius:7px;margin:2px auto 0;position:relative;overflow:hidden">
        <div id="po-zone" style="position:absolute;top:0;bottom:0;background:linear-gradient(180deg,#1f7a3a,#2bd06a);opacity:.9"></div>
        <div id="po-core" style="position:absolute;top:0;bottom:0;background:#ffd700"></div>
        <div id="po-mark" style="position:absolute;top:-3px;bottom:-3px;width:5px;background:#fff;box-shadow:0 0 10px #fff;border-radius:2px"></div>
      </div>
      <div id="po-tap" style="width:min(360px,88vw);height:84px;background:linear-gradient(135deg,#2d8bdf,#23c0a0);border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:1.3rem;font-weight:900;color:#fff;cursor:pointer;box-shadow:0 6px 16px rgba(45,139,223,.5);touch-action:manipulation;margin-top:8px">⚡ 탭해서 견제!</div>`;
    document.body.appendChild(overlay);
    const cv=overlay.querySelector('#po-cv'), ctx=cv.getContext('2d'); const W=cv.width,H=cv.height;
    const stEl=overlay.querySelector('#po-state'), tapEl=overlay.querySelector('#po-tap'), tbarEl=overlay.querySelector('#po-tbar'), tnumEl=overlay.querySelector('#po-tnum');
    const zoneEl=overlay.querySelector('#po-zone'), coreEl=overlay.querySelector('#po-core'), markEl=overlay.querySelector('#po-mark');
    const zStart=0.5-zone/2, coreW=zone*0.34;
    zoneEl.style.left=(zStart*100)+'%'; zoneEl.style.width=(zone*100)+'%';
    coreEl.style.left=((0.5-coreW/2)*100)+'%'; coreEl.style.width=(coreW*100)+'%';
    let m=0,dir=1,done=false,raf=0,phase='aim',anim=0,outcome=null; const start=Date.now(); let lead=0;
    const MOUND={x:220,y:114}, B1={x:366,y:114}, FB={x:384,y:108};
    const FR=(k,i)=>(SPRITE_FR[k]||[])[i];
    const endResolve=(val)=>{ if(done)return; done=true; _pendingSkipResolve=null; cancelAnimationFrame(raf); document.removeEventListener('keydown',onKey); setTimeout(()=>{ overlay.remove(); resolve(val); }, val? 700:760); };
    _pendingSkipResolve=()=>{ if(done)return; done=true; _pendingSkipResolve=null; cancelAnimationFrame(raf); document.removeEventListener('keydown',onKey); overlay.remove(); resolve(false); };
    function judge(){ if(done||phase!=='aim')return; phase='throw'; const inZ=m>=zStart&&m<=zStart+zone; const inC=Math.abs(m-0.5)<=coreW/2; outcome=inC?'perfect':inZ?'out':'safe'; anim=0; }
    const onTap=(e)=>{ if(e&&e.preventDefault)e.preventDefault(); judge(); };
    tapEl.addEventListener('mousedown',onTap); tapEl.addEventListener('touchstart',onTap,{passive:false});
    const onKey=(e)=>{ if(e.code==='Space') onTap(e); }; document.addEventListener('keydown',onKey);
    function field(){
      ctx.clearRect(0,0,W,H);
      if(PICKOFF_BG&&PICKOFF_BG.complete) ctx.drawImage(PICKOFF_BG,0,0,W,H); else { ctx.fillStyle='#243a28'; ctx.fillRect(0,0,W,H); }
      ctx.fillStyle='rgba(0,0,0,.14)'; ctx.fillRect(0,0,W,H);
      ctx.strokeStyle='rgba(255,225,120,.55)'; ctx.lineWidth=2; ctx.beginPath(); ctx.arc(B1.x,B1.y,15,0,6.28); ctx.stroke(); ctx.lineWidth=1;
    }
    function frame(){
      if(done) return;
      field();
      if(phase==='aim'){
        const remain=Math.max(0, aimLimit-(Date.now()-start));
        if(tbarEl) tbarEl.style.width=(remain/aimLimit*100)+'%';
        if(tnumEl) tnumEl.textContent=(remain/1000).toFixed(1)+'s';
        m+=dir*speed*0.013; if(m>=1){m=1;dir=-1;} if(m<=0){m=0;dir=1;}
        markEl.style.left='calc('+(m*100)+'% - 2px)';
        lead=Math.min(1,(Date.now()-start)/2400);
        const rx=B1.x-8-lead*40+Math.sin((Date.now()-start)/180)*3, ry=B1.y-4-lead*28;
        const near=m>=zStart&&m<=zStart+zone;
        stEl.textContent=near?'지금! 견제 송구!':'주자가 리드를 벌린다…'; stEl.style.color=near?'#2bd06a':'#ffd700';
        mgDrawFrame(ctx, SPRITES, FR('f_idle',0), FB.x,FB.y, 0.52, false, 0);
        /* v244 [검토 4차 — runner-2 의 리드 쪽] 리드 셀이 FR('b_run',0) = 아래(DOWN)로 고정이라 왼쪽 위(2루 쪽)로 벌어지며 뒷걸음쳤다 — 가는 방향의 셀 */
        mgDrawFrame(ctx, (SPRITES_RED||SPRITES), FR('b_run', dirOf(-40,-28)), rx,ry, 0.46, true, 0);
        mgDrawFrame(ctx, SPRITES, FR('p_idle',0), MOUND.x,MOUND.y, 0.58, true, 0);
        ctx.strokeStyle='rgba(255,255,255,.35)'; ctx.setLineDash([3,3]); ctx.beginPath(); ctx.moveTo(B1.x-4,B1.y-2); ctx.lineTo(rx+6,ry-2); ctx.stroke(); ctx.setLineDash([]);
        if(remain<=0){ ctx.font='bold 26px monospace';ctx.textAlign='center';ctx.fillStyle='#7fd0ff';ctx.fillText('도루 성공!',220,40);ctx.textAlign='start'; endResolve(false); return; }
        raf=requestAnimationFrame(frame); return;
      }
      anim+=0.05; const t=Math.min(1,anim);
      mgDrawFrame(ctx, SPRITES, FR('f_idle',0), FB.x,FB.y, 0.52, false, 0);
      const rbx=B1.x-8-lead*40, rby=B1.y-4-lead*28, rx=rbx+(B1.x-2-rbx)*Math.min(1,t*1.3), ry=rby+(B1.y-rby)*Math.min(1,t*1.3);
      /* v244 [검토 runner-2 — 36차 '1루로 복귀할 때 뒷걸음'] 귀루 셀이 FR('b_slide',4) = 위(UP · 2루 쪽)로 고정이라 오른쪽 아래 1루로 돌아오며 뒷걸음쳤다 — 가는 방향(리드 지점 → 1루)의 셀 */
      const rdir=dirOf(B1.x-2-rbx, B1.y-rby);
      mgDrawFrame(ctx, (SPRITES_RED||SPRITES), FR('b_slide', rdir==null?1:rdir), rx,ry, 0.46, false, 0);
      if(t<0.18) mgDrawFrame(ctx, SPRITES, FR('p_idle',0), MOUND.x,MOUND.y, 0.58, true, 0);
      else mgDrawFrame(ctx, SPRITES, FR('p_throw',2), MOUND.x,MOUND.y, 0.58, true, 0);
      if(t>=0.2){ const tt=(t-0.2)/0.8; const bx=MOUND.x+(B1.x-MOUND.x)*tt, by=(MOUND.y-38)+((B1.y)-(MOUND.y-38))*tt-Math.sin(tt*Math.PI)*32;
        ctx.strokeStyle='rgba(255,255,255,.35)'; ctx.beginPath(); ctx.moveTo(MOUND.x,MOUND.y-38); ctx.lineTo(bx,by); ctx.stroke();
        ctx.fillStyle='#fff'; ctx.beginPath(); ctx.arc(bx,by,5,0,6.28); ctx.fill(); }
      if(t>=1){
        ctx.font='bold 30px monospace'; ctx.textAlign='center';
        if(outcome==='safe'){ ctx.fillStyle='#7fd0ff'; ctx.fillText('SAFE',B1.x,B1.y-34); } else { ctx.fillStyle='#ffd24a'; ctx.fillText('OUT!',B1.x,B1.y-34); }
        ctx.textAlign='start'; endResolve(outcome!=='safe'); return;
      }
      raf=requestAnimationFrame(frame);
    }
    raf=requestAnimationFrame(frame);
  });
}

// ════════════ 벤치클리어링 (사구 발생 시 확률 발동) + 사기 시스템 ════════════
// 팀 스탯 총합: 투수 def + 타자 atk 합. 유저캐는 배치 슬롯(투수/타자)의 스탯만 자동 반영.
function teamStatSum(deck){
  if(!deck) return 0;
  const p = (typeof deck.pitcher==='string') ? findCard(deck.pitcher) : deck.pitcher;
  let s = (p && typeof p.def==='number') ? p.def : 0;
  for(const b of (deck.batters||[])){ const c = (typeof b==='string')?findCard(b):b; if(c && typeof c.atk==='number') s += c.atk; }
  return s;
}
function moraleAtkBuff(){ const s=(G.morale&&G.morale.s1)||0; return s*5; }   // 사기 1단계 = atk±5
function moraleDefBuff(){ const s=(G.morale&&G.morale.s1)||0; return s*3; }   // 사기 1단계 = def±3
function updateMoraleHUD(){
  let el=document.getElementById('morale-badge');
  const s=(G.morale&&G.morale.s1)||0;
  if(!el){ el=document.createElement('div'); el.id='morale-badge';
    el.style.cssText='position:fixed;top:6px;left:50%;transform:translateX(-50%);z-index:60;font-family:monospace;font-weight:900;font-size:.78rem;padding:3px 12px;border-radius:12px;cursor:pointer;display:none;box-shadow:0 2px 8px rgba(0,0,0,.4)';
    el.addEventListener('click', showMoraleTip);
    document.body.appendChild(el); }
  // 경기 중이 아니면(결과/로비 등) 배지·툴팁 모두 제거 — 종료 후 잔존 방지
  if(s===0 || !gamePlaying){ el.style.display='none'; hideMoraleTip(); return; }
  el.style.display='block';
  el.textContent=(s>0?'🔥 사기충천 +':'💧 사기저하 ')+s+' ⓘ';
  el.style.background=s>0?'rgba(255,80,40,.9)':'rgba(60,120,220,.9)'; el.style.color='#fff';
}
// 사기 배지 클릭 → 현재 적용 중인 효과를 툴팁으로 표시
function hideMoraleTip(){ const t=document.getElementById('morale-tip'); if(t) t.remove(); }
function showMoraleTip(){
  const ex=document.getElementById('morale-tip'); if(ex){ ex.remove(); return; }   // 토글
  const s=(G.morale&&G.morale.s1)||0; if(!s || !gamePlaying) return;
  const atk=s*5, def=s*3, up=s>0;
  const t=document.createElement('div'); t.id='morale-tip';
  t.style.cssText='position:fixed;top:32px;left:50%;transform:translateX(-50%);z-index:61;font-family:monospace;font-size:.72rem;line-height:1.55;background:rgba(8,14,28,.97);border:2px solid '+(up?'#ff6b3d':'#4a90e2')+';border-radius:10px;padding:9px 12px;color:#dfe9ff;box-shadow:0 6px 20px rgba(0,0,0,.6);max-width:min(300px,86vw);cursor:pointer';
  t.innerHTML=
    '<div style="font-weight:900;color:'+(up?'#ffb37a':'#9ecbff')+';margin-bottom:5px">'
      +(up?'🔥 사기충천':'💧 사기저하')+' '+(s>0?'+':'')+s+'단계</div>'
    +'<div>· 우리 공격: 타자 <b style="color:'+(atk>=0?'#86efac':'#ff9b9b')+'">atk '+(atk>=0?'+':'')+atk+'</b></div>'
    +'<div>· 우리 수비: 투수 <b style="color:'+(def>=0?'#86efac':'#ff9b9b')+'">def '+(def>=0?'+':'')+def+'</b></div>'
    +'<div style="margin-top:5px;color:#8fa3c4;font-size:.94em">벤치클리어링 결과로 발생. 경기 종료까지 유지됩니다.</div>';
  t.addEventListener('click', hideMoraleTip);
  document.body.appendChild(t);
  setTimeout(()=>{ hideMoraleTip(); }, 6000);   // 자동 소멸
}
async function benchBanner(win){
  try{ if(typeof SFX!=='undefined') SFX.play('brawl'); }catch(e){}
  const b=document.createElement('div');
  b.style.cssText='position:fixed;inset:0;z-index:9998;display:flex;align-items:center;justify-content:center;pointer-events:none;font-family:monospace';
  b.innerHTML=`<div style="font-size:2.3rem;font-weight:900;color:${win?'#ffd24a':'#bcd4ff'};text-shadow:0 0 22px ${win?'#ff7a2a':'#3a7adf'}">${win?'🔥 사기충천!':'💧 사기저하…'}</div>`;
  document.body.appendChild(b); await sleep(Math.max(500, 900/gameSpeed)); b.remove();
}
// 연타 줄다리기 — advantage(우리 스탯합 − 상대 스탯합)로 상대가 미는 속도 결정.
//   pos −1(완전 밀림=패) ~ +1(완전 밀어냄=승). 우리가 강하면 상대 push↓. 유효 탭 초당 8회 상한(기기 우위 제거).
// Promise<boolean> — 우리가 밀어내면 true.
async function benchClearMinigame(advantage){
  return await new Promise(resolve=>{
    const overlay=document.createElement('div'); overlay.id='bench-mg';
    overlay.style.cssText='position:fixed;inset:0;background:rgba(0,0,0,.92);z-index:9999;display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:monospace;color:#fff;user-select:none;padding:18px;text-align:center';
    overlay.innerHTML=`
      <div style="font-size:1.5rem;font-weight:900;color:#ff5252;text-shadow:0 0 16px #ff2020;margin-bottom:2px">⚔️ 벤치클리어링!</div>
      <div id="bc-state" style="font-size:1rem;font-weight:800;color:#ffd700;margin-bottom:10px;height:1.2em">난투극 발생!</div>
      <canvas id="bc-cv" width="440" height="200" style="width:min(440px,92vw);height:auto;image-rendering:auto;background:#10141c;border:2px solid #333;border-radius:8px"></canvas>
      <div style="width:min(440px,92vw);height:16px;background:#222;border:2px solid #444;border-radius:8px;margin:10px 0 4px;position:relative;overflow:hidden">
        <div id="bc-bar" style="position:absolute;top:0;bottom:0;left:50%;width:0%;background:linear-gradient(90deg,#22c55e,#86efac);transition:all 60ms"></div>
        <div style="position:absolute;left:50%;top:-2px;bottom:-2px;width:2px;background:#fff;opacity:.5"></div>
      </div>
      <div style="display:flex;justify-content:space-between;width:min(440px,92vw);font-size:.72rem;color:#9ab;margin-bottom:8px"><span>🔵 우리</span><span id="bc-time">4.0s</span><span>상대 🔴</span></div>
      <div id="bc-tap" style="width:min(320px,86vw);height:96px;background:linear-gradient(135deg,#ff5252,#ff8800);border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:1.4rem;font-weight:900;color:#000;cursor:pointer;box-shadow:0 6px 16px rgba(255,80,80,.5);touch-action:manipulation">👊 연타로 밀어내라!</div>`;
    document.body.appendChild(overlay);
    const cv=overlay.querySelector('#bc-cv'), ctx=cv.getContext('2d'); const W=cv.width, H=cv.height;
    const stateEl=overlay.querySelector('#bc-state'), barEl=overlay.querySelector('#bc-bar'), timeEl=overlay.querySelector('#bc-time'), tapEl=overlay.querySelector('#bc-tap');
    let pos=Math.max(-0.15,Math.min(0.15,advantage*0.003));
    const aiPush=0.29*(1-Math.max(-0.6,Math.min(0.6,advantage/120)));
    const tapPower=0.10, duration=4000;
    let tapWin=[], done=false, raf=0; const start=Date.now();
    const items=[];
    /* v198: 난투는 선수들이 사방을 보고 뒤엉키는 장면이다. 8명이 **서로 다른 8방향**을 보게 해
       승인 팩의 8방향 기준 시트(타자·야수·투수·포수 anchor)를 한 장도 남기지 않고 쓴다.
       (v197 은 5명이 같은 방향 2~3장만 써서 batter_anchor 8장 중 6장이 어디에서도 안 쓰였다.) */
    const bodies=[];
    const _bkinds=['b_idle','f_idle','p_idle','c_idle'];
    for(let i=0;i<8;i++) bodies.push({k:_bkinds[i%_bkinds.length], i:i, red:(i%2===1)});
    const slotX=[-74,-53,-32,-11,10,31,52,73];
    const ph=[0,1.2,2.5,3.7,5.0,0.6,1.9,4.4], flip=[0,0,0,0,0,0,0,0];
    const sp=[1.7,2.0,1.5,2.3,1.85,1.6,2.1,1.75];
    const angB=[-0.62,-0.45,-0.26,-0.09,0.09,0.26,0.45,0.62];
    const finish=(win)=>{ if(done)return; done=true; _pendingSkipResolve=null; cancelAnimationFrame(raf); document.removeEventListener('keydown',onKey); overlay.remove(); resolve(win); };
    _pendingSkipResolve=()=>finish(advantage>=0);
    const onTap=(e)=>{ if(e&&e.preventDefault)e.preventDefault(); if(done)return;
      tapEl.style.transform='scale(0.96)'; setTimeout(()=>{if(tapEl)tapEl.style.transform='scale(1)';},45);
      const now=Date.now(); tapWin.push(now); tapWin=tapWin.filter(t=>now-t<1000);
      const rate=tapWin.length; const eff=rate<=8?tapPower:tapPower*Math.max(0.4,8/rate);
      pos=Math.min(1,pos+eff);
      if(Math.random()<0.5) items.push(mkItem());
    };
    tapEl.addEventListener('mousedown',onTap); tapEl.addEventListener('touchstart',onTap,{passive:false});
    const onKey=(e)=>{ if(e.code==='Space') onTap(e); }; document.addEventListener('keydown',onKey);
    function mkItem(){ const k=['ball','cap','glove'][Math.floor(Math.random()*3)]; return {k,x:0,y:-46,vx:(Math.random()-0.5)*3.6,vy:-(2.6+Math.random()*2.2),rot:Math.random()*6.28,vr:(Math.random()-0.5)*0.4,life:1}; }
    function dBall(r){ ctx.fillStyle='#fff'; ctx.beginPath(); ctx.arc(0,0,r,0,6.28); ctx.fill(); ctx.strokeStyle='#e23'; ctx.lineWidth=1; ctx.beginPath(); ctx.arc(-r*0.5,0,r*1.1,-0.7,0.7); ctx.stroke(); }
    function dCap(s){ ctx.fillStyle='#2d6cdf'; ctx.beginPath(); ctx.arc(0,0,s,Math.PI,0); ctx.fill(); ctx.fillRect(0,-1,s*1.6,2); }
    function dGlove(s){ ctx.fillStyle='#8a5a2b'; ctx.beginPath(); ctx.arc(0,0,s,0,6.28); ctx.fill(); ctx.fillStyle='#6e4420'; ctx.fillRect(-s,-s*0.3,s*0.6,s*1.3); }
    function puff(cx,cy,n,rad,t,seed){ ctx.fillStyle='rgba(228,223,208,.93)'; for(let i=0;i<n;i++){ const a=i/n*6.28; const rr=rad+Math.sin(t*6+i+seed)*7; ctx.beginPath(); ctx.arc(cx+Math.cos(a)*rr, cy+Math.sin(a)*rr*0.42, 15+Math.sin(t*8+i+seed)*3,0,6.28); ctx.fill(); } }
    function frame(){
      if(done) return;
      const t=(Date.now()-start)/1000, remain=Math.max(0,duration-(Date.now()-start));
      pos=Math.max(-1,Math.min(1,pos-aiPush/60));
      const win=pos>0.02, lose=pos<-0.02;
      stateEl.textContent = win?'밀어낸다! 우세!' : lose?'밀린다! 열세!' : '팽팽하다!';
      stateEl.style.color = win?'#86efac' : lose?'#ff6b6b' : '#ffd700';
      const pct=Math.abs(pos)*50; barEl.style.width=pct+'%'; barEl.style.left=pos>=0?'50%':(50-pct)+'%';
      barEl.style.background = pos>=0?'linear-gradient(90deg,#22c55e,#86efac)':'linear-gradient(90deg,#ff5252,#ff9b9b)';
      timeEl.textContent=(remain/1000).toFixed(1)+'s';
      ctx.clearRect(0,0,W,H);
      ctx.fillStyle='rgba(40,90,200,.10)'; ctx.fillRect(0,0,W/2,H);
      ctx.fillStyle='rgba(200,40,40,.10)'; ctx.fillRect(W/2,0,W/2,H);
      ctx.strokeStyle='rgba(255,255,255,.18)'; ctx.beginPath(); ctx.moveTo(W/2,0); ctx.lineTo(W/2,H); ctx.stroke();
      const cx=W/2+pos*(W*0.30), bandY=H*0.60;
      puff(cx,bandY-2,9,46,t,0);
      for(let i=0;i<bodies.length;i++){ const emerge=Math.sin(t*sp[i]*2.4+ph[i])*0.5+0.5; const ang=angB[i]+pos*0.55; const jx=Math.sin(t*5+ph[i])*3; const ox=Math.sin(ang)*emerge*40, oy=Math.cos(ang)*emerge*52; const bx=cx+slotX[i]+jx+ox, by=bandY+34-oy; const sh=0.52+emerge*0.12; const bd=bodies[i]; const fr=(SPRITE_FR[bd.k]||[])[bd.i]; mgDrawFrame(ctx, (bd.red&&SPRITES_RED)?SPRITES_RED:SPRITES, fr, bx, by, sh, flip[i], ang*0.6); }
      puff(cx,bandY+16,12,54,t,3.1);
      ctx.fillStyle='rgba(228,223,208,.95)'; ctx.beginPath(); ctx.arc(cx,bandY+10,32,0,6.28); ctx.fill();
      if(Math.sin(t*16)>0.5){ ctx.fillStyle='#ffe066'; ctx.font='bold 24px monospace'; ctx.fillText('✶',cx-34+Math.sin(t*30)*6,bandY-30); ctx.fillText('✶',cx+26+Math.cos(t*24)*6,bandY-20); }
      ctx.fillStyle='#fff'; ctx.font='bold 13px monospace'; if(Math.sin(t*9)>0)ctx.fillText('어이!',cx-64,bandY-34); if(Math.cos(t*7)>0.3)ctx.fillText('붙어!',cx+34,bandY-40);
      for(const it of items){ it.x+=it.vx; it.y+=it.vy; it.vy+=0.16; it.rot+=it.vr; it.life-=0.012; ctx.save(); ctx.translate(cx+it.x,bandY+it.y+30); ctx.rotate(it.rot); ctx.globalAlpha=Math.max(0,it.life); if(it.k==='ball')dBall(5.5); else if(it.k==='cap')dCap(7.5); else dGlove(6.5); ctx.restore(); ctx.globalAlpha=1; }
      for(let i=items.length-1;i>=0;i--){ if(items[i].life<=0 || bandY+items[i].y+30>H+20) items.splice(i,1); }
      if(pos>=1){ finish(true); return; }
      if(pos<=-1){ finish(false); return; }
      if(remain<=0){ finish(pos>=0); return; }
      raf=requestAnimationFrame(frame);
    }
    raf=requestAnimationFrame(frame);
  });
}

// 벤치클리어링 통합 처리: 스탯차로 유불리 → 미니게임(또는 자동) → 사기 ±1단계 적용
// v60: 벤치클리어링 진입 연출.
//   ① 투수 클로즈업 → ② 투수·타자가 한 화면에 담기도록 줌아웃(구도 변경)
//   ③ [동시] 붉은 화면 점멸 + 상단(좌→우)·하단(우→좌) 워닝테이프 + 중앙 경고 텍스트 점멸
//   → 이후 기존 benchClearMinigame(연타 줄다리기)로 진입.
async function benchClearWarning(){
  try{ if(typeof SFX!=='undefined') SFX.play('warn2',{gain:0.95}); }catch(e){}
  if(gameSkipped || inningSkip || !cvW) return;
  const P = SC.fielders && SC.fielders.pitcher;
  if(P){
    // ① 투수를 비춘다
    /* v215 [사용자 지시]: camLegacy(2.0) = 2.0 × CAM_IDLE_ZOOM/CAMERA_BASE_REF_ZOOM
       = 2.0 × 1.50/1.25 = **2.40** 이었다. 게임에서 유일하게 2.28 을 넘는 값이고
       선언된 ZOOM_MAX(2.00)보다도 높다(ZOOM_MAX 는 userZoom 에만 건다).
       A급 실책 클로즈업(camLegacy(1.9) = 2.28)에 맞춰 최대 배율을 하나로 둔다.
       기본 시점(1.50) 초과폭이 0.90 → 0.78 로 13.3% 줄어든다.
       ⚠ 투수가 화면에 담기는지는 줌이 아니라 tweenCamera 의 고정점(fx,fy)이 정한다 —
         2.28 에서도 투수·타자 모두 프레임 안이다. */
    tweenCamera(typeof camLegacy==='function'?camLegacy(1.9):1.9, TX(P.x), TY(P.y) - cvH*0.02, 300);
    await sleep(Math.max(180, 560/gameSpeed));
    // ② 공을 던진 뒤 — 투수와 타자가 한 화면에 담길 만큼만 줌아웃
    const bx = TX(SC.batter.x), by = TY(SC.batter.y);
    const fx = (TX(P.x)+bx)*0.5, fy = (TY(P.y)+by)*0.5;
    const dy = Math.abs(by - fy);
    const legacyZ = Math.max(1.15, Math.min(1.7, dy>1 ? (cvH*0.30)/dy : 1.7));
    const z = (typeof camLegacy==='function') ? camLegacy(legacyZ) : legacyZ;
    tweenCamera(z, fx, fy, 420);
  }
  // ③ 경고 연출 (전부 동시 진행)
  const host = document.getElementById('s-game') || document.body;
  const ov = document.createElement('div');
  ov.id = 'bc-warn';
  ov.innerHTML = '<div class="bcw-flash"></div>'
               + '<div class="bcw-tape bcw-top"></div>'
               + '<div class="bcw-tape bcw-bot"></div>'
               + '<div class="bcw-text">벤치클리어링<br>경고</div>';
  host.appendChild(ov);
  await sleep(Math.max(650, 1700/gameSpeed));
  ov.remove();
  /* ══ v215 [사용자 지시 ⑩] 경고가 끝나면 **기본 시점으로 돌아온다** ═══════════════
     [실측] 사구 → 벤치클리어링에서 기본 시점을 **8.05초** 벗어나 있었다(최대 240%).
       ① 첫 줌이 camLegacy(2.0) = **2.40** 이었다(v215 에서 1.9 = 2.28 로 낮췄다).
       ② 그 뒤 `camLegacy(1.7)` = **2.04** 로 내려앉은 채 **미니게임 4.8초 내내 고정**됐다.
          미니게임 패널이 화면을 덮는 동안이라 그 배율이 보여 줄 값도 없는데,
          패널이 닫히는 순간 확대된 필드가 그대로 노출된다.
     [고침] 경고가 끝나는 곳에서 되돌린다. 미니게임은 기본 시점 위에서 돌고,
       패널이 닫혀도 화면이 그대로다.
     ⚠ 미니게임 **뒤**로 옮기면 안 된다 — 패널이 덮고 있는 동안 되돌려야
       사용자가 줌 전환 자체를 보지 않는다. */
  try{ if(typeof camToIdle==='function') camToIdle(420); }catch(e){}
}
async function runBenchClearing(isBot, score, inning){
  if(!G.morale) G.morale={s1:0,s2:0};
  const adv = teamStatSum(G.battle.result.deck1) - teamStatSum(G.battle.result.deck2);
  if(!gameSkipped && !inningSkip) addComm('⚔️ 사구로 양 팀 벤치클리어링! 선수들이 쏟아져 나온다!', 'c-err');
  await benchClearWarning();          // v60: 진입 연출 → 미니게임
  let win;
  if(gameSkipped || inningSkip || G.autoTactic){ win = Math.random() < 1/(1+Math.exp(-adv/40)); }
  else { win = await benchClearMinigame(adv); }
  benchClearApply(win);
  if(!gameSkipped && !inningSkip) await benchBanner(win);
}

// v63: 벤치클리어링 순서 재배치용 분리 함수.
//   요청 흐름 = (사구 투구 슬로모션) → 몸에 맞음 → 경고이펙트(정상속도) → 미니게임 → 주자 출루.
//   이를 위해 '결정(roll) / 난투 연출+미니게임(fight) / 사기 반영(apply)'을 나눈다.
//   playEvent 가 사구 투구를 슬로모션으로 그린 직후 fight 를 부르고, 그 다음 출루(animateWalk)를 실행한다.
function benchClearRoll(score, inning, forced){
  let bcP = 0.28;
  if(Math.abs(score.s1-score.s2)<=2 && inning>=7) bcP += 0.15;   // 접전+후반 가중
  return !!forced || Math.random() < bcP;
}
// 난투극 연출 + 미니게임(또는 자동판정). 승패(우리가 밀어내면 true)를 반환. 사기 반영은 하지 않는다.
async function benchClearFight(){
  if(!G.morale) G.morale={s1:0,s2:0};
  const adv = teamStatSum(G.battle.result.deck1) - teamStatSum(G.battle.result.deck2);
  if(!gameSkipped && !inningSkip) addComm('⚔️ 사구로 양 팀 벤치클리어링! 선수들이 쏟아져 나온다!', 'c-err');
  await benchClearWarning();          // 경고 이펙트(정상 속도)
  let win;
  if(gameSkipped || inningSkip || G.autoTactic){ win = Math.random() < 1/(1+Math.exp(-adv/40)); }
  else { win = await benchClearMinigame(adv); }
  return win;
}
// 사기 ±1단계 반영 + 결과 배너.
function benchClearApply(win){
  if(!G.morale) G.morale={s1:0,s2:0};
  const cap=2;
  if(win) G.morale.s1=Math.min(cap,(G.morale.s1||0)+1); else G.morale.s1=Math.max(-cap,(G.morale.s1||0)-1);
  const s=G.morale.s1;
  addComm(win ? `🔥 벤치클리어링 승리! 사기충천 (사기 ${s>0?'+':''}${s} → 공격 atk+${s*5>0?s*5:0}/수비 def+${s*3>0?s*3:0})`
             : `💧 벤치클리어링 패배… 사기 저하 (사기 ${s})`, win?'c-sc':'c-err');
  updateMoraleHUD();
}

// 도루 자동 시뮬 (미니게임 미사용 케이스: 유저 공격 / AI vs AI)
function processSteal(bases, tactic, battery){
  const idx = tactic==='1루도루' ? 0 : tactic==='2루도루' ? 1 : 2;
  const rn = bases[idx];
  if(!rn) return {success:false, outed:false, runs:0, event:null, skipped:true};
  const isHome = idx===2;
  const sR = rand();
  const sTh = stealSuccessPct(rn.spd, battery, isHome, rn.__st);
  let su = sR <= sTh;
  let relayErr = false;
  if(!su && Math.random() < 0.015){ su = true; relayErr = true; }
  const event = {
    runner: rn, attempted: true, success: su,
    fromBase: idx + 1, isHomeSteal: idx===2,
    stealR: sR, stealTh: sTh, stealRelayErr: relayErr, intentional: true
  };
  let runs = 0;
  if(su){
    if(idx === 2){ runs++; bases[2] = null; event.runScored = rn; }
    else { bases[idx+1] = rn; bases[idx] = null; }
  } else {
    bases[idx] = null;
    event.pickedOff = true;
  }
  return {success: su, outed: !su, runs, event};
}

// 도루 작전 통합 처리: 미니게임 분기 + 자동 시뮬 + 연출
async function handleSteal(bases, tactic, isBot, userTurn, sideTag, battery){
  const idx = tactic==='1루도루' ? 0 : tactic==='2루도루' ? 1 : 2;
  const rn = bases[idx];
  if(!rn) return {outed:false, runs:0};

  // 도루 시도 알림
  try{ if(typeof SFX!=='undefined' && !gameSkipped && !inningSkip) SFX.play('steal_go',{gain:0.95}); }catch(e){}
  addComm(`🏃 감독·코치진의 도루 사인! [${idx+1}루] ${rn.name} 주자가 뛴다!`, 'c-info');
  await sleep(450);

  let stealRes;
  // 유저가 수비(isBot=true) + 사용자 턴 + 수동 작전 → 견제 미니게임
  if(userTurn && isBot && !G.autoTactic){
    addComm(`⚠️ 견제 송구! [${idx+1}루] — 타이밍을 노려 잡아라!`, 'c-err');
    await sleep(150);
    const won = await pickoffMinigame(rn, idx+1, battery);
    const event = {
      runner: rn, attempted: true, success: !won,
      fromBase: idx+1, isHomeSteal: idx===2,
      intentional: true, minigame: true
    };
    let runs = 0;
    if(won){
      bases[idx] = null;
      event.pickedOff = true;
    } else {
      if(idx === 2){ runs++; bases[2] = null; event.runScored = rn; }
      else { bases[idx+1] = rn; bases[idx] = null; }
    }
    stealRes = {success: !won, outed: won, runs, event};
  } else {
    // 자동 시뮬 (유저 공격 또는 AI vs AI)
    stealRes = processSteal(bases, tactic, battery);
  }

  await playStealEvent(stealRes.event, sideTag);
  return {outed: stealRes.outed, runs: stealRes.runs, event: stealRes.event};
}

// 도루 작전 단독 재생 (메시지 + 기존 도루 애니메이션 활용)
async function playStealEvent(ev, sideTag){
  if(!ev) return;
  const fromBase = ev.fromBase;
  const toBase = ev.isHomeSteal ? 4 : fromBase + 1;
  let msg, cls;
  if(ev.success){
    if(ev.stealRelayErr){
      msg = `🎯 중계 악송구!! ${ev.runner.name}${josa(ev.runner.name,'이','가')} ${ev.isHomeSteal?'홈으로':toBase+'루로'} 살아 들어간다!`;
      cls = 'c-err';
    } else if(ev.isHomeSteal){
      msg = `⚡ ${ev.runner.name} 홈스틸 성공!! 득점!`;
      cls = 'c-hr';
    } else {
      msg = `💨 ${ev.runner.name} ${toBase}루 도루 성공!`;
      cls = 'c-sc';
    }
    if(typeof animateSteal === 'function'){
      // 연출이 실패해도 판정(도루 성공/실패)은 이미 확정돼 있다. 경기를 멈추지 않는다.
      try { await animateSteal(fromBase, toBase, {steal: ev}); } catch(e){ console.warn('[anim] steal', e); }
    }
  } else {
    if(ev.isHomeSteal) msg = `🎯 홈에서 태그아웃! ${ev.runner.name} 견제사!`;
    else msg = `🎯 견제사!! [${fromBase}루] ${ev.runner.name}, 본루로 돌아오지 못했다!`;
    cls = 'c-ou';
    if(typeof animateStealCaught === 'function'){
      try { await animateStealCaught(fromBase, toBase, {steal: ev}); } catch(e){ console.warn('[anim] stealCaught', e); }
    }
  }
  addComm(msg, cls);
  await sleep(380);
}

// AI 간이 작전 (유저가 관여하지 않는 쪽)
function aiTactic(isOffense, bases, outs, batter, pitcher){
  if(isOffense){
    const battery = (pitcher && typeof pitcher.def==='number') ? pitcher.def : 55;
    // v2.6: 후위 주자 우선(목표 베이스가 빈 경우만) + 배터리 대비 시도확률
    let sidx = -1;
    if(bases[0] && !bases[1]) sidx = 0;
    else if(bases[1] && !bases[2]) sidx = 1;
    else if(bases[2]) sidx = 2;
    if(sidx >= 0){
      const isHome = sidx===2;
      // 홈스틸은 0~1아웃 + 충분히 빠른 주자일 때만 (그 외엔 시도 안 함)
      const homeOk = !isHome || (outs < 2 && bases[2].spd >= 80);
      if(homeOk && rand() <= stealAttemptPct(bases[sidx].spd, battery, isHome, bases[sidx].__st)){
        return sidx===0 ? '1루도루' : sidx===1 ? '2루도루' : '홈스틸';
      }
    }
    // 약타자 + 주자 1·2루 + 0~1아웃 → 가끔 번트
    if(batter.atk<68 && (bases[0]||bases[1]) && !bases[2] && outs<2 && rand()<25) return '번트';
    // 주자 1루 + 0~1아웃 + 빠른 주자 → 가끔 히트앤런
    if(bases[0] && !bases[1] && outs<2 && bases[0].spd>=60 && rand()<18) return '히트앤런';
    // 그 외엔 코스 노림(투수 성향을 읽어 자주 던지는 코스를 노림). 가끔 노림 없는 강공.
    if(rand()<70){
      const courses = ['몸쪽','한가운데','바깥쪽'];
      let guess = '한가운데';
      const cnt={몸쪽:0,한가운데:0,바깥쪽:0};
      // 1순위: 경기 전체 누적 기록(G._pitcherLog) — 더 신뢰도 높은 성향. 2순위: 최근 투구(recent).
      //   v242: 생이름(pitcher.name)으로 읽어 늘 null 이었다 — 쓰는 쪽(playHalfLive _pn)과 같은 pitcherLogKey 로 읽는다.
      const plog = (typeof G!=='undefined' && G._pitcherLog && pitcher) ? G._pitcherLog[pitcherLogKey(pitcher)] : null;
      if(plog && plog.length>=3){
        plog.forEach(p=>{ if(cnt[p.course]!=null)cnt[p.course]++; });
        guess = courses.reduce((a,b)=> cnt[b]>cnt[a]?b:a, '한가운데');
      } else if(pitcher && pitcher.recent && pitcher.recent.length>=2){
        pitcher.recent.forEach(k=>{ const c=String(k).split('|')[1]; if(cnt[c]!=null)cnt[c]++; });
        guess = courses.reduce((a,b)=> cnt[b]>cnt[a]?b:a, '한가운데');
      } else {
        // 기록 없으면 강타자는 한가운데, 일반은 랜덤 코스를 노림
        guess = batter.atk>=70 ? '한가운데' : courses[Math.floor(rand()/34)];
      }
      return '노림_' + guess;
    }
    return '강공';
  } else {
    // 강타자 + 1루 비어있고 2·3루 → 가끔 고의사구
    if(batter.atk>82 && !bases[0] && (bases[1]||bases[2]) && rand()<30) return '고의사구';
    // 체력 충분 + 강타자 상대 → 가끔 전력투구
    if(pitcher && (pitcher.stamina==null || pitcher.stamina>=55) && batter.atk>=72 && rand()<25) return '전력투구';
    return '강공';
  }
}

// 스킵 시 열린 작전/미니게임을 강제로 닫기 위한 콜백 슬롯
let _pendingSkipResolve = null;

// 작전 선택 UI (유저 관여 반이닝, 득점권에서 호출)
function chooseTactic(isBot, bases, outs, battery, oppPitcher){
  return new Promise(resolve=>{
    const panel=document.getElementById('tactic-panel');
    if(!panel){ resolve('강공'); return; }
    if(gameSkipped || inningSkip){ resolve('강공'); return; }   // 스킵 중이면 기본 작전
    let opts;
    if(isBot){   // 유저 수비
      opts = [
        ['🛡️ 정공법','강공','표준 투구. 체력 소모 적음'],
        ['🚶 고의사구','고의사구','강타자 거름 (주자 1명 증가)'],
        ['🔥 전력투구','전력투구','구위↑ ↔ 체력 크게 소모']
      ];
    } else {     // 유저 공격
      // 노림은 '매 투구' 선택(choosePitchGuess)으로 이동 → 타석 작전 패널에는 노림 없음(중복 제거).
      //   타석 작전 = 강공/번트/히트앤런/도루(상황별). 강공 선택 시 매 투구 노림 패널이 이어짐.
      opts = [
        ['🛡️ 강공','강공','매 투구 노림을 직접 선택']
      ];
      if(bases[0] || bases[1]) opts.push(['🏏 번트','번트','주자 진루 ↔ 타자 확정 아웃']);
      // v213 [#28]: 2아웃에서는 병살 위험이 성립하지 않는다 — 선택지도 내리지 않는다.
      if(bases[0] && outs<2) opts.push(['🏃 히트앤런','히트앤런','범타 안타화 ↔ 실패 시 병살 위험']);
      // v2.6: 도루는 '도루 찬스' 이벤트가 발생했을 때만 노출(매 타석 X).
      //   발생 확률 = 시도율 모델(주자 spd vs 배터리) × userOfferMult. 발생 시 가능한 도루 대상을 모두 표시.
      const cand = [];
      if(bases[0] && !bases[1]) cand.push({spd:bases[0].spd, isHome:false, label:'💨 2루 도루', val:'1루도루'});
      if(bases[1] && !bases[2]) cand.push({spd:bases[1].spd, isHome:false, label:'⚡ 3루 도루', val:'2루도루'});
      if(bases[2]) cand.push({spd:bases[2].spd, isHome:true, label:'🔥 홈스틸', val:'홈스틸'});
      if(cand.length){
        const chance = Math.min(100, Math.max(...cand.map(c=>stealAttemptPct(c.spd, battery, c.isHome, c.__st))) * STEAL.userOfferMult);
        if(rand() <= chance){
          for(const c of cand) opts.push([`${c.label} (성공률 ${Math.round(stealSuccessPct(c.spd, battery, c.isHome, c.__st))}%)`, c.val, '성공 시 진루 ↔ 실패 시 주자 아웃']);
        }
      }
      // 전략 선택지가 '강공'뿐이면(주자 없음 등) 타석 작전 패널을 건너뛰고 곧바로 매 투구 노림으로.
      if(opts.length===1){ resolve('강공'); return; }
    }
    document.getElementById('tactic-title').textContent = isBot?'⚾ 수비 작전':'⚾ 공격 작전';
    const runnerTxt = ['1루','2루','3루'].filter((_,i)=>bases[i]).join('·');
    let sitTxt = `${outs}아웃 · ${runnerTxt ? runnerTxt+' 주자' : '주자 없음'}`;
    if(isBot){   // 수비: 유저 투수 체력 표시 (전력투구 판단용)
      const pit = G.battle.result.deck1.pitcher;
      const st = typeof pit.stamina==='number' ? Math.round(pit.stamina) : 100;
      sitTxt += `  ·  투수 체력 ${st}%`;
    }
    document.getElementById('tactic-sit').textContent = sitTxt;
    // 공격 작전: 상대 투수 정보 표시 / 투수교체 버튼 숨김(투수 선택창에서만 노출)
    const oppEl = document.getElementById('tactic-oppo');
    // 이력 조회 키는 저장 시 사용한 복합키와 동일해야 한다(생이름 조회 시 항상 '아직 없음' 버그).
    //   저장 키 = G._curPitcherName (이름#P+uid). 타석 루프에서 패널 표시 직전에 설정됨.
    tacticContentSwap(()=>{ if(oppEl){ oppEl.innerHTML = (!isBot && oppPitcher) ? tacticOppoHTML(oppPitcherInfoHTML(oppPitcher), matchupLogHTML(true, G._curPitcherName)) : ''; oppEl.style.display = oppEl.innerHTML ? 'block' : 'none'; } });
    const tsb = document.getElementById('tactic-sub-btn'); if(tsb) tsb.style.display='none';
    const _box2 = document.getElementById('tactic-box'); if(_box2) _box2.classList.remove('has-sub');
    document.getElementById('tactic-btns').innerHTML = opts.map(([l,v,d])=>`<button class="tactic-btn tactic-btn-desc" data-v="${v}"><span class="tb-label">${l}</span>${d?`<span class="tb-desc">${d}</span>`:''}</button>`).join('');
    showTacticPanel(true); applyTacticFold();
    const done=(v)=>{ _pendingSkipResolve=null; showTacticPanel(false); resolve(v); };
    _pendingSkipResolve = ()=>done('강공');   // 스킵 시 기본 작전으로 자동 종료
    panel.querySelectorAll('.tactic-btn').forEach(btn=>{
      btn.onclick=()=>done(btn.dataset.v);
    });
  });
}

// 유저 투구 선택 — 상단 구종 / 하단 코스 조합 (수동, 매 타석). 수동 결과가 자동보다 유리(집중 보너스).
function choosePitch(pitcher, batter, bases, outs, allowIBB){
  if(allowIBB===undefined) allowIBB=true;   // 거르기(고의사구)는 타석 첫 투구에서만 허용(2구째 이후 무효화 버그 방지)
  return new Promise(resolve=>{
    const panel=document.getElementById('tactic-panel');
    ensureRepertoire(pitcher);
    const reps=pitcher.pitches;
    if(!panel || gameSkipped || inningSkip){ resolve({pitchType:reps[0]&&reps[0].type, course:'한가운데', manual:false, power:false}); return; }
    let selPitch = reps.find(p=>p.ace) || reps[0];
    let power=false;
    document.getElementById('tactic-title').textContent='⚾ 투구 선택';
    const runnerTxt=['1루','2루','3루'].filter((_,i)=>bases[i]).join('·')||'주자 없음';
    const st = typeof pitcher.stamina==='number'?Math.round(pitcher.stamina):100;
    document.getElementById('tactic-sit').textContent = `${outs}아웃 · ${runnerTxt} · 체력 ${st}%`;
    // 상대 타자 정보 표시
    const oppEl = document.getElementById('tactic-oppo');
    // 노림 이력 조회 키도 저장 시 복합키(G._curBatterName = 이름#타순)와 동일해야 한다.
    tacticContentSwap(()=>{ if(oppEl){ oppEl.innerHTML = tacticOppoHTML(oppBatterInfoHTML(batter), matchupLogHTML(false, G._curBatterName)); oppEl.style.display = oppEl.innerHTML ? 'block' : 'none'; } });
    // 투수교체 버튼: 교체 가능한 불펜이 있을 때만 노출 (우상단)
    const tsb = document.getElementById('tactic-sub-btn');
    const _box = document.getElementById('tactic-box');
    if(tsb){ const canSub = typeof subAvailable==='function' ? subAvailable() : true; tsb.style.display = canSub ? 'block' : 'none';
      if(_box){ if(canSub) _box.classList.add('has-sub'); else _box.classList.remove('has-sub'); } }
    const done=(res)=>{ _pendingSkipResolve=null; lockTacticPanel(); resolve(res); };
    _pendingSkipResolve = ()=>done({pitchType:(selPitch&&selPitch.type), course:'한가운데', manual:false, power:false});
    const selStyle='border:2px solid #ffd700;background:rgba(255,200,0,.18)';
    const render=()=>{
      // v55: 버튼 하단 설명(파워C / 땅볼·사구 등)을 .btn-sub 블록으로 분리.
      //   축약(mini)에서는 CSS로 통째 숨긴다(<br> 대신 display:block 이라 빈 줄이 남지 않음).
      const pitchRow = reps.map(p=>`<button class="tactic-btn ptk" data-pt="${p.type}" style="flex:1;min-width:0;padding:8px 4px;font-size:.82em;${p===selPitch?selStyle:''}">${p.ace?'⭐':''}${p.type}<span class="btn-sub" style="display:block;font-size:.74em;color:#ffd700">${p.arch} ${p.mastery}</span></button>`).join('');
      const courseRow = [['몸쪽','땅볼·사구'],['한가운데','안정·피장타'],['바깥쪽','삼진·볼넷']].map(([c,d])=>`<button class="tactic-btn ptc" data-c="${c}" style="flex:1;min-width:0;padding:9px 4px;font-size:.86em">${c}<span class="btn-sub" style="display:block;font-size:.7em;color:#9ab">${d}</span></button>`).join('');
      document.getElementById('tactic-btns').innerHTML =
        `<div style="width:100%;display:flex;flex-direction:column">
         <div style="width:100%;display:flex;align-items:center;justify-content:space-between;margin:0 0 3px">
           <span style="text-align:left;font-size:.78em;color:#9ab">① 구종</span>
           <span class="mlog-info" onclick="showMlogTip('pitch',event)" title="구종·코스 효과" style="cursor:pointer">ⓘ</span>
         </div>
         <div style="display:flex;gap:6px;width:100%;margin-bottom:9px">${pitchRow}</div>
         <div style="width:100%;text-align:left;font-size:.78em;color:#9ab;margin:0 0 3px">② 코스 (선택 시 투구)</div>
         <div style="display:flex;gap:6px;width:100%;margin-bottom:9px">${courseRow}</div>
         <div style="display:flex;gap:6px;width:100%">
           <button class="tactic-btn ptpow" style="flex:1;padding:8px;font-size:.82em;${power?selStyle:''}">🔥 전력투구 ${power?'ON':'OFF'}</button>
           ${allowIBB?'<button class="tactic-btn ptibb" style="flex:1;padding:8px;font-size:.82em;border-color:#3a7a4a">🚶 거르기</button>':''}
         </div>
         </div>`;
      panel.querySelectorAll('.ptk').forEach(b=> b.onclick=()=>{ selPitch=reps.find(p=>p.type===b.dataset.pt)||selPitch; render(); });
      panel.querySelectorAll('.ptpow').forEach(b=> b.onclick=()=>{ power=!power; render(); });
      panel.querySelectorAll('.ptibb').forEach(b=> b.onclick=()=> done('고의사구'));
      panel.querySelectorAll('.ptc').forEach(b=> b.onclick=()=> done({pitchType:selPitch.type, course:b.dataset.c, manual:true, power}));
    };
    showTacticPanel(true); applyTacticFold();
    render();
  });
}

// ════ 투수 교체 (불펜) ════
function availBullpen(deck){ return (deck.bullpen||[]).filter(p=>p && !(deck.usedPitchers||[]).includes(p.id)); }
// 현재 유저 덱에 교체 가능한 불펜이 있는지 (전술창 투수교체 버튼 노출 판단용)
function subAvailable(){
  const deck=G.battle && G.battle.result ? G.battle.result.deck1 : null;
  return !!(deck && availBullpen(deck).length>0 && !gameSkipped);
}

function doSubstitute(deck, np){
  deck.pitcher = np;
  np.stamina = 100;                                   // 새 투수는 체력 100
  if(!deck.usedPitchers) deck.usedPitchers=[];
  if(!deck.usedPitchers.includes(np.id)) deck.usedPitchers.push(np.id);
  if(SC.fielders && SC.fielders.pitcher) { SC.fielders.pitcher.name = np.name; c9BindRoster(SC.fielders.pitcher,np); }   // 마운드 투수 갱신
  addComm(`🔄 투수 교체 — ${np.name} 등판 (체력 100%)`, 'c-inn');
}

// 유저 수비 반이닝 동안만 교체 버튼 노출
function updateSubBtn(){
  const btn=$('sub-btn'); if(!btn) return;
  const deck=G.battle && G.battle.result ? G.battle.result.deck1 : null;
  const show = G._userDefenseHalf && deck && availBullpen(deck).length>0 && !gameSkipped;
  btn.style.display = show ? 'flex' : 'none';
}
// 전술창 접기/펴기 토글 — 접으면 헤더(제목)만 남고 본문이 부드럽게 접힌다. 상태는 패널 재오픈 시에도 유지.
// v54: 커맨드창 표시 단계 — 'fold'(접기) < 'mini'(축약, 기본) < 'full'(풀)
//   축약 = 상대 노림수 + 내 선택지만. 볼카운트는 우상단 HUD 전담(축약에 넣지 않음).
let _tacticView = 'mini';
let _tacticFolded = false;   // 하위호환(기존 참조 유지) — _tacticView 로부터 파생
// ── 경기 중 HUD(우상단): 스코어 / 베이스 / SBO ─────────────────────────
// 하단 스코어보드는 경기 종료 후에만 표시하고, 진행 중에는 이 HUD가 실시간 상태를 담당한다.
function showGameHud(on){
  const h=document.getElementById('game-hud'); if(h) h.classList.toggle('on', !!on);
  const sb=document.getElementById('sb-board'); if(sb) sb.classList.toggle('hide-in-game', !!on);
}
// v108: 득점·이닝 변화 연출.
//   야구에서 가장 중요한 순간인데 숫자만 바뀌어 인지가 안 됐다.
//   점수가 오른 팀 행은 팝 + 발광, 이닝이 바뀌면 표시가 슬라이드 교체된다.
function _hudPop(el, cls){
  if(!el) return;
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce) return;
  el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls);
  setTimeout(()=>el.classList.remove(cls), 900);
}
function updateHudScore(s1, s2, inningLabel, atkSide){
  const r1=document.getElementById('hud-r1'), r2=document.getElementById('hud-r2');
  const p1 = r1 ? (parseInt(r1.textContent,10)||0) : 0;
  const p2 = r2 ? (parseInt(r2.textContent,10)||0) : 0;
  if(r1) r1.textContent=s1; if(r2) r2.textContent=s2;
  // 득점한 쪽만 연출. 득점 폭이 크면(2점 이상) 더 강한 연출.
  if(r1 && s1 > p1) _hudPop(r1.closest('.hud-row') || r1, (s1-p1) >= 2 ? 'scored-big' : 'scored');
  if(r2 && s2 > p2) _hudPop(r2.closest('.hud-row') || r2, (s2-p2) >= 2 ? 'scored-big' : 'scored');
  const inn=document.getElementById('hud-inn');
  if(inn && inningLabel){
    if(inn.textContent !== inningLabel) _hudPop(inn, 'inn-change');
    inn.textContent=inningLabel;
  }
  // 공격 중인 팀 강조(▶)
  const rows=document.querySelectorAll('#game-hud .hud-row');
  if(rows && rows.length===2 && atkSide){
    rows[0].classList.toggle('atk', atkSide==='player');
    rows[1].classList.toggle('atk', atkSide==='ai');
  }
}
function updateHudNames(n1, n2){
  const a=document.getElementById('hud-n1'), b=document.getElementById('hud-n2');
  if(a) a.textContent=n1; if(b) b.textContent=n2;
}
function updateHudStatus(outs, bases){
  for(let i=0;i<3;i++){ const d=document.getElementById('hud-out'+i); if(d) d.className='hud-dot hud-o'+(i<outs?' on':''); }
  const ON='#ffd700', OFF='#222c3a', SON='#b8860b', SOFF='#2a3a5a';
  const set=(id,occ)=>{ const e=document.getElementById(id); if(e){ e.setAttribute('fill',occ?ON:OFF); e.setAttribute('stroke',occ?SON:SOFF); } };
  set('hud-base1', bases&&bases[0]); set('hud-base2', bases&&bases[1]); set('hud-base3', bases&&bases[2]);
}
function updateHudCount(balls, strikes){
  for(let i=0;i<3;i++){ const d=document.getElementById('hud-ball'+i); if(d) d.className='hud-dot hud-b'+(i<balls?' on':''); }
  for(let i=0;i<2;i++){ const d=document.getElementById('hud-strike'+i); if(d) d.className='hud-dot hud-s'+(i<strikes?' on':''); }
}

// v54: 접기 ↔ 축약 ↔ 풀 3단계.
//   축소(▾): 풀→축약, 축약→접기      확장(▴): 접기→축약, 축약→풀
function tacticShrink(){
  _tacticView = (_tacticView === 'full') ? 'mini' : 'fold';
  applyTacticFold();
}
function tacticExpand(){
  _tacticView = (_tacticView === 'fold') ? 'mini' : 'full';
  applyTacticFold();
}
// 헤더 탭: 접기 상태면 펼치고, 아니면 접는다(한 손 조작용 단축).
function toggleTacticFold(){
  _tacticView = (_tacticView === 'fold') ? 'mini' : 'fold';
  applyTacticFold();
}
// v57: 전술창은 레이아웃에서 빼지 않는다(자리 예약). display 대신 visibility 로 감춘다.
//   display:none 이면 필드(flex:1 1 auto)가 늘어나 매 투구마다 카메라가 재계산되어 시점이 튄다.
/* ════════════════════ v182: 전술창 여백 동기화 ════════════════════
   [버그] 전술창을 접은 채 투수 → 타자로 조작이 바뀐 뒤 다시 펴면
     패널이 중계 화면을 덮었다.
   [원인] 높이 측정이 showTacticPanel(true) 안에만 있었다.
     applyTacticFold()(접기·축약·풀 전환)와 내용 교체(투수창 ↔ 타자창)는
     패널 높이를 바꾸면서도 .cw 의 padding-bottom 을 다시 잡지 않는다.
     그래서 접힌 시점의 값이 그대로 굳는다.
     (실측: fold → full 로 바뀌어도 cw padding 이 176px 에서 변하지 않음)
   [조치] 측정을 syncTacticSpacing() 하나로 모으고, ResizeObserver 로
     패널 크기 변화를 직접 감시한다. 펼침/접힘 · 내용 교체 · 기기 회전 등
     **어느 경로로 높이가 바뀌든** 여백이 따라온다.
     전환에 transition 이 걸려 있어도 RO 가 중간 프레임마다 불려 자연스럽게 맞춰진다. */
/* ══════════════════════════════════════════════════════════════════════════
   v185: 경기 화면 세로 레이아웃 — **단일 계산 지점**
   ══════════════════════════════════════════════════════════════════════════
   [배경] v182~v184 에서 전술창 잘림이 세 번 반복됐다. 원인은 늘 같았다 —
     같은 불변식을 layoutGame / fieldBounds / fBounds / syncTacticSpacing /
     clampCommentary / fitGameColumn 여섯 곳이 각자 계산해 서로 어긋났다.
     (TECH_DEBT P1-2) 이번에 하나로 합친다.

   [모델 전환] 예전엔 **필드가 기준**(화면의 72%)이고 중계가 나머지를 흡수했다.
     그래서 전술창이 커지면 갈 곳이 없어 잘렸다.
     이제 **중계 래퍼가 기준**이고 필드가 나머지를 흡수한다.

       cw-wrap 높이 = 핸들 + (중계 3줄) + 전술창
       field-w 높이 = 화면 − cw-wrap
       전술창은 cw-wrap 의 padding-bottom 자리에 정확히 앉는다

     · 이닝이 바뀌거나 전술창 크기가 변해 **최소 높이가 커지면**
       수동값이 그보다 낮을 때만 자동으로 최소 높이로 되돌린다.
     · 수동값이 최소보다 크면 그대로 유지한다.

   ⚠ 이 함수 외의 곳에서 field-w / cw-wrap / .cw 의 높이를 직접 만지지 말 것. */
const CW_MIN_LINES = 3;          // 전술창 위에 항상 보장할 중계 줄 수
/* ⚠ v188: 비율만으로 최소를 잡으면 작은 화면에서 필드가 219px 까지 줄어,
   HUD(112px)가 필드의 51% 를 차지한다. 그러면 라벨을 HUD 아래로 밀 자리가 없어
   외야수 이름표가 HUD 틈으로 삐져나온다(m360 실측).
   → 비율과 함께 **HUD 높이 기준 하한**을 둔다(HUD 아래로 최소 2줄 분량 확보). */
const FIELD_MIN_RATIO = 0.22;    // v192: 중계창을 더 올릴 수 있도록 시각 안전 하한만 유지
function fieldMinPx(gh){
  let m = Math.round(gh * FIELD_MIN_RATIO);
  try{
    const ovs = (typeof visibleTopOverlays === 'function') ? visibleTopOverlays() : [];
    let hud = 0;
    ovs.forEach(o=>{ if(o.bottomCss > hud) hud = o.bottomCss; });
    /* v192: 펜스 전체 노출을 강제하던 v190 하한은 폐기한다.
       사용자가 중계창을 올리면 구장이 더 작아져도 되고, 렌더러가 바깥 풍경을 채운다.
       다만 HUD만 남는 수준까지 줄어드는 것은 조작성을 해치므로 HUD 높이의 1.35배는 남긴다. */
    if(hud > 0) m = Math.max(m, Math.round(hud * 1.35));
  }catch(e){}
  return Math.min(m, Math.round(gh * 0.72));
}
/* ⚠ v191: `let` 은 호이스팅되지 않는다(TDZ). 이 값들을 layoutGameColumn **뒤**에 선언했더니
   축소 금지 검사가 참조 시점에 오류를 내고 조용히 무력화됐다
   (실측: mh 170 → 109 로 그대로 내려감). 사용하는 함수보다 **앞**에 둔다. */
// v191 최종: 아래 세 변수는 max-height 앵커 시절의 잔재다. §8 !important 로
//   사문화된 것이 실측으로 확인돼 사용처를 제거했다(height 단일 제어).
//   선언은 하위 호환(외부 참조 가능성)으로만 남긴다.
let _tacFoldPending = false;
let _tacNoShrinkUntil = 0;
let _tacAnchoring = false;
const FIELD_DEFAULT_RATIO = 0.72;  // 진입 시 필드 비율
/* v193: 전술창은 콘텐츠의 자연 높이만 사용한다.
   v192의 단계별 280/400px 고정 예약은 공격 전술창에 큰 빈 공간을 만들었다.
   이닝 전환 시 필드 높이는 자연스럽게 보간하되, 렌더 카메라 좌표/배율은 필드 높이와 분리해
   전술창 크기와 카메라 프레이밍을 서로 얽지 않는다. */
const TACTIC_VIEW_PANEL_FLOOR = { fold:44, mini:44, full:44 };
let _fieldH = 0;                 // v187: **필드 높이 앵커**(패널 변화로는 절대 바뀌지 않는다)
let _lastGameH = 0;              // 화면 높이 변화 감지
let _panelNeed = 0;              // 전술창이 스크롤 없이 필요로 하는 **현재** 높이
let _layoutTacticView = '';        // v192: 내용 교체와 사용자의 fold/mini/full 전환을 구분
let _fieldUser = false;          // v188: 사용자가 핸들로 필드를 직접 정했는가
let _panelReserve = 0;           // v186: 전술창이 숨겨져도 유지할 예약 높이
let _panelApplied = 0;           // v186: 실제로 반영한 값(미세 변동 무시용)
let _tacRO = null;
let _layoutBusy = false;

/* 중계 한 줄 높이를 실측한다. 줄이 없으면 글꼴 기준으로 추정한다. */
function cwLineHeight(cw){
  if(!cw) return 22;
  const kids = cw.children;
  for(let i=kids.length-1; i>=0 && i>=kids.length-4; i--){
    const h = kids[i].getBoundingClientRect().height;
    if(h > 8 && h < 60) return h;
  }
  const fs = parseFloat(getComputedStyle(cw).fontSize) || 14;
  return Math.round(fs * 1.6);
}

/* 컬럼 높이 보간 — 목표값에 지수 감쇠로 수렴한다. */
let _colTgtF = 0, _colTgtW = 0, _colCurF = 0, _colCurW = 0, _colRaf = 0, _colInstant = false, _colInit = false, _colLast = 0;
function applyColumnHeights(fw, wrap, targetF, targetW){
  /* v191: 보간 경로는 목표 버퍼를 선할당해 전이 중 재할당 스파이크를 막는다(06-render 참조).
     즉시 경로(드래그)는 손 추종이 우선이라 걸지 않는다. */
  if(!_colInstant && _colInit && targetF !== _colTgtF
     && typeof fieldBufPrealloc === 'function'){
    try{ fieldBufPrealloc(targetF); }catch(e){}
  }
  _colTgtF = targetF; _colTgtW = targetW;
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(_colInstant || reduce || !_colInit){         // 최초/드래그/모션최소화는 즉시
    _colInit = true;
    _colCurF = targetF; _colCurW = targetW;
    setColH(fw, wrap, _colCurF, _colCurW);
    return;
  }
  if(_colRaf) return;                              // 이미 보간 중
  const step = ()=>{
    const f2 = document.querySelector('#s-game .field-w');
    const w2 = document.getElementById('cw-wrap');
    if(!f2 || !w2){ _colRaf = 0; return; }
    const df = _colTgtF - _colCurF, dw = _colTgtW - _colCurW;
    if(Math.abs(df) < 0.7 && Math.abs(dw) < 0.7){
      _colCurF = _colTgtF; _colCurW = _colTgtW;
      setColH(f2, w2, _colCurF, _colCurW);
      syncCwHeight();
      _colRaf = 0; return;
    }
    /* ⚠ 지수 감쇠만 쓰면 **변화량이 클 때 첫 프레임이 크게 튄다**
       (실측: 343px 변화의 첫 프레임 48px). 프레임당 이동량에 상한을 둬
       어떤 경우에도 한 프레임에 크게 뛰지 않게 한다. 큰 변화는 프레임 수로 흡수한다. */
    /* ⚠ v191: 프레임 기반 상한은 **프레임률이 낮으면 무의미**하다
       (PC 헤드리스 실측 22~53프레임 → 프레임당 이동이 커진다).
       경과 시간 기준으로 속도(px/s)를 제한해 프레임률과 무관하게 만든다. */
    const now = performance.now();
    const dt = Math.min(0.05, Math.max(0.001, (now - (_colLast || now)) / 1000));
    _colLast = now;
    const SPEED = 900;                              // v194: 접힘/펼침 체감 지연 축소. v191 안전 상한(1400px/s) 아래 유지
    const k = 1 - Math.pow(0.001, dt / 0.28);       // 약 0.28초 수렴
    const capF = SPEED * dt, capW = SPEED * dt;
    _colCurF += Math.max(-capF, Math.min(capF, df * k));
    _colCurW += Math.max(-capW, Math.min(capW, dw * k));
    setColH(f2, w2, Math.round(_colCurF), Math.round(_colCurW));
    syncCwHeight();                       // v215: 중계가 래퍼를 따라 부드럽게 줄어든다
    _colRaf = requestAnimationFrame(step);
  };
  _colLast = performance.now();
  _colRaf = requestAnimationFrame(step);
}
let _padTgt = 0, _padCur = 0, _padRaf = 0, _padInit = false, _padLast = 0;
function setColPad(wrap, target){
  _padTgt = Math.round(target);
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  /* ⚠ `!_padCur` 로 최초를 판정하면 예약이 0px 인 상태(접힘 등)에서 매번 '최초'가 되어
     즉시 대입된다 → 한 프레임에 144px 점프(실측). 별도 플래그로 최초만 구분한다. */
  if(_colInstant || reduce || !_padInit){
    _padInit = true;
    _padCur = _padTgt; wrap.style.paddingBottom = _padCur + 'px'; return;
  }
  if(_padRaf) return;
  const step = ()=>{
    const w2 = document.getElementById('cw-wrap');
    if(!w2){ _padRaf = 0; return; }
    const d = _padTgt - _padCur;
    if(Math.abs(d) < 0.7){ _padCur = _padTgt; w2.style.paddingBottom = _padCur + 'px';
                           syncCwHeight(); _padRaf = 0; return; }
    const now = performance.now();
    const dt = Math.min(0.05, Math.max(0.001, (now - (_padLast || now)) / 1000));
    _padLast = now;
    const k = 1 - Math.pow(0.001, dt / 0.28);
    const cap = 900 * dt;
    _padCur += Math.max(-cap, Math.min(cap, d * k));
    w2.style.paddingBottom = Math.round(_padCur) + 'px';
    syncCwHeight();                       // v215: 중계가 예약을 따라 부드럽게 줄어든다
    _padRaf = requestAnimationFrame(step);
  };
  _padLast = performance.now();
  _padRaf = requestAnimationFrame(step);
}
function setColH(fw, wrap, f, w){
  const fs = Math.round(f)+'px', ws = Math.round(w)+'px';
  if(fw.style.height !== fs) fw.style.height = fs;
  if(wrap.style.height !== ws) wrap.style.height = ws;
}

/* (미사용) 1회성 박스 전이 — overflow:hidden 이 본문을 잘라 철회했다.
   기록을 위해 남겨 둔다. 되살리려면 본문 클리핑 없이 높이만 전이시킬 방법이 필요하다. */
let _boxPrevH = 0, _boxAnim = false, _boxTimer = 0;
function animateBoxHeight(newH){
  const box = document.getElementById('tactic-box');
  if(!box) return;
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(_colInstant || reduce){ _boxPrevH = newH; return; }
  const prev = _boxPrevH;
  _boxPrevH = newH;
  if(_boxAnim) return;
  if(!prev || Math.abs(newH - prev) <= 24) return;   // 미세 변화는 CSS 전이가 이미 덮는다
  _boxAnim = true;
  box.style.transition = 'none';
  box.style.height = prev + 'px';
  box.style.overflow = 'hidden';
  void box.offsetHeight;                              // 시작 상태 확정
  requestAnimationFrame(()=>{
    box.style.transition = 'height .42s cubic-bezier(.25,.8,.35,1)';
    box.style.height = newH + 'px';
  });
  const done = ()=>{
    if(!_boxAnim) return;
    _boxAnim = false;
    box.style.transition = '';
    box.style.height = '';                            // 흔적을 남기지 않는다
    box.style.overflow = '';
    clearTimeout(_boxTimer);
  };
  box.addEventListener('transitionend', done, {once:true});
  _boxTimer = setTimeout(done, 600);
}

/* ══ v215: 중계 높이는 **보간된 실제 값**을 따라간다 ═══════════════════════════
   applyColumnHeights 와 setColPad 는 프레임마다 래퍼 높이·예약을 조금씩 옮긴다.
   그런데 layoutGameColumn 은 이벤트마다 한 번만 돌아, 중계만 목표값으로 점프했다
   (되살린 verify_v191 실측: 한 프레임 100~104px, 6227 px/s — 상한 1400).
   보간기가 실제로 적용한 값에서 다시 구해, 중계가 늘 남은 자리를 정확히 채우게 한다.
   ⚠ 여기서 목표값(wrapH·reserve)을 쓰면 v213 의 점프가 그대로 돌아온다. */
function syncCwHeight(){
  const wrap = document.getElementById('cw-wrap');
  const cw   = document.querySelector('#s-game .cw');
  const hd   = document.getElementById('cw-handle');
  if(!wrap || !cw) return;
  const ws = getComputedStyle(wrap);
  const bord = (parseFloat(ws.borderTopWidth)||0) + (parseFloat(ws.borderBottomWidth)||0);
  const pad  = parseFloat(ws.paddingBottom)||0;
  const hh   = (hd && getComputedStyle(hd).display !== 'none')
             ? hd.getBoundingClientRect().height : 0;
  const h = Math.max(24, Math.round(wrap.getBoundingClientRect().height - bord - hh - pad));
  if(cw.style.height !== h+'px'){
    cw.style.height = h + 'px';
    cw.style.maxHeight = h + 'px';
    cw.scrollTop = cw.scrollHeight;
  }
}
function layoutGameColumn(){
  if(_layoutBusy) return;
  const sg = document.getElementById('s-game');
  const fw = document.querySelector('#s-game .field-w');
  const wrap = document.getElementById('cw-wrap');
  const cw = document.querySelector('#s-game .cw');
  const hd = document.getElementById('cw-handle');
  const p  = document.getElementById('tactic-panel');
  if(!sg || !fw || !wrap || !cw) return;
  const gh = sg.getBoundingClientRect().height;
  if(!gh) return;
  const gw=sg.getBoundingClientRect().width;
  const wide=gw>=740&&gw/gh>1.2;
  const wasWide=sg.classList.contains('wide-game');
  sg.classList.toggle('wide-game',wide);
  if(wide){
    // A full-width shallow viewport cannot both contain the formation and
    // cover a square map. Give the field full height and put tactics beside it.
    _layoutBusy=true;
    try{
      cancelAnimationFrame(_colRaf);_colRaf=0;cancelAnimationFrame(_padRaf);_padRaf=0;
      fw.style.width=Math.round(Math.min(gw*.60,gh*.82))+'px';
      setColH(fw,wrap,gh,gh);_fieldH=gh;_lastGameH=gh;
      const fc=document.getElementById('field-canvas');if(fc)fc.style.height=gh+'px';
      // The tactics panel is a sibling of cw-wrap in v196, so its absolute
      // positioning must explicitly follow the right column's DOM rectangle.
      if(p){const sr=sg.getBoundingClientRect(),wr=wrap.getBoundingClientRect();
        p.style.left=(wr.left-sr.left)+'px';p.style.right=(sr.right-wr.right)+'px';p.style.width='auto';}
      const shown=p&&!p.classList.contains('hidden');
      const body=p?.querySelector('.tactic-body'),head=p?.querySelector('.tactic-head');
      const folded=document.getElementById('tactic-box')?.classList.contains('folded');
      if(body&&shown)tacBodySetH(body,folded?0:Math.min(tacBodyNat(body),Math.max(0,gh-110-(head?.offsetHeight||44))));
      const ph=shown?p.getBoundingClientRect().height:0;
      /* v215: wide 분기는 위에서 보간기를 **일부러 취소한다** — 필드가 항상 전체 높이라
         보간할 것이 없기 때문이다. 그런데 예약(paddingBottom)과 중계 높이까지 같이
         즉시 대입되어, 전술창이 접히거나 이닝이 바뀔 때 중계창이 한 프레임에 툭 뛰었다
         (되살린 verify_v191 실측: pc 이닝 스킵에서 150px / 10791 px/s — 상한 1400).
         필드는 그대로 두고 예약만 보간에 맡기면, 중계는 syncCwHeight 가 그 실제 값을
         따라가므로 둘이 함께 부드러워진다.
         ⚠ 여기서 다시 직접 대입하면 그 점프가 그대로 돌아온다. */
      setColPad(wrap, ph);
      syncCwHeight();
      if(!wasWide){_forceResync=true;_colInit=false;_padInit=false;}
    }finally{_layoutBusy=false;}
    return;
  }
  if(wasWide){fw.style.width='';if(p){p.style.left='';p.style.right='';p.style.width='';}_forceResync=true;_fieldH=0;_lastGameH=0;_colInit=false;_padInit=false;}
  /* v195: 카메라의 **스케일 기준**은 계속 72% 가상 필드에 고정하되,
     실제 캔버스는 '접힌 전술창 + 중계 3줄'일 때 가능한 최대 field-w 높이까지
     미리 확보한다. v193~v194처럼 canvas 자체를 72% 높이로 잘라 두면 field-w가
     그보다 커지는 순간 아래에 .field-w 배경색(녹색)이 노출된다.
     캔버스 버퍼 높이는 viewport별 고정 최대치라 전술 내용 교체/접힘 중에는 재할당되지 않고,
     bgScale은 06-render의 72% refBH를 계속 쓰므로 카메라 프레이밍도 바뀌지 않는다. */
  const fieldCanvas=document.getElementById('field-canvas');
  const cameraRefH=Math.round(gh * FIELD_DEFAULT_RATIO);

  _layoutBusy = true;
  try{
    const hh = hd ? hd.getBoundingClientRect().height : 22;
    /* ⚠ v213: .cw-wrap 은 border-box 이고 border-top:1px 을 갖는다.
       그 1px 을 빼지 않으면 '핸들 + 중계' 가 content-box 를 정확히 1px 넘어
       중계 상자 밑단이 전술창 뒤로 들어간다(실측: cw bot 651 vs 패널 top 650).
       아래에서 래퍼 높이를 나눌 때는 hh 대신 hhB 를 쓴다. */
    const ws = getComputedStyle(wrap);
    const wrapBord = (parseFloat(ws.borderTopWidth)||0) + (parseFloat(ws.borderBottomWidth)||0);
    const hhB = hh + wrapBord;
    const cs = getComputedStyle(cw);
    const cwPad = (parseFloat(cs.paddingTop)||0) + (parseFloat(cs.paddingBottom)||0);
    const gap   = parseFloat(cs.rowGap || cs.gap) || 0;
    const lineH = cwLineHeight(cw);
    const cwMin = Math.round(lineH*CW_MIN_LINES + gap*(CW_MIN_LINES-1) + cwPad);
    /* v195: 전술창이 접힌 상태가 field-w의 최대 높이다. 그 최대치까지 캔버스를
       선확보해 어떠한 전술 상태에서도 캔버스 아래로 CSS 배경이 드러나지 않게 한다.
       44px은 전술 헤더 예약 하한(TACTIC_VIEW_PANEL_FLOOR.fold)과 동일 계약이다. */
    const canvasMaxFieldH = Math.max(cameraRefH, Math.round(gh - (hh + cwMin + 44)));
    if(fieldCanvas){
      if(fieldCanvas.style.height !== canvasMaxFieldH+'px') fieldCanvas.style.height=canvasMaxFieldH+'px';
      fieldCanvas.style.bottom='auto';
    }

    /* ★ v187: **필드 높이가 앵커**다.
       v185/v186 은 '중계 래퍼'가 기준이라 전술창을 접고 펼 때마다 필드가 커졌다 작아지고,
       그때마다 캔버스가 다시 잡혀 화면이 뚝뚝 끊기며 확대·축소됐다(사용자 보고).
       이제 필드는 **사용자가 핸들로 정하기 전까지 움직이지 않는다.**
         · 전술창이 커지면 → 중계 영역이 줄어든다(3줄까지)
         · 그보다 더 커야 하면 → 전술창 본문이 자기 안에서 스크롤한다
       필드가 바뀌는 경우는 ① 최초 진입 ② 핸들 드래그 ③ 화면 크기 변경 뿐이다. */
    const fieldMin = fieldMinPx(gh);
    /* v192: v190의 fenceFit/fenceMin 기하 제한은 더 이상 제품 제약이 아니다.
       주변 풍경을 볼 수 있도록 필드 크기는 '전술창 + 중계 3줄'이 남는 범위에서만 제한한다. */
    let needPanel = Math.max(44, _panelNeed || 44);
    /* ══ v202: 필드 높이는 전술창 크기와 **무관**하다 ═══════════════════════════
       [사용자 보고] "투수 차례가 되면 줌인/아웃 비율이 변경된다" (v197부터 반복)
       [실측] 전술창이 처음 뜨는 순간 .field-w 가 627 → 519px(−17%)로 줄고,
         전술창이 사라진 뒤에도 **돌아오지 않는다**(_panelNeed 가 단조 증가라서).
         캔버스는 canvasMaxFieldH(=627)로 고정돼 있으므로 줄어든 건 '보이는 창'뿐 —
         같은 배율에서 위아래가 108px 잘려 나가 외야가 사라지고 우익수 이름표가
         점수판 뒤로 숨는다. 화면 배율(bgScale 1.4506)은 내내 그대로였다.
       [원인] 전술창은 CSS 상 **오버레이**다(#tactic-panel.docked{position:absolute}).
         CSS 주석도 "자리를 예약하지 않으니 필드/중계 높이는 불변"이라고 적고 있다.
         그런데 JS 는 _panelNeed 만큼 필드를 깎고 있었다 — CSS 설계와 모순.
       [조치] 필드 계산은 **고정 하한(44)** 만 쓴다. 전술창이 실제로 차지하는 높이는
         setColPad 가 중계 아래 여백으로 흡수해, 오버레이가 최신 중계를 가리지 않게 한다.
       ⚠ 여기서 _panelNeed 를 다시 쓰면 줌이 튀는 결함이 그대로 돌아온다. */
    let fieldMax = Math.max(fieldMin, gh - (hh + cwMin + 44));

    /* ★ v188: 전술창이 **스크롤되지 않도록** 필드 앵커를 '가장 큰 패널'에 맞춰 잡는다.
       v187 은 필드를 화면의 72% 로 고정하고 패널을 그 나머지에 우겨넣어,
       풀 단계에서 본문이 잘리고 스크롤됐다(사용자 보고: 구종 라벨·버튼 상단 잘림).
       → 본문의 **자연 높이**(scrollHeight, max-height 와 무관)를 재서
         현재 패널이 필요로 하는 만큼 자리를 잡는다.
         단조 증가라 mini↔full↔fold 를 오가도 필드는 다시 움직이지 않는다.
       ⚠ 사용자가 핸들을 끌면 그 값이 우선한다(_fieldUser). */
    const shown = p && !p.classList.contains('hidden');
    const box  = document.getElementById('tactic-box');
    const body = p ? p.querySelector('.tactic-body') : null;
    const head = p ? p.querySelector('.tactic-head') : null;
    const folded = box && box.classList.contains('folded');
    const headH = head ? head.getBoundingClientRect().height : 38;
    if(shown && body && !folded){
      const bs = getComputedStyle(body);
      const bPad = (parseFloat(bs.paddingTop)||0) + (parseFloat(bs.paddingBottom)||0);
      /* v191: scrollHeight 는 명시 height 바닥에 걸려 제약값에 잠긴다(위 tacBodyNat 주석).
         자리 예약도 같은 내용 실측을 쓴다. */
      const natural = Math.round(headH + tacBodyNat(body));
      /* ⚠ v189: 예전엔 **단조 증가**(가장 큰 패널을 기억)라, 작은 패널(타자창)로 돌아와도
         큰 자리를 그대로 물고 있었다. 그러면
           · 중계창이 '전술창 + 3줄' 규칙보다 훨씬 커지고(실측 434 vs 기대 245)
           · 그만큼 필드가 짧아져(498) 스케일이 작아지며 타자/투수 줌인이 풀린다.
         → **현재 패널**을 기준으로 잡는다. 미세 변동(8px 미만)은 무시해
           투수창↔타자창 사이 잔떨림으로 필드가 재계산되지 않게 한다. */
      /* ⚠ v190: 임계(8px) 안의 미세 변동이 누적되면 같은 단계인데도 1px 씩 달라진다
         (PC 실측: 705 → 704). 값을 4px 격자에 맞춰 스냅해 재현성을 확보한다. */
      /* ⚠ 격자와 임계가 같으면 경계에서 두 칸을 오간다(PC 실측: 832 ↔ 836).
         격자(8px)보다 임계(12px)를 크게 잡아 히스테리시스를 준다. */
      /* ⚠ v191: `Math.round` 로 스냅하면 실제 필요분보다 **작아질 수 있고**,
         그러면 래퍼가 '핸들+3줄+전술창'에 못 미친다(PC mini 실측: 236 vs 기대 249).
         자리를 예약하는 값이므로 **올림(ceil)** 으로 스냅해 항상 실제 이상이 되게 한다. */
      const snapped = Math.ceil(natural / 8) * 8;
      /* ⚠ v191: 예약은 **바닥값**이다. 히스테리시스(12px)를 증가 방향에도 걸면
         need 가 실제 필요보다 3~12px 작게 **고착**될 수 있다
         (PC mini 실측: natural 147 → snap 152 vs 고착 144, |8|≤12 → 갱신 거부
          → allow 144 → 본문 106/109 로 3px 상시 스크롤).
         구버전에서 안 보였던 이유: §8 `max-height:none !important` 가 상한을
         사문화해 body 가 auto(=자연 높이)였기 때문 — 죽은 CSS 가 우연히 R5 를
         가리고 있었다. → 증가는 즉시 반영, 감소만 12px 히스테리시스. */
      if(snapped > _panelNeed || _panelNeed - snapped > 12) _panelNeed = snapped;
    } else if(shown && folded){
      _panelNeed = Math.max(44, Math.round(headH));   // 접힘: 헤더만
    }

    /* v193: 패널 자연 높이 + 중계 3줄을 실제 레이아웃 계약으로 사용한다.
       v192처럼 mini/full 단계의 최대 높이를 미리 예약하면 작은 공격 전술창 안에 빈 공간이 남는다.
       필드 높이는 패널 자연 높이 변화에 맞춰 양방향으로 부드럽게 보간한다.
       카메라/맵 스케일은 06-render에서 캔버스 높이와 분리했으므로 이닝 전환 때 시점은 유지된다. */
    const viewKey = folded ? 'fold' : (_tacticView === 'full' ? 'full' : 'mini');
    const viewFloor = (TACTIC_VIEW_PANEL_FLOOR && TACTIC_VIEW_PANEL_FLOOR[viewKey]) || 44;
    needPanel = Math.max(44, _panelNeed || 44, viewFloor);
    /* ══ v213 [사용자 보고] "하단패널 레이아웃 오류" ══════════════════════════════
       [증상] m360×800 실측 — 문자중계(.cw)가 top 666 / bot 757 로 통째로
         전술창(top 650) **뒤에** 들어가 한 줄도 보이지 않는다. 불투명도 .97 을
         뚫고 나온 잔상만 '아직 없음' 위에 겹쳐 읽혔다(사용자 화면의 깨진 글씨).
       [원인] v202 가 필드 쪽 예약을 **고정 44** 로 못 박았다. 그러면
         필드 643 + 핸들 22 + 중계 91 + 전술창 150 = 906 > 800 —
         컬럼 합이 화면을 106px 넘고, 넘친 만큼 중계 상자가 래퍼의 예약 영역
         (padding-bottom)으로 밀려 내려가 불투명한 오버레이 뒤로 들어간다.
       [v202 가 실제로 고친 것은 '줄어든 필드가 돌아오지 않는 것'이었다]
         전술창이 사라진 뒤에도 _panelNeed 가 남아 필드를 계속 눌렀고,
         전술창이 한 번도 뜨지 않는 **자동진행**에서 화면의 26.9% 가 빈 띠였다.
         그 복귀만 보장하면 되고, 수동 조작 중에 필드가 자리를 양보하는 것은
         '전술창 + 중계 3줄' 계약 그 자체다(v193·v195).
       [조치] 자동진행(G.autoTactic)일 때만 바닥값으로 돌아간다.
         수동에서는 전술창이 투구 사이에 잠깐 숨어도(이닝 전환) 자리를 계속
         잡아 둔다 — 숨을 때마다 106px 을 키웠다 줄이면 그것이 곧 v202 가
         보고받은 '줌이 들락거린다' 이기 때문이다.
       ⚠ 여기를 다시 상수로 되돌리면 중계창이 통째로 사라진다. */
    let _tacAuto = false;
    try{ _tacAuto = !!(typeof G !== 'undefined' && G && G.autoTactic); }catch(e){}
    const fieldReserve = (shown || !_tacAuto) ? needPanel : Math.max(44, viewFloor);
    fieldMax = Math.max(fieldMin, gh - (hhB + cwMin + fieldReserve));
    const ghChanged = Math.abs(_lastGameH - gh) > 2;
    const viewChanged = viewKey !== _layoutTacticView;
    if(ghChanged){ _fieldUser = false; _lastGameH = gh; }
    if(viewChanged) _layoutTacticView = viewKey;
    const needField = Math.round(gh - (hhB + cwMin + fieldReserve));
    if(!_fieldH) _fieldH = needField;
    if(!_fieldUser){
      /* v195: fold에서도 문자중계를 임의 확장하지 않는다. '전술창 + 중계 3줄'은
         접힘 여부/공수 전환/이닝 스킵과 무관한 불변식이다. 접혀 남는 공간은 field-w가
         가져가며, 캔버스는 위 canvasMaxFieldH까지 미리 확보돼 녹색 밑바탕이 노출되지 않는다. */
      _fieldH = needField;
    }
    const softMin = Math.min(fieldMin, Math.max(Math.round(gh*0.18), needField));
    _fieldH = Math.max(softMin, Math.min(fieldMax, _fieldH));
    /* ⚠ 사용자가 핸들로 필드를 키워 둔 경우에도 전술창이 스크롤되면 안 된다.
       래퍼가 패널을 못 담으면 그만큼만 필드를 양보시킨다(사용자 값은 그 선까지만 존중). */
    if(_fieldUser && _fieldH > needField) _fieldH = Math.max(softMin, needField);

    /* ── 진단 훅(v191): window.__layoutDiag=true 면 매 패스의 클램프 입력·출력을 기록.
       검증 실패가 제품 수정으로 사라지지 않을 때 판정 과정을 전수 기록한다(검증 원칙). */
    if(window.__layoutDiag){
      (window.__layoutLog||(window.__layoutLog=[])).push({t:Math.round(performance.now()),
        gh, need:_panelNeed, needField, softMin, fieldMin, fieldMax, user:_fieldUser,
        fH:_fieldH, hh, cwMin, lineH:+lineH.toFixed(2), cwPad, gap,
        lastKids:(cw?[...cw.children].slice(-3).map(e=>+e.getBoundingClientRect().height.toFixed(1)):[])});
      if(window.__layoutLog.length>400) window.__layoutLog.shift();
    }
    const wrapH = Math.round(gh - _fieldH);
    /* v195: fieldCanvas 높이는 위의 viewport별 고정 최대치만 사용한다.
       현재 field-w 높이에 맞춰 바꾸면 접기/펼치기마다 버퍼 재할당이 재발한다. */

    let panelH = 0;
    if(shown){
      if(body){
        /* 자리가 충분하면 상한을 걸지 않는다 → 스크롤이 생기지 않는다.
           사용자가 필드를 크게 끌어 자리가 모자랄 때만 상한을 건다(그때는 스크롤이 정상). */
        if(folded){ tacBodySetH(body, 0); }   // 접힘: height 0 으로 전이
        else {
          /* ⚠ height 는 max-height 와 달리 **실높이 그 자체**다.
             max-height 시절의 `max(allow, nat)` 를 그대로 옮기면 안 된다 —
             명시 height=allow → 패널 rect ↑ → _panelNeed ↑ → 필드 ↓ → allow ↑ 의
             **양성 피드백**으로 mini 본문이 428px 까지 부풀었다(프레임 분해 실측).
             (그 시절에도 상한만 allow 였을 뿐 실높이는 nat 이었다.)
             목표 = 자연 높이. 자리가 모자랄 때만 허용치로 잘린다(그때의 스크롤은 정상, R5). */
          /* v202: 전술창은 **오버레이**다(CSS: position:absolute). 중계 래퍼 안에
             들어갈 필요가 없다 — 래퍼 기준(wrapH−hh−cwMin)으로 묶으면 필드를 더 이상
             깎지 않게 된 뒤로는 허용치가 60px 까지 쪼그라들어 본문이 22px 로 잘린다
             (실측: 자연 152 → 렌더 62). v188 이 보고한 '구종 라벨·버튼 상단 잘림'이다.
             ⚠ v191 이 경고한 양성 피드백(height=allow → _panelNeed↑ → 필드↓ → allow↑)은
               **끊겼다** — 필드 높이가 더 이상 _panelNeed 를 보지 않기 때문이다.
             허용치는 CSS 상한(max-height:60vh)과 같은 기준으로 둔다. */
          const allow = Math.max(60, Math.round(gh * 0.6));   // 패널 전체 허용치
          const nat   = tacBodyNat(body);
          /* 구 판정식 그대로: '패널需(머리+본문) ≤ allow' 면 본문은 자연 높이,
             모자랄 때만 allow−headH 로 잘린다(그때의 스크롤은 정상, R5 예외).
             ⚠ min(nat, allow−headH) 로 합치면 PC mini 처럼 nat 이 allow 안에는
               들지만 allow−headH 는 넘는 경계에서 불필요한 스크롤이 생긴다
               (v190 ④ 실측 회귀로 확인). */
          /* v193: v192는 같은 단계의 필드 높이를 고정하려고 남는 래퍼 높이를 tactic-body에
             강제로 먹였다. 그 결과 공격 mini 자연 본문 109px가 245px까지 늘어나 큰 빈 전술창이
             생겼다. 전술창은 다시 **자연 높이**를 쓴다. 같은 단계에서 남는 높이는 아래의 문자중계가
             흡수하므로 필드/카메라 고정과 자연 크기를 동시에 지킨다. */
          const target = (headH + nat <= allow) ? nat
                                                : Math.max(0, Math.round(allow - headH));
          tacBodySetH(body, target);
        }
      }
      /* ⚠ v191 시도 정리: 박스(.tactic-box)에 명시 높이를 주는 방식은
         max-height 와 어긋나 본문이 스크롤되고(m360 mini) 값이 진동했다.
         → 명시 높이는 쓰지 않는다. 높이 전이는 **본문 max-height 전이**(CSS)와
           래퍼·필드·예약 보간(JS)이 함께 담당한다. */
      panelH = Math.round(p.getBoundingClientRect().height);
      /* ⚠ v191 시도 기록 — 박스(.tactic-box) 높이를 직접 다루는 방식은 두 번 다 실패했다.
           ⒜ 상시 지정  → max-height 와 어긋나 본문이 스크롤되고 값이 1~3px 진동
           ⒝ 1회성 전이 → overflow:hidden 이 본문을 잘라 스크롤·컬럼 합 붕괴
         패널 높이 전이는 **본문 max-height(CSS)** 와 **래퍼·필드·예약 보간(JS)** 이 담당한다.
         이닝 전환처럼 내용이 통째로 바뀌는 순간의 잔여 급변은 남아 있다(아래 부채 참조). */
      _panelReserve = panelH;
    } else {
      /* ══ v201: 전술창이 숨겨지면 그 자리를 **문자중계가 가져간다** ══════════════
         [문제] v57 이후 숨겨진 전술창의 높이를 그대로 예약해 두었다. 자동 진행에서는
           전술창이 한 번도 뜨지 않으므로 그 자리가 통째로 빈 공간으로 남는다
           (실측: 휴대전화 화면의 26.9% = 678 px 이 단일 빈 띠).
           게다가 문자중계는 cwMin(3줄)에 고정돼 있어 빈 공간이 더 도드라졌다.
         [v57의 이유는 이미 사라졌다] 당시 근거는 "display:none 이면 필드가 늘어나
           매 투구마다 카메라가 재계산되어 시점이 튄다" 였다. v198에서 화면 배율 기준이
           `frameH = 캔버스 높이 − 하단 바`(뷰포트별 고정)로 바뀌어 **필드 높이와 무관**해졌다.
         [조치] 필드 높이(_fieldH)는 전술창이 있을 때 기준 그대로 유지하고
           (그래야 전술창이 뜨고 사라질 때 필드가 움직이지 않는다),
           래퍼 안의 예약만 0으로 내린다. `.cw` 는 flex:1 이라 그만큼 저절로 늘어난다.
         ⚠ 여기서 `_panelReserve` 를 다시 쓰면 빈 띠가 그대로 돌아온다. */
      panelH = 0;
    }
    panelH = Math.min(panelH, Math.max(0, wrapH - hhB - cwMin));

    /* 적용 — 필드는 그대로, 래퍼 안에서만 나눈다 */
    /* ★ v191: 필드·래퍼 높이를 **즉시 대입하면 한 프레임에 100~150px 점프**한다
       (실측: mini→full 104px, full→fold 123px, 이닝 전환 148px).
       패널 자체는 CSS 전이로 부드럽게 움직이는데 필드만 툭 끊겨 보였다.
       → 목표값을 두고 매 프레임 지수 감쇠로 따라가게 한다.
       ⚠ 드래그 중에는 손가락을 그대로 따라가야 하므로 즉시 적용한다. */
    applyColumnHeights(fw, wrap, _fieldH, wrapH);
    /* ⚠ v190: 예약은 **실제 패널 높이 이상**이어야 한다.
       _panelNeed 를 8px 격자로 스냅하면서(재현성 확보) 예약이 패널보다 작아질 수 있고,
       그러면 전술창 아래쪽이 중계 영역을 침범한다(실측: 패널 202 / 예약 192). */
    const realPanelH = (p && !p.classList.contains('hidden'))
      ? Math.round(p.getBoundingClientRect().height) : panelH;
    /* ⚠ v191: 예약(padding-bottom)도 즉시 대입하면 한 프레임에 144px 튄다(실측).
       래퍼 높이와 같은 보간기에 태운다. */
    const reserve = Math.max(panelH, realPanelH);
    /* ★ 문자중계 높이.
       v193·v195는 "정확히 3줄"로 못 박았다. 전술창이 **항상 자리를 예약**하던 시절에는
       그래야 레이아웃이 안정적이었다. v201에서 숨겨진 전술창의 예약을 풀었으므로,
       그 자리는 이제 문자중계가 가져간다.
         · 전술창이 떠 있으면 → 예약이 있으니 결과는 그대로 3줄(기존 동작 유지)
         · 전술창이 없으면(자동 진행) → 래퍼를 꽉 채워 9줄 안팎이 된다
       3줄은 이제 '최대'가 아니라 **최소**다. 한 장면에서 2~3줄이 동시에 들어오는 구간이 있어
       (실측: 0.3초에 4줄) 3줄 창에서는 결정적인 문구를 읽을 수 없었다. */
    /* ⚠ v213: cwMin 을 **무조건 바닥**으로 쓰면 자리가 없는 프레임에서도 91px 상자를
       만들어, 그 상자가 래퍼 content-box 밖(=예약 영역)으로 밀려 내려간다.
       예약 영역은 곧 전술창 자리이고 전술창은 불투명하므로 중계가 통째로 사라진다
       (실측: cw 666~757 vs 전술창 top 650 — 세 줄 전부 뒤에 깔렸다).
       3줄은 '자리가 있을 때의 보장'이지 '자리가 없을 때의 강제'가 아니다.
       자리 보장은 위의 needField(= gh − 핸들 − cwMin − 전술창)가 이미 하고 있다.
       ⚠ cwAvail ≥ cwMin 이면 Math.max(24, ·) 는 그대로 cwAvail 이므로
         '전술창이 없으면 래퍼를 꽉 채운다'(v201)도 그대로 성립한다. */
    const cwAvail = Math.round(wrapH - hhB - reserve);
    const cwH = Math.max(24, cwAvail);
    /* ⚠ v213: 예약은 '핸들 + 중계 상자'가 래퍼 content-box 안에 들어가고 **남는 만큼**이다.
       필드 보간 중처럼 자리가 모자란 프레임에서 예약을 그대로 밀어 넣으면
       중계 상자가 다시 오버레이 뒤로 내려간다. */
    setColPad(wrap, Math.max(0, Math.min(reserve, Math.round(wrapH - hhB - cwH))));
    /* v196: 위에서 realPanelH까지 포함해 계산한 예약값을 panelH로 다시 덮지 않는다.
       전이 중 실제 패널이 목표값보다 큰 프레임에서 예약이 먼저 줄어드는 경로가
       소형 화면의 과대/겹침 재계산을 유발할 수 있었다. */
    /* ⚠ v215: 예전에는 여기서 **목표값** cwH 를 그대로 대입했다. 래퍼 높이와 예약은
       보간기가 프레임마다 조금씩 옮기는데 중계만 한 번에 점프해, 전술창이 부드럽게
       움직이는 동안 중계창만 툭 끊겼다(되살린 verify_v191 실측: 한 프레임 104px,
       6624 px/s — 상한 1400). 보간기가 **실제로 적용한** 값에서 다시 구한다. */
    syncCwHeight();
  } finally { _layoutBusy = false; }
}

/* 핸들 드래그 — 래퍼 목표 높이를 받아 **필드 앵커**로 환산한다. */
function cwSetUserHeight(h){
  _colInstant = true;                              // 드래그는 손가락을 그대로 따라간다
  try{ return cwSetUserHeightInner(h); } finally { _colInstant = false; }
}
function cwSetUserHeightInner(h){
  const sg = document.getElementById('s-game');
  const gh = sg ? sg.getBoundingClientRect().height : 0;
  if(!gh) return;
  _fieldH = Math.round(gh - Math.max(0, h||0));
  _fieldUser = true;                 // 이후로는 사용자 값이 우선한다
  layoutGameColumn();
}
function cwGetUserHeight(){
  const sg = document.getElementById('s-game');
  const gh = sg ? sg.getBoundingClientRect().height : 0;
  return (gh && _fieldH) ? Math.round(gh - _fieldH) : 0;
}

/* 하위호환 별칭 — 기존 호출 지점을 그대로 둔다 */
function syncTacticSpacing(){ layoutGameColumn(); }
function clampCommentary(){ layoutGameColumn(); }
function fitGameColumn(){ layoutGameColumn(); }

let _tacSyncQueued = false;
function queueTacticSync(){
  if(_tacSyncQueued) return;
  _tacSyncQueued = true;
  requestAnimationFrame(()=>{ _tacSyncQueued = false; layoutGameColumn(); });
}
function scheduleTacticSync(){
  requestAnimationFrame(layoutGameColumn);
  [40, 100, 220, 400].forEach(ms=> setTimeout(layoutGameColumn, ms));
}
function watchTacticPanel(){
  const p = document.getElementById('tactic-panel');
  if(!p || _tacRO || !window.ResizeObserver) return;
  /* ⚠ 콜백 안에서 크기에 영향 주는 DOM 을 바꾸면 ResizeObserver loop 로 판정돼
     콜백이 중단된다(v183 실측). 예약만 하고 다음 프레임에 적용한다. */
  _tacRO = new ResizeObserver(()=> queueTacticSync());
  _tacRO.observe(p);
  const sg = document.getElementById('s-game');
  if(sg) _tacRO.observe(sg);
}

/* ★ v191 최종: 본문 높이는 **height 단일 제어**다.
   [실측으로 확정한 원인] 20-v183.css §8 이 `.tactic-body{max-height:none !important;
   transition:height .58s ...}` 로 바뀌었는데 JS 는 max-height 를 계속 썼다.
   !important 가 인라인 max-height 를 이기므로 **JS 의 모든 상한 쓰기
   (전환 앵커·접힘 0px·보간 축소)가 사문화**됐고, height 는 아무도 쓰지 않아
   auto 상태로 내용이 즉시 확정됐다 — mini→full 에서 body 가 한 프레임에
   109→212(+103) 튀고(oppo+68/sit+19/btns+6, 프레임 분해 실측),
   fold 에선 max-height:0 이 무시되어 body 202px 가 투명하게 남아 있었다.
   → height 를 항상 명시값으로 유지한다. 내용이 바뀌어도 높이는 그대로이고,
     다음 프레임에 layoutGameColumn 이 새 목표를 쓰면 CSS 전이(.58s)가 메운다. */
function tacBodyNat(body){
  /* ⚠ scrollHeight 는 clientHeight 를 바닥으로 갖는다 — 명시 height(106)보다
     내용(99+pad)이 작아지면 SH=106 으로 읽혀 natural 이 제약값에 잠긴다
     (PC mini 실측: allow 144 → body 106 → SH 106 → natural 144 → allow 144 고착,
      필요 147과 3px 차로 본문이 스크롤됐다). 내용을 자식 rect 로 직접 잰다. */
  const cs=getComputedStyle(body);
  const pt=parseFloat(cs.paddingTop)||0, pb=parseFloat(cs.paddingBottom)||0;
  const bt=body.getBoundingClientRect().top;
  let bottom=0;
  for(const el of body.children){
    const es=getComputedStyle(el);
    if(es.display==='none') continue;
    const r=el.getBoundingClientRect();
    bottom=Math.max(bottom, r.bottom + (parseFloat(es.marginBottom)||0));
  }
  if(!bottom){                                  // 자식이 전혀 없을 때만 폴백
    const pad=pt+pb;
    return body.scrollHeight + (cs.boxSizing==='border-box' ? 0 : pad);
  }
  const inner = bottom - bt;                    // border-top≈0, pt 는 rect 에 이미 포함
  return Math.round(inner + pb + (cs.boxSizing==='border-box' ? 0 : 0));
}
function tacBodySetH(body, px, immediate){
  const v=Math.max(0,Math.round(px))+'px';
  if(body.style.height===v) return;
  if(immediate || !body.style.height){
    /* 최초 지정(또는 명시 요청)은 전이 없이 심는다 — auto→px 는 전이가 성립하지
       않아 어차피 스냅이고, 스냅을 '값을 심는 순간' 한 번으로 한정한다. */
    const tr=body.style.transition;
    body.style.transition='none';
    body.style.height=v;
    void body.offsetHeight;                 // 리플로우로 시작점 확정
    body.style.transition=tr;
    return;
  }
  body.style.height=v;                      // 숫자→숫자: CSS 전이가 받는다
}

/* ★ v191: 전술창 **내용 교체**(투수창 ↔ 타자창)는 CSS 전이로 덮이지 않는다.
   innerHTML 이 바뀌면 높이가 즉시 확정되어 한 프레임에 60~130px 튄다(실측).
   → FLIP 과 같은 원리로 처리한다.
       ① 교체 직전 현재 본문 높이를 **명시값으로 고정**한다
       ② 내용을 바꾼다
       ③ 다음 프레임에 새 높이로 전이시킨다(기존 max-height 전이가 받아준다)
   ⚠ .tactic-box 에 height 를 주는 방식은 v191 에서 시도했다가 철회했다
     (max-height 와 어긋나 본문이 스크롤되고 값이 진동). 본문 max-height 만 다룬다. */
let _tacSwapRaf = 0;
// (v191: _tacFoldPending / _tacNoShrinkUntil 선언은 layoutGameColumn 앞으로 이동했다)
function tacticContentSwap(mutate){
  const p = document.getElementById('tactic-panel');
  const body = p ? p.querySelector('.tactic-body') : null;
  const box = document.getElementById('tactic-box');
  if(!body || !p || p.classList.contains('hidden') || (box && box.classList.contains('folded'))){
    if(typeof mutate === 'function') mutate();
    return;
  }
  const reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if(reduce){ if(typeof mutate === 'function') mutate(); return; }
  /* height 가 아직 명시돼 있지 않으면 지금 값을 심는다(전이 출발점).
     이미 명시돼 있으면 내용이 바뀌어도 높이는 움직이지 않는다. */
  if(!body.style.height) tacBodySetH(body, body.getBoundingClientRect().height, true);
  if(typeof mutate === 'function') mutate();     // 내용 교체 — 높이는 고정 상태
  if(_tacSwapRaf) cancelAnimationFrame(_tacSwapRaf);
  _tacSwapRaf = requestAnimationFrame(()=>{      // ③ 새 높이로 전이
    _tacSwapRaf = 0;
    try{ if(typeof layoutGameColumn === 'function') layoutGameColumn(); }catch(e){}
  });
}

function showTacticPanel(on){
  const p=document.getElementById('tactic-panel');
  if(!p) return;
  p.style.display='';                       // 인라인 display 잔재 제거 → CSS(.docked{display:flex}) 적용
  p.classList.toggle('hidden', !on);
  if(on) p.classList.remove('locked');      // 다시 열 때 잠금 해제
  // v68: 커맨드창이 absolute 오버레이라, 켜질 때 문자중계 하단이 가려지지 않도록
  //   중계 래퍼에 'panel-open' 을 걸어 하단 여백을 확보한다.
  const sg=document.getElementById('s-game');
  if(sg) sg.classList.toggle('panel-open', !!on);
  if(on){
    watchTacticPanel();
    scheduleTacticSync();
  } else {
    /* v196: 숨겨진 패널의 locked 상태는 다음 자동/스킵 구간까지 살아 있을 이유가 없다.
       잠금은 '현재 투구 연출 중 선택지 비활성'에만 유효하다. */
    p.classList.remove('locked');
    scheduleTacticSync();      // 패널이 사라진 만큼 중계가 넓어진다
  }
}
// v67: 투구 확정 후 '창을 숨겼다 다시 여는' 대신, 창은 그대로 두고 잠금(딤+버튼 비활성)만 건다.
//   기존엔 done()마다 showTacticPanel(false) → 다음 choosePitch에서 showTacticPanel(true) 라
//   매 투구 커맨드창이 꺼졌다 켜지는 깜빡임이 있었다. 잠금 방식으로 깜빡임을 제거한다.
function lockTacticPanel(){
  const p=document.getElementById('tactic-panel');
  if(!p) return;
  p.classList.add('locked');                // CSS: pointer-events:none + opacity 저하
}
/* ★ v191: 단계 전환(mini↔full)은 **표시할 내용 자체가 달라진다**.
   max-height 는 그대로인데 본문이 커져 한 프레임에 43~103px 튄다(실측: mh 152px 고정, 149→192).
   내용 교체와 같은 처리를 적용한다 — 현재 높이를 고정하고, 바꾼 뒤, 다음 프레임에 전이. */
function applyTacticFold(){
  /* height 단일 제어에서는 내용(클래스)이 바뀌어도 본문 높이가 움직이지 않는다.
     다음 프레임에 layoutGameColumn 이 새 목표 height 를 쓰면 CSS 전이가 메운다.
     (이전의 max-height 앵커/축소 금지 구간은 §8 !important 에 막혀 사문화된
      상태였다 — 프레임 분해 실측으로 확인 후 제거) */
  const r = applyTacticFoldInner();
  requestAnimationFrame(()=>{ try{ if(typeof layoutGameColumn==='function') layoutGameColumn(); }catch(e){} });
  return r;
}
function applyTacticFoldInner(){
  const box=document.getElementById('tactic-box');
  if(!box) return;
  if(_tacticView!=='fold' && _tacticView!=='mini' && _tacticView!=='full') _tacticView='mini';
  _tacticFolded = (_tacticView === 'fold');           // 하위호환
  box.classList.toggle('folded', _tacticView === 'fold');
  box.classList.toggle('mini',   _tacticView === 'mini');
  // 전술창을 접으면 문자중계 영역이 넓어진다(고정형 레이아웃)
  const cw=document.getElementById('cw-wrap');
  if(cw) cw.classList.toggle('expanded', _tacticView === 'fold');
  // 양끝 단계에서 해당 버튼을 비활성 표시
  const sh=document.getElementById('tactic-shrink'), ex=document.getElementById('tactic-expand');
  if(sh){ sh.classList.toggle('off', _tacticView==='fold'); sh.title = (_tacticView==='full')?'축약':'접기'; }
  if(ex){ ex.classList.toggle('off', _tacticView==='full'); ex.title = (_tacticView==='fold')?'축약':'전체'; }
  /* v182: 단계가 바뀌면 패널 높이가 달라진다. ResizeObserver 가 없거나 아직 안 붙은
     환경을 위해 다음 프레임에 한 번 직접 맞춘다(있으면 RO 가 이어서 정밀 보정). */
  watchTacticPanel();
  scheduleTacticSync();
}
function openSubMenu(){
  const deck=G.battle.result.deck1;
  const avail=availBullpen(deck);
  if(!avail.length){ addComm('교체 가능한 불펜이 없습니다','c-info'); return; }
  $('sub-cur').textContent = `현재 투수: ${deck.pitcher.name} (체력 ${Math.round(deck.pitcher.stamina||100)}%)`;
  $('sub-btns').innerHTML = avail.map(p=>
    `<button class="tactic-btn" onclick="confirmSub('${p.id}')">${p.name}<br><span style="font-size:.72em;color:#ffd700">방어 ${p.def}</span></button>`
  ).join('') + `<button class="tactic-btn" style="border-color:#445;color:#9ab" onclick="closeSubMenu()">취소</button>`;
  $('sub-panel').style.display='flex';
}
function confirmSub(pid){
  const deck=G.battle.result.deck1;
  const np=(deck.bullpen||[]).find(p=>p&&p.id===pid);
  if(np) doSubstitute(deck, np);
  closeSubMenu(); updateSubBtn();
  // 투구 선택창이 떠 있으면(투수 선택 중 교체) 교체 버튼 가용성·체력 표시 갱신
  const tp=$('tactic-panel');
  if(tp && tp.style.display!=='none'){
    const tsb=$('tactic-sub-btn'); if(tsb) tsb.style.display = subAvailable() ? 'block' : 'none';
    const sit=$('tactic-sit'); if(sit && deck.pitcher) sit.textContent = sit.textContent.replace(/체력 \d+%/, `체력 ${Math.round(deck.pitcher.stamina||100)}%`);
  }
}
function closeSubMenu(){ const p=$('sub-panel'); if(p) p.style.display='none'; }

// AI 자동 교체: 체력 소진 또는 위기(득점권)+체력 저하
function maybeAISub(deck, bases, outs){
  const avail=availBullpen(deck); if(!avail.length) return;
  const pit=deck.pitcher; const st = typeof pit.stamina==='number'?pit.stamina:100;
  const crisis = !!(bases[1]||bases[2]);          // 2·3루 = 득점권 위기
  if(st<=22 || (crisis && st<=55)){
    const best = avail.slice().sort((a,b)=>b.def-a.def)[0];   // 가장 좋은 불펜
    doSubstitute(deck, best);
  }
}

// 실시간 반이닝 진행 (3아웃까지, 득점권에서 작전 개입)
// 매 투구 노림 선택(유저 공격) — 이 투구에 노릴 코스(또는 지켜보기). 상대 투수 코스 이력 표시.
function choosePitchGuess(pitcher, batter, bases, balls, strikes){
  return new Promise(resolve=>{
    const panel=document.getElementById('tactic-panel');
    if(!panel || gameSkipped || inningSkip){ resolve(null); return; }
    document.getElementById('tactic-title').textContent='🎯 노림 (이 투구)';
    document.getElementById('tactic-sit').textContent = `${balls}-${strikes} · 코스 노림 적중 시 강한 타구 / 빗나가면 헛스윙↑`;
    const oppEl=document.getElementById('tactic-oppo');
    tacticContentSwap(()=>{ if(oppEl){ oppEl.innerHTML = tacticOppoHTML((typeof oppPitcherInfoHTML==='function'?oppPitcherInfoHTML(pitcher):''), matchupLogHTML(true, G._curPitcherName)); oppEl.style.display = oppEl.innerHTML?'block':'none'; } });
    const tsb=document.getElementById('tactic-sub-btn'); if(tsb) tsb.style.display='none';
    const _box=document.getElementById('tactic-box'); if(_box) _box.classList.remove('has-sub');
    const opts=[['🎯 몸쪽','몸쪽'],['🎯 한가운데','한가운데'],['🎯 바깥쪽','바깥쪽'],['👀 지켜보기',null]];
    // v55: 타자 선택지는 1줄(4열). flex-wrap 제거 + flex:1 1 0 으로 균등 분할.
    document.getElementById('tactic-btns').innerHTML =
      `<div style="display:flex;gap:5px;width:100%">`+
      opts.map((o,i)=>`<button class="tactic-btn pg" data-i="${i}" style="flex:1 1 0;min-width:0;padding:10px 2px;font-size:.78em;white-space:nowrap">${o[0]}</button>`).join('')+`</div>`;
    showTacticPanel(true); applyTacticFold();
    const done=(v)=>{ _pendingSkipResolve=null; lockTacticPanel(); resolve(v); };
    _pendingSkipResolve=()=>done(null);
    panel.querySelectorAll('.pg').forEach(b=> b.onclick=()=> done(opts[+b.dataset.i][1]));
  });
}

// ════ 라이브 투구 단위 타석 (STAGE 2) — 매 구 유저/AI 선택이 그 투구 판정에 직접 반영 ════
//   유저 수비: 매 구 choosePitch(구종·코스). 유저 공격: 매 구 choosePitchGuess(노림/지켜보기)를 직접 선택.
//   AI 타자(유저 수비 시)는 투수 직전 코스 반복을 읽어 가끔 그 코스를 노림 → 심리전 성립.
//   결과는 playEvent(_liveBuildup)가 애니메이션. 이벤트 계약은 simulateOneAB와 동일.
// ════════════ 마스터(테스트) 모드 ════════════
// 좌상단 버전 표시를 클릭하면 상황 목록이 열리고, 선택한 상황을 '다음 투구/타석'에서 강제 발생시킨다.
//   · 경기 흐름에 맞지 않는 상황(주자 없는데 도루/병살 등)은 선택 목록에서 잠금 처리.
//   · 1회 발동 후 자동 해제(원샷).
let MASTER = { armed:null };   // {id, label, kind}

const MASTER_CASES = [
  // kind: 'ab'=타석 결과 강제 / 'tactic'=작전 강제 / 'meta'=특수
  { id:'single',    label:'1루타',            kind:'ab',   need:'none' },
  { id:'double',    label:'2루타',            kind:'ab',   need:'none' },
  { id:'triple',    label:'3루타',            kind:'ab',   need:'none' },
  { id:'hr',        label:'홈런',             kind:'ab',   need:'none' },
  { id:'grandslam', label:'만루 홈런',        kind:'ab',   need:'loaded' },
  { id:'so',        label:'삼진',             kind:'ab',   need:'none' },
  { id:'ground',    label:'내야 땅볼 아웃',   kind:'ab',   need:'none' },
  { id:'fly',       label:'외야 플라이 아웃', kind:'ab',   need:'none' },
  { id:'dp',        label:'병살타',           kind:'ab',   need:'r1_lt2out' },
  { id:'tp',        label:'삼중살(트리플플레이)', kind:'ab', need:'r12_0out' },
  { id:'walk',      label:'볼넷',             kind:'ab',   need:'none' },
  { id:'hbp',       label:'사구(몸에 맞는 공)', kind:'ab', need:'none' },
  { id:'hbp_bench', label:'사구 → 벤치클리어링', kind:'ab', need:'none' },
  { id:'error',     label:'실책 출루',        kind:'ab',   need:'none' },
  { id:'wild',      label:'악송구(한 베이스 더)', kind:'ab', need:'none' },
  { id:'steal2',    label:'도루 시도(1→2루)', kind:'tactic', need:'r1' },
  { id:'steal3',    label:'도루 시도(2→3루)', kind:'tactic', need:'r2' },
  { id:'homesteal', label:'홈스틸 시도',      kind:'tactic', need:'r3' },
  { id:'bunt',      label:'희생번트',         kind:'tactic', need:'runner' },
  { id:'hitrun',    label:'히트앤런',         kind:'tactic', need:'r1' },
  { id:'ibb',       label:'고의사구',         kind:'tactic', need:'none' },
];

// 현재 경기 상황에서 해당 케이스가 가능한지
function masterFeasible(c, bases, outs){
  const b = bases || [null,null,null];
  switch(c.need){
    case 'none':      return true;
    case 'r1':        return !!b[0];
    case 'r2':        return !!b[1];
    case 'r3':        return !!b[2];
    case 'runner':    return !!(b[0]||b[1]||b[2]);
    case 'loaded':    return !!(b[0]&&b[1]&&b[2]);
    case 'r1_lt2out': return !!b[0] && (outs||0)<2;
    // 삼중살: 실제 규칙대로 **무사 + 최소 1·2루**
    case 'r12_0out':  return !!b[0] && !!b[1] && (outs||0)===0;
    default: return true;
  }
}
// 무장된 케이스를 소비(1회성).
//   bases/outs를 넘기면 '지금 이 타석에서 실제로 가능한지' 재확인하고,
//   불가능하면 소비하지 않고 그대로 무장 상태를 유지한다(조건이 갖춰질 때까지 대기).
function masterTake(kind, bases, outs){
  const m=MASTER.armed;
  if(!m || m.kind!==kind) return null;
  if(bases){
    const c=MASTER_CASES.find(x=>x.id===m.id);
    if(c && !masterFeasible(c, bases, outs)) return null;   // 조건 미충족 → 대기
  }
  MASTER.armed=null; renderMasterPanel();
  return m;
}
// 타석 결과 강제 → term 형태로 반환
function masterTerm(id){
  const t = _masterTermRaw(id);
  if(t) t._forced = true;   // v87: 강제 결과 표식 — 라이브 경로의 확률 롤(실책 3%, 자연 병살 28% 등)이
                            //   강제 의도를 덮어쓰지 않도록 한다. 무장 없는 실플레이에는 존재하지 않는 플래그.
  return t;
}
function _masterTermRaw(id){
  switch(id){
    case 'single': return {outcome:'1루타'};
    case 'double': return {outcome:'2루타'};
    case 'triple': return {outcome:'3루타'};
    case 'hr': case 'grandslam': return {outcome:'홈런'};
    case 'so': return {outcome:'out', outType:'삼진'};
    case 'ground': return {outcome:'out', outType:'내야땅볼'};
    case 'fly': return {outcome:'out', outType:'플라이볼'};
    case 'dp': return {outcome:'out', outType:'내야땅볼', _forceDP:true};
    case 'walk': return {outcome:'볼넷'};
    case 'hbp': case 'hbp_bench': return {outcome:'볼넷', mistake:'사구', _forceBench:(id==='hbp_bench')};
    case 'error': return {outcome:'out', outType:'내야땅볼', _forceError:true};
    case 'wild': return {outcome:'1루타', _forceWild:true};
    case 'tp':   return {outcome:'out', outType:'내야땅볼', _forceTP:true};
  }
  return null;
}

// ── 마스터 패널 UI ──────────────────────────────────────────
function currentBasesOuts(){
  // 화면(주자 액터)·논리 상태를 함께 참조: 진행 중 하프이닝의 bases/outs를 전역에 노출해둔다.
  const b = (window._liveBases) || [null,null,null];
  const o = (typeof window._liveOuts==='number') ? window._liveOuts : 0;
  return {bases:b, outs:o};
}

// ════════════════ v92: 마스터 — 유저 상태 조정 ════════════════
//  진입: 로비 프로필(아바타/닉네임) 클릭.
//  ⚠ 개발/QA 전용. 실서비스에서는 MASTER_USER.enabled 를 false 로 두거나
//    이 블록을 통째로 제거한다(서버 연동 후에는 어차피 서버가 값을 거부한다).
const MASTER_USER = { enabled: true };

function toggleUserMasterPanel(){
  if(!MASTER_USER.enabled) return;
  const ex = document.getElementById('user-master-panel');
  if(ex){ ex.remove(); return; }
  const p = document.createElement('div');
  p.id = 'user-master-panel';
  p.style.cssText = 'position:fixed;inset:0;z-index:9600;background:rgba(3,8,20,.88);'
    + 'display:flex;align-items:center;justify-content:center;padding:16px';
  p.addEventListener('click', e=>{ if(e.target===p) p.remove(); });
  document.body.appendChild(p);
  renderUserMasterPanel();
}
function closeUserMaster(){ const p=document.getElementById('user-master-panel'); if(p) p.remove(); }

function _umRow(label, body){
  return '<div style="display:flex;align-items:center;gap:8px;padding:7px 0;border-bottom:1px solid #223046">'
    + '<span style="flex:0 0 76px;font-size:.74em;color:#9ab">'+label+'</span>'
    + '<div style="flex:1;display:flex;gap:5px;flex-wrap:wrap">'+body+'</div></div>';
}
function _umBtn(fn, txt, color){
  return '<button onclick="'+fn+'" style="padding:5px 9px;border:0;border-radius:6px;font-size:.72em;'
    + 'font-weight:900;cursor:pointer;background:'+(color||'#26507f')+';color:#fff">'+txt+'</button>';
}

// v167: 프로필 메뉴의 마스터 탭에 같은 내용을 그린다(딤·닫기 버튼 없이 본문만).
function renderUserMasterInto(host){
  if(!host || typeof MASTER_USER==='undefined' || !MASTER_USER.enabled) return;
  host.innerHTML = userMasterBodyHTML(true);
}

function renderUserMasterPanel(){
  const p = document.getElementById('user-master-panel'); if(!p) return;
  p.innerHTML = userMasterBodyHTML(false);
}

// embedded=true 면 프로필 탭용(래퍼 없음), false 면 독립 패널용(딤 박스 + 닫기).
function userMasterBodyHTML(embedded){
  const g = G.player, d = lbDaily();
  const w = (typeof lbWeekly==='function') ? lbWeekly() : {day:0, cycle:1};
  const missionRows = LB_MISSIONS.map((m,i)=>
    '<div style="display:flex;align-items:center;gap:6px;font-size:.72em;padding:2px 0">'
    + '<span style="flex:1;color:'+(lbDone(i)?'#22c55e':'#9ab')+'">'+(lbDone(i)?'✔':'○')+' '+m.name+'</span>'
    + _umBtn("umMission("+i+",true)", '달성', '#1d7a45')
    + _umBtn("umMission("+i+",false)", '해제', '#5a2a2a') + '</div>').join('');

  const wrapOpen = embedded
    ? '<div class="um-embed">'
    : '<div style="background:#0b1424;border:2px solid #ffd700;border-radius:12px;padding:16px;'
      + 'width:440px;max-width:95vw;max-height:90vh;overflow-y:auto;font-family:monospace;color:#fff">'
      + '<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">'
      +   '<b style="color:#ffd700;font-size:.92em">🛠 마스터 — 유저 상태</b>'
      +   '<span onclick="closeUserMaster()" style="cursor:pointer;color:#8fa6c8;padding:0 6px">✕</span></div>';
  return wrapOpen
    + '<div style="font-size:.66em;color:#7d8ca5;margin-bottom:10px;line-height:1.5">'
    +   '개발/QA 전용. 서버 연동 후에는 서버가 값을 거부하므로 로컬 모드에서만 동작합니다.</div>'

    + _umRow('포인트',
        '<input id="um-pts" type="number" value="'+(g.points||0)+'" style="width:92px;padding:4px 6px;border-radius:6px;border:1px solid #2c4straight;background:#111c30;color:#fff;font-family:monospace">'.replace('4straight','4a6b')
        + _umBtn("umSet('points')", '적용')
        + _umBtn("umAdd('points',1000)", '+1,000', '#1d5a7a')
        + _umBtn("umAdd('points',10000)", '+10,000', '#1d5a7a'))

    + _umRow('대전권',
        '<input id="um-tix" type="number" value="'+(g.tickets||0)+'" style="width:56px;padding:4px 6px;border-radius:6px;border:1px solid #2c4a6b;background:#111c30;color:#fff;font-family:monospace">'
        + _umBtn("umSet('tickets')", '적용')
        + _umBtn("umFullTicket()", '가득 채우기', '#1d5a7a')
        + _umBtn("umTicketTimer(0)", '타이머 리셋', '#4a3a1d'))

    + _umRow('승점/티어',
        '<input id="um-rp" type="number" value="'+(g.points2||0)+'" style="width:70px;padding:4px 6px;border-radius:6px;border:1px solid #2c4a6b;background:#111c30;color:#fff;font-family:monospace">'
        + _umBtn("umSet('points2')", '적용')
        + '<span style="font-size:.72em;color:#ffd700;align-self:center">현재 '+g.tier+'</span>')

    + _umRow('티어 지정',
        LB_TIER_STEP.map(t=>_umBtn("umTier('"+t[0]+"')", t[0], g.tier===t[0]?'#1d7a45':'#26507f')).join(''))

    + _umRow('전적', '승 '+(g.wins||0)+' / 패 '+(g.losses||0)+' &nbsp;'
        + _umBtn("umResetRecord()", '전적 초기화', '#5a2a2a'))

    + '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #223046">'
    +   '<div style="font-size:.74em;color:#9ab;margin-bottom:4px">데일리 미션 <span style="color:#7d8ca5">('+d.date+')</span></div>'
    +   missionRows
    +   '<div style="display:flex;gap:5px;margin-top:6px">'
    +     _umBtn("umDailyReset()", '오늘 미션 초기화', '#5a2a2a')
    +     _umBtn("umDailyAll()", '전부 달성', '#1d7a45')
    +     _umBtn("umDailyUnclaim()", '보상 미수령으로', '#4a3a1d')
    +   '</div></div>'

    + '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #223046">'
    +   '<div style="font-size:.74em;color:#9ab;margin-bottom:4px">주간 보상 '
    +     '<span style="color:#7d8ca5">('+(w.day||0)+'/'+WEEKLY_DAYS+' · '+(w.cycle||1)+'주기'
    +     (typeof weeklyCanClaim==='function' && weeklyCanClaim() ? ' · 오늘 수령 가능' : ' · 오늘 수령 완료')+')</span></div>'
    +   '<div style="display:flex;gap:5px;flex-wrap:wrap">'
    +     _umBtn("umWeeklyReset()", '초기화', '#5a2a2a')
    +     _umBtn("umWeeklyToday()", '오늘 수령 가능', '#1d7a45')
    +     _umBtn("umWeeklyAdvance()", '한 칸 진행', '#26507f')
    +     _umBtn("umWeeklyNearEnd()", '6칸까지 채우기', '#4a3a1d')
    +   '</div></div>'

    + '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #223046">'
    +   '<div style="font-size:.74em;color:#9ab;margin-bottom:4px">누적 뽑기 '
    +     '<span style="color:#7d8ca5">('+((g.gachaTotal||0)).toLocaleString()+'회 · '
    +     GACHA_MILESTONE.tier+' '+gachaMilestoneRate(g.gachaTotal||0)+'%)</span></div>'
    +   '<div style="display:flex;gap:5px;flex-wrap:wrap">'
    +     _umBtn("umGacha(100)", '+100', '#26507f')
    +     _umBtn("umGacha(500)", '+500', '#26507f')
    +     _umBtn("umGacha(-99999)", '0으로', '#5a2a2a')
    +   '</div></div>'

    /* v220 [사용자 지시] "마스터에 시즌 보상 수령 관련 메뉴도 넣을 것." */
    + (function(){
        if(!window.Season) return '';
        let done = 0, claimable = 0, claimed = 0, total = 0;
        try{ const st = Season.state(); total = SEASON_MISSIONS.length; claimed = (st.claimed||[]).length;
             SEASON_MISSIONS.forEach(m=>{ const p = Season.progress(m, st); if(p.done) done++; if(p.done && !p.claimed) claimable++; }); }catch(e){}
        return '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #223046">'
          + '<div style="font-size:.74em;color:#9ab;margin-bottom:4px">시즌 미션 보상 '
          +   '<span style="color:#7d8ca5">(달성 '+done+'/'+total+' · 수령 가능 <b style="color:#ffd700">'+claimable+'</b> · 수령 '+claimed+')</span></div>'
          + '<div style="display:flex;gap:5px;flex-wrap:wrap">'
          +   _umBtn("umSeasonAll()", '전부 달성', '#1d7a45')
          +   _umBtn("umSeasonClaimAll()", '수령 가능 전부 수령', '#1d5a7a')
          +   _umBtn("umSeasonUnclaim()", '수령 기록 초기화', '#4a3a1d')
          +   _umBtn("umSeasonReset()", '시즌 초기화', '#5a2a2a')
          + '</div></div>';
      })()

    + '<div style="margin-top:10px;padding-top:8px;border-top:1px solid #223046">'
    +   '<div style="font-size:.74em;color:#9ab;margin-bottom:5px">컬렉션 · 구장</div>'
    +   '<div style="display:flex;gap:5px;flex-wrap:wrap">'
    +     _umBtn("umGiveAllCards(1)", '전 카드 1장', '#26507f')
    +     _umBtn("umGiveAllCards(9)", '전 카드 9장', '#26507f')
    +     _umBtn("umClearCards()", '컬렉션 비우기', '#5a2a2a')
    +     _umBtn("umUnlockStadiums()", '구장 전체 해금', '#1d5a7a')
    +   '</div>'
    +   '<div style="font-size:.68em;color:#7d8ca5;margin-top:5px">보유 '+G.collection.length+'종 / 구장 '+(g.ownedStadiums||[]).length+'개</div>'
    + '</div>'

    /* v217: 히어로 패럴랙스 진단 섹션 제거 — 패럴랙스 자체를 걷어냈다(사용자 지시 "화면 움직임에 따른 히어로 이동 제거"). */
    + '<div style="margin-top:12px;display:flex;gap:6px">'
    +   _umBtn("umResetSave()", '세이브 초기화', '#7a1d1d')
    +   (embedded ? '' : _umBtn("closeUserMaster()", '닫기', '#444'))
    + '</div>' + (embedded ? '</div>' : '</div>');
}


function _umRefresh(){
  saveGame();
  if(typeof LB!=='undefined'&&LB.render) LB.render();
  renderUserMasterPanel();                                   // 독립 패널
  const host = document.getElementById('pf-master-host');    // v167: 프로필 메뉴 마스터 탭
  if(host) renderUserMasterInto(host);
}

function umSet(key){
  const map = {points:'um-pts', tickets:'um-tix', points2:'um-rp'};
  const el = document.getElementById(map[key]); if(!el) return;
  let v = parseInt(el.value, 10); if(isNaN(v)) return;
  if(key==='tickets') v = Math.max(0, Math.min(LB_TICKET_MAX, v));
  else v = Math.max(0, v);
  G.player[key] = v;
  if(key==='points2'){ if(G.player.tier===RANK_CHALLENGER) G.player.tier=RANK_TIERS[RANK_TIERS.length-1].name; updateTier(); rankState().reachedAt=Api.now(); }   // v239: 마스터로 점수를 바꾸면 챌린저는 다이아몬드부터 다시 판정
  _umRefresh();
}
function umAdd(key, n){ G.player[key] = Math.max(0,(G.player[key]||0)+n); _umRefresh(); }
function umFullTicket(){ G.player.tickets = LB_TICKET_MAX; G.ticketAt = Api.now(); _umRefresh(); }
function umTicketTimer(){ G.ticketAt = Api.now(); _umRefresh(); }
function umTier(name){
  const step = LB_TIER_STEP.find(t=>t[0]===name); if(!step) return;
  G.player.tier = name; G.player.points2 = step[1];
  _umRefresh();
}
function umResetRecord(){ G.player.wins = 0; G.player.losses = 0; _umRefresh(); }
function umMission(i, on){
  const d = lbDaily();
  if(i===0) d.att = on;
  if(i===1) d.battles = on ? Math.max(1, d.battles) : 0;
  if(i===2) d.trains  = on ? Math.max(1, d.trains)  : 0;
  if(i===3) d.battles = on ? Math.max(3, d.battles) : Math.min(d.battles, 2);
  _umRefresh();
}
function umDailyReset(){
  G.daily = { date: lbToday(), battles:0, trains:0, att:false, claimed:false };
  _umRefresh();
}
function umDailyAll(){ const d=lbDaily(); d.att=true; d.battles=3; d.trains=1; _umRefresh(); }
function umDailyUnclaim(){ lbDaily().claimed = false; _umRefresh(); }
// v217 — 시즌 미션 / 우편함 조작 (콘솔·마스터 패널용 보조. 13-season.js / 14-mailbox.js 가 없으면 아무것도 안 한다)
function umSeasonAll(){
  if(!window.Season) return;
  const st = Season.state();
  SEASON_MISSIONS.forEach(m=>{ if(typeof m.metric==='string') st.stats[m.metric] = Math.max(st.stats[m.metric]||0, m.target); });
  const today = lbToday(); while(st.stats.loginDays.length < 20) st.stats.loginDays.push(today+'#'+st.stats.loginDays.length);   // 출석 20일 채우기(표시용 더미 키)
  if(document.getElementById('ms-body') && typeof renderMissionScreen==='function') renderMissionScreen();
  _umRefresh();
}
/* v220 마스터: 수령 가능한 시즌 미션 보상을 실제 수령 경로(Api.claimSeason)로 전부 받는다 — 연출 없이 순서대로. */
async function umSeasonClaimAll(){
  if(!window.Season) return;
  const st = Season.state();
  const ids = SEASON_MISSIONS.filter(m=>{ const p = Season.progress(m, st); return p.done && !p.claimed; }).map(m=>m.id);
  let n = 0;
  for(const id of ids){ try{ const r = await Api.claimSeason(id); if(r && r.ok) n++; }catch(e){} }
  try{ saveGame(); }catch(e){}
  if(document.getElementById('ms-body') && typeof renderMissionScreen==='function') renderMissionScreen();
  if(typeof LB!=='undefined' && LB.render) LB.render();
  if(typeof gameToast==='function') gameToast('마스터', '시즌 보상 '+n+'건 수령 (대상 '+ids.length+')', '#1787ff');
  _umRefresh();
}
function umSeasonUnclaim(){
  if(!window.Season) return;
  const st = Season.state(); st.claimed = [];
  try{ saveGame(); }catch(e){}
  if(document.getElementById('ms-body') && typeof renderMissionScreen==='function') renderMissionScreen();
  _umRefresh();
}
function umSeasonReset(){ G.season = null; if(window.Season) Season.state(); if(document.getElementById('ms-body') && typeof renderMissionScreen==='function') renderMissionScreen(); _umRefresh(); }
function umMailReset(){ G.mail = null; if(window.Mailbox){ Mailbox.state(); if(document.getElementById('s-mail') && document.getElementById('s-mail').classList.contains('on')) Mailbox.render(); } _umRefresh(); }
// v167 — 주간 보상 / 누적 뽑기 조작
function umWeeklyReset(){ G.weekly = {date:null, day:0, cycle:1}; _umRefresh(); }
function umWeeklyToday(){ lbWeekly().date = null; _umRefresh(); }
function umWeeklyAdvance(){ const w=lbWeekly(); if(w.day>=WEEKLY_DAYS){ w.day=0; w.cycle++; } w.day++; w.date=lbToday(); _umRefresh(); }
function umWeeklyNearEnd(){ const w=lbWeekly(); w.day=WEEKLY_DAYS-1; w.date=null; _umRefresh(); }
function umGacha(n){ G.player.gachaTotal = Math.max(0, (G.player.gachaTotal||0) + n); _umRefresh(); }
function umGiveAllCards(n){
  ALL_CARDS.filter(c=>c.type!=='userchar').forEach(c=>{
    const e = colEntry(c.id);
    if(e) e.count = Math.max(e.count, n); else G.collection.push({cardId:c.id, count:n});
  });
  _umRefresh();
}
function umClearCards(){ G.collection = []; _umRefresh(); }
function umUnlockStadiums(){ G.player.ownedStadiums = STADIUM_ORDER.slice(); _umRefresh(); }
function umResetSave(){
  gameConfirm('세이브 초기화', '저장된 진행 상황을 모두 지우고 새로고침합니다.\n되돌릴 수 없습니다.', ()=>{
    resetSave(); location.reload();
  }, '초기화');
}

function toggleMasterPanel(){
  const ex=document.getElementById('master-panel');
  if(ex){ ex.remove(); return; }
  const p=document.createElement('div'); p.id='master-panel';
  p.style.cssText='position:fixed;top:26px;left:6px;z-index:9998;width:min(300px,86vw);max-height:72vh;overflow-y:auto;'
    +'background:rgba(6,10,22,.97);border:2px solid #ffd700;border-radius:10px;padding:9px;font-family:monospace;'
    +'box-shadow:0 8px 26px rgba(0,0,0,.7)';
  document.body.appendChild(p);
  renderMasterPanel();
}
function renderMasterPanel(){
  const p=document.getElementById('master-panel'); if(!p) return;
  const {bases, outs} = currentBasesOuts();
  const armed = MASTER.armed;
  let html = '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:6px">'
    +'<b style="color:#ffd700;font-size:.82rem">🛠 마스터 — 상황 강제</b>'
    +'<span onclick="toggleMasterPanel()" style="cursor:pointer;color:#8fa6c8;font-size:.9rem;padding:0 4px">✕</span></div>'
    +'<div style="font-size:.62rem;color:#7d8ca5;line-height:1.5;margin-bottom:7px">'
    +'선택 시 <b style="color:#9ecbff">다음 투구/타석</b>에 강제 발생합니다.<br>현재 흐름에 맞지 않는 상황은 잠깁니다.</div>';
  if(armed){
    html += '<div style="background:rgba(255,215,0,.14);border:1px solid #ffd700;border-radius:6px;padding:5px 7px;margin-bottom:7px;font-size:.7rem;color:#ffe9a0">'
      +'⏳ 대기 중: <b>'+armed.label+'</b> <span onclick="masterDisarm()" style="cursor:pointer;color:#ff8c8c;margin-left:6px">[취소]</span></div>';
  }
  const grpOrder=[['ab','타석 결과'],['tactic','작전']];
  for(const [k,title] of grpOrder){
    html += '<div style="color:#5fd0ff;font-size:.66rem;font-weight:700;margin:7px 0 3px">'+title+'</div>';
    for(const c of MASTER_CASES.filter(x=>x.kind===k)){
      const ok = masterFeasible(c, bases, outs);
      const on = armed && armed.id===c.id;
      html += '<div '+(ok?'onclick="masterArm(\''+c.id+'\')"':'')+' style="'
        +'padding:5px 8px;margin:2px 0;border-radius:5px;font-size:.72rem;'
        +(ok?'cursor:pointer;background:'+(on?'rgba(255,215,0,.25)':'rgba(30,50,90,.5)')+';color:'+(on?'#ffd700':'#dfe9ff')+';border:1px solid '+(on?'#ffd700':'#2a4470')
            :'background:rgba(40,44,54,.5);color:#5a6478;border:1px solid #2a2f3d;cursor:not-allowed')
        +'">'+(ok?'':'🔒 ')+c.label+(ok?'':' <span style="font-size:.9em;opacity:.8">('+masterWhy(c)+')</span>')+'</div>';
    }
  }
  p.innerHTML=html;
}
function masterWhy(c){
  return { r1:'1루 주자 필요', r2:'2루 주자 필요', r3:'3루 주자 필요',
           runner:'주자 필요', loaded:'만루 필요', r1_lt2out:'1루 주자+2아웃 미만' }[c.need] || '조건 불충족';
}
function masterArm(id){
  const c=MASTER_CASES.find(x=>x.id===id); if(!c) return;
  const {bases,outs}=currentBasesOuts();
  if(!masterFeasible(c,bases,outs)) return;
  MASTER.armed = {id:c.id, label:c.label, kind:c.kind};
  renderMasterPanel();
}
function masterDisarm(){ MASTER.armed=null; renderMasterPanel(); }

async function playAtBatLive(batter, pitcher, bases, opts){
  const { tactic, isBot, userTurn, outs, logPN, logBN, inning, score } = opts;
  // 고의사구/번트: 라이브 투구 루프 불필요 → 기존 일괄 처리(playEvent 누적부가 애니메이션)
  if(tactic==='고의사구') return simulateOneAB(batter, pitcher, bases, tactic, null, outs);
  /* v244 [사용자 지시 36차 '번트 시 자동진행되는 오류'] 번트 타석은 투구 루프를 건너뛰어, 수동 수비에서 AI 가 번트를 대면
     투구 선택창이 한 번도 안 뜨고 공이 저절로 나갔다. 결과는 예전처럼 일괄(simulateOneAB — 번트 성공률 그대로)로 정하되,
     수동 수비면 그 한 구(구종 · 코스 · 거르기)를 유저가 고른다. 선택창을 띄우기 전에 라이브 경로와 같은 타석 시작 정리
     (풀카운트 표시 · 타자 입장 · 카운트 0-0)를 한다 — 선택하는 동안 타석이 비거나 앞 타자 카운트가 남지 않게. */
  if(tactic==='번트'){
    let sel=null;
    if(isBot && userTurn && !G.autoTactic && !gameSkipped && !inningSkip){
      try{ if(typeof _fcShownThisAB!=='undefined'){ _fcShownThisAB=false; curFullCount=null; } }catch(e){}
      SC.batter.name=batter.name; c9BindRoster(SC.batter,batter); stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.vis=true; SC.batter.run=false; SC.batter.sw=0; SC.batter._atBat=true; SC.batter._runner=false; SC.batter.act=null;
      if(typeof stepIntoBox==='function') stepIntoBox();
      if(typeof updateCount==='function') updateCount(0,0);
      sel = await choosePitch(pitcher, batter, bases, outs, true);
      showTacticPanel(false);
      if(sel==='고의사구') return simulateOneAB(batter, pitcher, bases, '고의사구', null, outs);
    }
    const r = simulateOneAB(batter, pitcher, bases, '번트', null, outs);
    if(sel && sel.course && r && r.event){
      const pp = pitcher.pitches && pitcher.pitches.find(p=>p.type===sel.pitchType);
      r.event.pitchCourse=sel.course; r.event.pitchName=sel.pitchType||''; r.event.pitchManual=!!sel.manual; r.event.pitchAce=!!(pp&&pp.ace); r.event.pitchArch=pp?pp.arch:'';
      r.event._finalPitchOpt={course:sel.course, arch:pp?pp.arch:''};   // v244(검토 bunt-1): 고른 코스 · 구종이 그 한 구의 궤적에도(06 결정구)
    }
    return r;
  }
  if(typeof pitcher.stamina!=='number') pitcher.stamina=100;
  const event = { batter, bases: bases.map(b=>b), tactic };
  let runs=0;
  /* v165: 풀카운트 이펙트 타석당 1회 플래그 리셋.
     기존 리셋은 playEvent 의 !_liveBuildup 블록 안에만 있어, 라이브 투구 경로에서는
     첫 3-2 이후 _fcShownThisAB 가 영구히 true 로 남아 경기당 단 1회만 발화했다. */
  try{ if(typeof _fcShownThisAB!=='undefined'){ _fcShownThisAB=false; curFullCount=null; } }catch(e){}
  // 마스터(테스트) 모드: 무장된 타석 케이스를 이번 타석에서 소비(조건 재확인)
  let _mst = masterTake('ab', bases, outs);
  let _mstTerm = _mst ? masterTerm(_mst.id) : null;
  /* v160: 타석 **시작 시점에 한 번만** 소비하고 있었다.
     타석이 이미 시작된 뒤 무장하면 그 타석은 이미 지나가서
     "한 타자 지나야 적용되는" 것처럼 보였다.
     → 결과가 확정되기 전이라면 투구 도중에도 다시 집어 온다. */
  const _mstRetry = ()=>{
    if(_mstTerm) return;
    const m = masterTake('ab', bases, outs);
    if(m){ _mst = m; _mstTerm = masterTerm(m.id); }
  };
  const guessCourse = (tactic && tactic.indexOf('노림_')===0) ? tactic.slice(3) : null;
  const hitAndRun = (tactic==='히트앤런');
  const liveNow = ()=> !gameSkipped && !inningSkip;
  /* v160 [수정] 이 두 값이 **타석 시작 시 상수로 고정**돼 있었다.
     타석 도중 '자동'으로 바꿔도 그 타석이 끝나야 반영돼,
     "바로 다음 선택지부터가 아니라 타자가 바뀌어야 시작"되는 것처럼 보였다.
     → 매 투구마다 다시 읽도록 함수로 바꾼다. */
  const userPitching = ()=> isBot && userTurn && !G.autoTactic && liveNow();
  // 유저 공격: 번트/고의사구처럼 타석 자체를 일괄 확정하는 전술 외에는 매 구 노림을 직접 선택한다.
  // 히트앤런도 타격은 정상 투구 루프를 타므로 수동 노림 선택을 유지해야 한다.
  const userBatting = ()=> !isBot && userTurn && !G.autoTactic && liveNow();
  // 사기 버프: 유저팀(s1)이 공격이면 타자 atk, 수비면 투수 def에 가산(경기 종료까지).
  const _mAtk = !isBot ? moraleAtkBuff() : 0;   // 유저 공격 시 우리 타자
  const _mDef =  isBot ? moraleDefBuff() : 0;   // 유저 수비 시 우리 투수
  // 라이브 시작 시 타자를 타석에 세워 둔다(투구 시퀀스 동안 '타자 실종' 방지).
  /* v211: 입장 연출(stepIntoBox)은 **여기**가 제자리다 — 타석이 시작되는 순간, 투수 셋업과 병행.
     v210 까지는 06-render 의 playEvent 가 결과 연출 직전에 돌려서, 삼진처럼 타자가 움직이지 않는
     결과에서 '정지 자세로 1.2초간 밀려 들어오는' 화면이 됐다(사용자 보고). 좌표는 stepIntoBox 가
     잡고, 스킵 모드에서는 그 안에서 스냅한다. */
  if(liveNow()){ SC.batter.name=batter.name; c9BindRoster(SC.batter,batter); stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.vis=true; SC.batter.run=false; SC.batter.sw=0; SC.batter._atBat=true; SC.batter._runner=false; SC.batter.act=null;
    if(typeof stepIntoBox==='function') stepIntoBox(); }
  /* v212: 타석이 바뀌면 카운트는 0-0 이다. 라이브 경로에는 이 리셋이 **없었다** —
     06-render playEvent 의 updateCount(0,0) 은 `if(!event._liveBuildup …)` 블록 안이라
     실제 경기에서는 절대 실행되지 않는다. 그래서 새 타자가 입장 연출 내내(≈1.2초) 그리고
     첫 투구가 끝날 때까지(≈1.05초) 앞 타자의 카운트(예: 3볼)를 달고 서 있었다. 매 타석. */
  if(typeof updateCount==='function') updateCount(0,0);
  const pushBatterGuess=(c)=>{ if(!c||!logBN) return; if(!G._batterLog) G._batterLog={}; if(!G._batterLog[logBN]) G._batterLog[logBN]=[]; G._batterLog[logBN].push(c); };
  const recentCourses = [];
  const aiBatterGuess = ()=>{
    const n=recentCourses.length;                         // 같은 코스를 '연속 3구+' 던지면(의도적 도배) 그 코스를 노림
    if(n>=3 && recentCourses[n-1]===recentCourses[n-2] && recentCourses[n-2]===recentCourses[n-3] && Math.random()<0.55)
      return recentCourses[n-1];
    return null;                                          // 자연스러운 변주는 안 읽음(밸런스 보존)
  };
  let anyPower=false, fName='', fCourse='한가운데', fManual=false, fAce=false, fArch='', fMastery='C';
  let balls=0, strikes=0, pitchNo=0, term=null, lastGuess=null;
  while(pitchNo<24){
    let course, pitchType='', power=false, manual=false, ace=false, arch='', mastery='C';
    if(userPitching()){
      const sel = await choosePitch(pitcher, batter, bases, outs, pitchNo===0);
      if(sel==='고의사구') return simulateOneAB(batter, pitcher, bases, "고의사구", null, outs);
      course=sel.course||'한가운데'; pitchType=sel.pitchType||''; power=!!sel.power; manual=!!sel.manual;
      const pp = pitcher.pitches && pitcher.pitches.find(p=>p.type===pitchType);
      if(pp){ ace=!!pp.ace; arch=pp.arch; mastery=pp.mastery; }
    } else {
      const ai = pickPitch(pitcher, batter, bases, logBN);   // v242: 이 타자의 노림 기록 키를 넘긴다
      course=ai.course; pitchType=ai.pitch.type; ace=!!ai.pitch.ace; arch=ai.pitch.arch; mastery=ai.pitch.mastery;
      power=(tactic==='전력투구');
    }
    if(power) anyPower=true;
    if(pitchNo===0){ fName=pitchType; fCourse=course; fManual=manual; fAce=ace; fArch=arch; fMastery=mastery; }
    recentCourses.push(course);
    let guess;
    if(userBatting()) guess = await choosePitchGuess(pitcher, batter, bases, Math.min(balls,3), Math.min(strikes,2));
    else guess = aiBatterGuess();
    _mstRetry();                            // v160: 타석 도중 무장해도 이번 타석에 적용되게
    /* v163: v162 에서 여기서 곧바로 break 했더니 **타격 모션이 통째로 사라졌다.**
       투구 애니메이션(animatePitchLight)과 타구 연출은 아래 인플레이 분기에서 실행되는데,
       루프 맨 앞에서 빠져나가면 그 단계를 건너뛴다.
       → break 하지 않는다. 대신 이 투구의 **판정만 인플레이로 강제**해
         정상적인 투구·타격 모션을 거쳐 강제 결과가 적용되게 한다(아래 res 보정). */
    pushBatterGuess(guess);                 // 타자 노림 이력(매 구) — 패널에서 라이브 갱신
    lastGuess = guess || lastGuess;
    const gm = guess && guess===course;
    const fatigue=Math.max(0, 45-pitcher.stamina)*0.5;
    let effDef = pitcher.def - fatigue + (power?15:0) + (manual?7:0) + (({D:-3,C:0,B:3,A:6,S:9})[mastery]||0) + _mDef;
    let res = ppResolvePitch(batter.atk + _mAtk, effDef, course, guess, balls, strikes);
    /* v163: 강제 결과(안타·아웃·병살·삼중살 등)가 무장돼 있으면 이 투구를 인플레이로 만든다.
       기다리지 않고 **바로 다음 투구**에 적용되며, 타격 모션은 정상적으로 나온다.
       볼넷·삼진은 카운트가 이미 고정돼 최대 1구면 끝나므로 자연스러운 흐름을 유지한다. */
    if(_mstTerm && _mstTerm.outcome!=='볼넷' && _mstTerm.outType!=='삼진'){
      res = { kind:'inplay', weak:false };
    }
    if(logPN){ if(!G._pitcherLog) G._pitcherLog={}; if(!G._pitcherLog[logPN]) G._pitcherLog[logPN]=[]; G._pitcherLog[logPN].push({course, type:pitchType}); }
    if(res.kind==='ball' || res.kind==='hbp'){
      // [마스터] 볼넷/사구 강제 — '볼'이 나온 이 투구에서 확정(자연스러운 흐름 유지)
      if(_mstTerm && _mstTerm.outcome==='볼넷'){
        const _fr=_mstTerm; _mstTerm=null;
        const _isHBP = (_fr.mistake==='사구');
        // v63: 사구 → 벤치클리어링 결정을 '투구 전'에 내려, 발동 시 이 투구부터 슬로모션.
        const _bc = _isHBP && benchClearRoll(score||{s1:0,s2:0}, inning||0, _fr._forceBench);
        if(_bc){ event._benchClear=true; if(liveNow()) await animateHBPPitch(); }
        /* v214: 사구는 '평범한 볼 하나' 가 아니다 — 몸에 맞는 임팩트를 준다(지시 ①). */
        else if(liveNow()){
          if(_isHBP){ await animateHBPBeat({course,arch}); floatText(PLATE.x, PLATE.y-30, '사구', '#ff8c8c'); }
          else await animatePitchLight(false,false,false,{course,arch,isBall:true});
        }
        term=_fr; break;
      }
      if(res.kind==='hbp' && !_mstTerm){
        // v63: 자연 발생 사구 — 벤치클리어링 발동 시 이 투구를 슬로모션 + 몸에 맞음 연출로.
        // v87: 다른 결과가 강제(무장)된 상태면 이 분기를 타지 않고 아래에서 볼로 계수한다
        //   (마스터 도구 전용 경로 — 무장이 없으면 기존과 완전히 동일).
        const _bc = benchClearRoll(score||{s1:0,s2:0}, inning||0, false);
        if(_bc){
          event._benchClear=true;
          if(liveNow()) await animateHBPPitch();
          updateCount(Math.min(balls,3), Math.min(strikes,2));
        } else {
          /* v214: 지시 ① — 몸에 맞는 임팩트(히트스톱 + 펀치 + 섬광 + 둔탁한 소리). */
          if(liveNow()){ await animateHBPBeat({course,arch}); floatText(PLATE.x, PLATE.y-30, '사구', '#ff8c8c'); addComm(`😣 ${batter.name} — 몸에 맞는 공!`, 'c-err'); }
          updateCount(Math.min(balls,3), Math.min(strikes,2));
        }
        term={outcome:'볼넷', mistake:'사구'}; break;
      }
      /* ══ v202: 투구 중계는 **타자** 이름으로 적는다 ═══════════════════════════
         [문제] 매 구 문구가 전부 투수 이름이었다("비법 육수 — 볼 (3-2)").
           투수는 한 이닝 내내 그대로고 타자만 바뀌는데, 타자 이름은 타석이 끝나야
           한 번 나온다. 그래서 **볼넷으로 누가 나갔는지 로그만 봐서는 알 수 없었다.**
         [조치] 카운트 줄은 타자 이름으로. 투수는 구종 줄(🎯)과 결과 줄에서 계속 나온다. */
      balls++;   // v87: ball, 또는 (무장 잔존 시) 사구를 볼로 계수
      // v201: 결정구의 카운트 표기.
      //   updateCount 는 전광판이라 4볼을 표시할 수 없어 min 으로 묶는다.
      //   그런데 중계 문구까지 같은 값을 쓰면 볼네 줄이 직전 투구와
      //   똑같은 카운트를 되풀이한다("볼 (3-1)" 두 번). 결정구는 결과만 말한다.
      const terminalBall = balls>=4 && !(_mstTerm && _mstTerm.outcome!=='볼넷');
      if(liveNow()){ await animatePitchLight(false,false,false,{course,arch,isBall:true}); floatText(PLATE.x, PLATE.y-30, '볼', '#22c55e'); addComm(terminalBall ? `⚪ ${batter.name} — 볼넷 출루!` : `⚪ ${batter.name} — 볼 (${Math.min(balls,3)}-${Math.min(strikes,2)})`, 'c-info'); }
      updateCount(Math.min(balls,3), Math.min(strikes,2));
      if(balls>=4){
        // v87: 볼넷이 아닌 결과가 강제된 상태면 자연 볼넷으로 선점하지 않는다(3볼 유지).
        //   v86까지는 여기서 볼넷이 확정되며 강제 무장이 조용히 증발했다
        //   (시나리오 매트릭스 18케이스 중 4건의 실패 원인).
        if(_mstTerm && _mstTerm.outcome!=='볼넷'){ balls=3; }
        else { term={outcome:'볼넷'}; break; }
      }
    } else if(res.kind==='called' || res.kind==='whiff'){
      // [마스터] 삼진 강제 — 스트라이크가 나온 이 투구에서 확정
      if(_mstTerm && _mstTerm.outType==='삼진'){
        const _fr=_mstTerm; _mstTerm=null;
        if(liveNow()) await animatePitchLight(res.kind==='whiff', true, false, {course,arch});
        term=_fr; break;
      }
      strikes++; const sw=res.kind==='whiff';
      const terminalStrike = strikes>=3 && !(_mstTerm && _mstTerm.outType!=='삼진');
      if(liveNow()){ await animatePitchLight(sw, terminalStrike, false, {course,arch}); floatText(PLATE.x, PLATE.y-30, '스트라이크', '#ffca3a'); addComm(terminalStrike ? `🟡 ${batter.name} — ${sw?'헛스윙 ':''}스트라이크!` : `🟡 ${batter.name} — ${sw?'헛스윙 ':''}스트라이크 (${Math.min(balls,3)}-${Math.min(strikes,2)})`, 'c-info'); }
      updateCount(Math.min(balls,3), Math.min(strikes,2));
      if(strikes>=3){
        // v87: 삼진이 아닌 결과가 강제된 상태면 자연 삼진으로 선점하지 않는다(2스트라이크 유지).
        if(_mstTerm && _mstTerm.outType!=='삼진'){ strikes=2; }
        else { term={outcome:'out', outType:'삼진'}; break; }
      }
    } else if(res.kind==='foul'){
      if(strikes<2) strikes++;
      if(liveNow()){ await animatePitchLight(true,false,false,{course,arch,foul:true}); floatText(PLATE.x, PLATE.y-30, '파울', '#cbd5e1'); addComm(`▫ ${batter.name} — 파울 (${Math.min(balls,3)}-${strikes})`, 'c-info'); }
      updateCount(Math.min(balls,3), strikes);
    } else {  // inplay
      if(liveNow()) await animatePitchLight(true, true, true, {course,arch});   // v212: 인플레이 — 포수는 받지 않는다
      // [마스터] 타격 계열 강제(안타/홈런/땅볼/플라이/병살/실책/악송구) — 실제 '타격'이 일어난 이 타구에 적용
      if(_mstTerm){ const _fr=_mstTerm; _mstTerm=null; term=_fr; break; }
      const ct = ppResolveContact(batter.atk + _mAtk, effDef, course, gm, res.weak);
      term = ct.out ? {outcome:'out', outType:ct.type} : {outcome:ct.type, guessHit:gm};
      break;
    }

    if(balls===3 && strikes===2 && liveNow()) triggerFullCount();
    if(liveNow()) await sleep(Math.max(70,150/gameSpeed));
    pitchNo++;
  }
  if(!term){ term = _mstTerm || {outcome:'out', outType:'내야땅볼'}; _mstTerm=null; }   // v87: 24구 상한 도달 시에도 강제 결과를 존중
  // v67: 타석의 투구 루프가 끝났으므로 커맨드창을 여기서 한 번만 숨긴다.
  //   (매 투구 done()에서 숨기던 것을 잠금으로 바꿔 깜빡임 제거 → 타석 종료 시 정리)
  if(userPitching() || userBatting()) showTacticPanel(false);
  pitcher.stamina = Math.max(0, pitcher.stamina - (anyPower?16:3));
  event.pitchName=fName; event.pitchArch=fArch; event.pitchCourse=fCourse;
  event.pitchMastery=fMastery; event.pitchAce=fAce; event.pitchManual=fManual; event.pitchPredict=false;
  event.guessCourse=lastGuess; event.guessHit=!!term.guessHit;
  event.guessMiss = !!lastGuess && !term.guessHit && term.outcome==='out';
  event._finalB=Math.min(balls,3); event._finalS=Math.min(strikes,2); event._liveBuildup=true;
  let isOut=false;
  if(term.outcome==='볼넷'){
    if(term.mistake==='사구') event.mistake='사구';
    if(term._forceBench) event._forceBench=true;   // [마스터] 사구 → 벤치클리어링 확정 발동
    if(bases[0]){ if(bases[1]){ if(bases[2]){ runs++; event.runsScored=[bases[2]]; } bases[2]=bases[1]; } bases[1]=bases[0]; }
    bases[0]=toRunner(batter); event.outcome='볼넷'; event.isOut=false;
  } else if(term.outcome==='out'){
    const outType=term.outType||'삼진';
    if(term._forceError){                       // [마스터] 실책 강제
      event.error=true; event.errorType=rollErrorType(); event.outType=outType;
      const h=applyHit(bases,batter,'1루타'); runs+=h.runs; event.runsScored=h.scored; event.outcome='실책'; event.isOut=false;
    } else if(term._forceTP && bases[0] && bases[1]){   // [마스터] 삼중살 강제
      event.outType='내야땅볼';
      event.doublePlay=true; event.triplePlay=true;
      event.extraOut=true; event.extraOut2=true;
      bases[0]=null; bases[1]=null;
      event.outcome='out'; event.isOut=true; isOut=true;
    } else if(term._forceDP && bases[0]){       // [마스터] 병살 강제
      event.outType='내야땅볼'; event.doublePlay=true; bases[0]=null; event.extraOut=true;
      runs += applyDpRunnerPlays(bases, outs, event);   // v165: 무사 병살 주자 플레이
      event.outcome='out'; event.isOut=true; isOut=true;
    } else if(hitAndRun && Math.random()<0.28){
      const h=applyHit(bases,batter,'1루타'); runs+=h.runs; event.runsScored=h.scored; event.outcome='1루타'; event.isOut=false;
    } else if(!term._forced && Math.random() < (ERROR_RATE + ((batter&&batter.__oppErr)||0))){   // v87: 강제 아웃은 실책 롤을 건너뛴다(도구 정밀도)
      /* v211: 라이브 경로만 __oppErr(세트 효과)를 빠뜨리고 있었다 — 다른 두 경로와 맞춘다. */
      event.error=true; event.errorType=rollErrorType(); event.outType=outType;
      const h=applyHit(bases,batter,'1루타'); runs+=h.runs; event.runsScored=h.scored; event.outcome='실책'; event.isOut=false;
    } else {
      event.outType=outType; isOut=true;
      if(hitAndRun && bases[0]){
        /* v213 [#28]: **아웃 가드가 없었다.** 2아웃에서 히트앤런을 고르면 병살(2아웃+2아웃=4아웃)
           또는 삼진+도루자 연출이 이닝이 끝난 뒤에 이어졌다. 아웃 카운트는 3에서 멈추므로
           화면과 카운트가 따로 논다. 추가 아웃이 성립하려면 이전 아웃이 2 미만이어야 한다. */
        if(outType==='내야땅볼' && outs<2 && Math.random()<0.55){ event.doublePlay=true; bases[0]=null; event.extraOut=true;
          runs += applyDpRunnerPlays(bases, outs, event); }   // v165
        else if(outType==='삼진' && outs<2 && Math.random()<0.40){ event.caughtStealing=true; bases[0]=null; event.extraOut=true; }
      } else if(!term._forced && tryTriplePlay(bases, outs, outType)){
        /* v161: 삼중살. 무사 + 최소 1·2루에서만 성립한다.
           1루 주자·2루 주자 포스아웃 + 타자 아웃 = 3아웃. 이닝이 즉시 끝난다.
           병살 판정보다 **앞에** 둬야 한다(뒤에 두면 병살에 먼저 걸려 절대 안 나온다). */
        event.doublePlay=true;              // 연출상 DOUBLE PLAY 를 먼저 띄우기 위해 함께 세운다
        event.triplePlay=true;
        event.extraOut=true; event.extraOut2=true;
        bases[0]=null; bases[1]=null;       // 1·2루 주자 포스아웃
      } else if(!term._forced && outType==='내야땅볼' && bases[0] && outs<2 && Math.random()<0.28){
        // v87: 강제 '내야땅볼'은 자연 병살 롤도 건너뛴다(병살은 별도 케이스 'dp'로 강제).
        // v68: 일반 병살 — 내야땅볼 + 1루 주자 + 2아웃 미만이면 일정 확률로 병살(6-4-3 등).
        //   표준 병살: 1루 주자 포스아웃 + 타자 1루 아웃(2개).
        // v165: 무사 병살이면 3루주자 득점(타점 없음)·2루주자 3루 진루(applyDpRunnerPlays).
        event.doublePlay=true; event.extraOut=true;
        bases[0]=null;   // 1루 주자 포스아웃 (타자는 1루에서 아웃 → 주자 안 남음)
        runs += applyDpRunnerPlays(bases, outs, event);
      } else {
        // v68: 일반 아웃(병살·견제사 아님) — 실제 야구 룰대로 주자 진루/득점 처리.
        //   내야땅볼: 포스 진루 + 3루주자 홈인(2아웃이면 없음). 플라이: 희생플라이/태그업.
        const adv = advanceRunnersOnOut(bases, outType, outs, event);
        if(adv.runs){ runs += adv.runs; event.runsScored = (event.runsScored||[]).concat(adv.scored); }
        // v160: 아웃 상황의 주자 진루 결과를 연출에 전달한다(포스·희생플라이·태그업).
        if(adv.advanced && adv.advanced.length) event.advances = adv.advanced;
      }
      event.outcome='out'; event.isOut=true;
    }
  } else {
    const oc0=term.outcome;
    let oc=oc0;
    let stage1=null;
    /* v211: 라이브 경기에서 **처음으로** 자연 악송구가 나온다. 지금까지 이 분기는
       마스터 도구(_forceWild)에서만 들어와, animateWildThrow 연출이 사장돼 있었다.
       아래 기록 로직(recorded/errSong)은 이미 자동시뮬 경로(:227)용으로 맞게 쓰여 있다. */
    const _wild = term._forceWild || (oc0!=='홈런' && Math.random() < WILD_THROW_RATE);
    if(_wild && oc0!=='홈런'){
      const s1=bases.map(b=>b);
      const h1=applyHit(s1, batter, oc0);          // 1차(원래 안타) 진루 위치 계산
      stage1=s1.map(b=>b);
      oc={'1루타':'2루타','2루타':'3루타','3루타':'홈런'}[oc0] || oc0;
    }
    const h=applyHit(bases,batter,oc); runs+=h.runs; event.runsScored=h.scored;
    // v87: 악송구 진루는 '원래 안타 + 수비 실책'으로 기록한다(KBO 기록 규칙).
    //   진루 계산(applyHit)은 악송구 반영(oc = 한 베이스 더)으로 하되, 타자 기록·특수연출
    //   판정·사이클 판정은 원래 안타(oc0)를 쓴다. v86까지는 1루타+악송구가 '2루타'로,
    //   3루타+악송구가 '홈런'(만루면 만루홈런 FX까지)으로 잘못 기록·연출됐다.
    const recorded = (_wild && stage1) ? oc0 : oc;
    event.outcome=recorded; event.isOut=false;
    if(_wild && stage1){
      event.errSong=true; event.errSongBase=oc0;   // 원래 안타(타구 연출 기준)
      event.basesAfterHitBase=stage1;              // 악송구 전 1차 진루 위치
      event.wildAdvTo=oc;                          // 악송구로 실제 도달한 베이스(참고용)
    }
    if(recorded==='홈런' && event.bases[0]&&event.bases[1]&&event.bases[2]) event.loadedHR=true;
    if(!batter.hitTypes) batter.hitTypes=new Set();
    const CYC=['1루타','2루타','3루타','홈런']; const was=CYC.every(hh=>batter.hitTypes.has(hh));
    batter.hitTypes.add(recorded);
    if(!was && CYC.every(hh=>batter.hitTypes.has(hh))) event.cycleHit=true;
  }
  event.basesAfterHit=bases.map(b=>b); event.finalBases=bases.map(b=>b);
  return {event, runs, isOut};
}

/* v159: 득점 즉시 반영 + 화면 중앙 점수 연출.
   HUD 숫자만 바꾸면 눈에 띄지 않는다. 득점은 경기의 핵심 사건이므로
   화면 한가운데에 점수판을 띄우고 오른 쪽 숫자를 굴려 보여 준다. */
function scoreFlash(score, isBot, runs, inning){
  try{
    updateHudScore(score.s1, score.s2, `${(inning|0)+1}회${isBot?'말':'초'}`, isBot?'ai':'player');
    const el = document.getElementById('score-pop');
    if(!el) return;
    const s1 = document.getElementById('sp-s1'), s2 = document.getElementById('sp-s2');
    const tag = document.getElementById('sp-tag');
    if(s1) s1.textContent = score.s1;
    if(s2) s2.textContent = score.s2;
    if(tag) tag.textContent = runs >= 4 ? '만루홈런!' : runs >= 2 ? `${runs}점!` : '득점!';
    // 득점한 쪽 숫자만 강조
    [s1,s2].forEach(x=>{ if(x) x.classList.remove('hit'); });
    const gained = isBot ? s2 : s1;
    if(gained) gained.classList.add('hit');
    el.classList.remove('on'); void el.offsetWidth; el.classList.add('on');
    clearTimeout(scoreFlash._t);
    scoreFlash._t = setTimeout(()=>{ try{ el.classList.remove('on'); }catch(e){} }, 1700);
  }catch(e){}
}

async function playHalfLive(off, def, ptrObj, isBot, inning, score, defColor, atkColor, sideTag, userTurn){
  const bases=[null,null,null]; let outs=0, nbat=0, halfRuns=0, reachedBase=false, stealTurns=0;
  setFieldDefense(def, off.batters[ptrObj.v%4], defColor, atkColor);
  G._halfEndedByWalkoff = false;   // v213 [#33]: 반이닝 시작마다 초기화
  resetRunners(); updateSbStatus(0, bases); updateCount(0,0);
  G._userDefenseHalf = isBot;   // bot = 유저 수비 → 교체 버튼 노출
  updateSubBtn();
  await sleep(700);
  let _loopGuard=0;
  while(outs<3 && nbat<24 && _loopGuard<200){
    _loopGuard++;
    if(!isBot && !gameSkipped) maybeAISub(def, bases, outs);   // AI 수비: 자동 교체 체크
    const batter = off.batters[(ptrObj.v+nbat)%4];
    const _batSlot = (ptrObj.v+nbat)%4;   // 타순 슬롯(0~3) — 동명이인 구분용
    const onBase = bases.some(Boolean);
    const battery = (def.pitcher && typeof def.pitcher.def==='number') ? def.pitcher.def : 55;
    // 현재 맞대결 기록 — 투수별/타자별로 분리 누적(타석이 바뀌어도 유지, 경기 단위).
    //   투수 코스: 그 투수가 등판 중 던진 모든 코스 / 타자 노림: 그 타자가 노린 모든 코스.
    //   키는 pitcherLogKey · batterLogKey(01-data) 하나로 만든다 — AI 가 읽는 aiTactic · pickPitch 도 같은 함수를 쓴다.
    //   카드 객체마다 uid 가 붙어 두 팀의 같은 카드(동명 선수)도 갈린다. 표시는 칩만 보이므로 키 형태 무관.
    if(!G._pitcherLog) G._pitcherLog = {};
    if(!G._batterLog)  G._batterLog  = {};
    const _pn = pitcherLogKey(def.pitcher);
    const _bn = batterLogKey(batter, _batSlot);
    if(!G._pitcherLog[_pn]) G._pitcherLog[_pn] = [];
    if(!G._batterLog[_bn])  G._batterLog[_bn]  = [];
    // 현재 표시용 참조 설정(전술창에서 읽음)
    G._curPitcherName = _pn; G._curBatterName = _bn;
    // 전술창/투구창은 타석 진행 *전*에 뜬다. 이 시점에 타자를 미리 타석에 세워 두지 않으면
    // 직전 타석에서 출루한 타자 액터가 1루에 남아 보이거나(겹침), 타석이 비어 보인다.
    if(!isBot){ SC.batter.name=batter.name; c9BindRoster(SC.batter,batter); stopTweens(SC.batter); {const _b=boxXY(); SC.batter.x=_b.x; SC.batter.y=_b.y;} SC.batter.dir=4; SC.batter.vis=true; SC.batter.run=false; SC.batter.sw=0; SC.batter._atBat=true; SC.batter._runner=false; SC.batter.act=null; }
    setRunnersToBases(bases);   // 기존 주자를 각 루에 확실히 표시(작전창에서 1루 주자 누락 방지)
    applyFielderRunnerShift(bases);   // 주자 점유 루의 야수를 살짝 비켜 세워 겹침 방지(대기 포즈)
    let tactic='강공';       // 타석에 적용할 작전(공격측 강공/번트/히트앤런 또는 수비측 정공법/고의사구/전력투구)
    let _aiGuessCourse=null; // 유저 수비 시 AI 타자가 노린 코스(전력투구/거르기로 tactic이 덮어써져도 이력 보존)
    let stealTactic=null;    // 도루 작전(있으면 타석 전에 처리)
    window._liveBases = bases; window._liveOuts = outs;   // 마스터 패널 판정용 현재 상황 노출
    if(document.getElementById('master-panel')) renderMasterPanel();
    let pitchOverride=null;
    // ── 마스터(테스트) 작전 강제: 이번 타석의 작전을 지정 상황으로 대체 ──
    const _mstT = masterTake('tactic', bases, outs);
    if(_mstT){
      const map={ steal2:'1루도루', steal3:'2루도루', homesteal:'홈스틸', bunt:'번트', hitrun:'히트앤런', ibb:'고의사구' };
      const t = map[_mstT.id];
      if(['1루도루','2루도루','홈스틸'].includes(t)) stealTactic = t; else tactic = t;
      addComm(`🛠 [마스터] ${_mstT.label} 강제 실행`, 'c-info');
    } else if(!gameSkipped && !inningSkip){
      if(!userTurn){
        // (자동 진행) AI 공격 작전 — 주자 무관하게 노림/번트/히트앤런/도루 결정
        const t = aiTactic(!isBot, bases, outs, batter, def.pitcher);
        if(['1루도루','2루도루','홈스틸'].includes(t)) stealTactic = t; else tactic = t;
      } else if(!isBot){
        // 유저 공격: 매 타석 작전 선택창 표시(주자 없어도 강공/번트/히트앤런 선택 + 상대 투수 정보 확인). 자동 모드는 강공 고정.
        if(!G.autoTactic){ const t = await chooseTactic(false, bases, outs, battery, def.pitcher);
          if(['1루도루','2루도루','홈스틸'].includes(t)) stealTactic = t; else tactic = t; }
      } else {
        // 유저 수비: AI 공격 작전 결정 — 도루면 견제, 아니면 노림/번트/히트앤런/강공을 그대로 적용
        const ai = aiTactic(true, bases, outs, batter, def.pitcher);
        if(['1루도루','2루도루','홈스틸'].includes(ai)){ stealTactic = ai; }
        else { tactic = ai; }   // 노림_*/번트/히트앤런/강공 → simulateOneAB가 처리 (수비 시 상대 노림 기록도 채워짐)
        // AI 타자의 노림 코스를 보존: 유저가 전력투구/거르기를 고르면 tactic이 덮어써져도 이력에 남긴다.
        if(typeof ai==='string' && ai.indexOf('노림_')===0) _aiGuessCourse = ai.slice(3);
        // (투구 선택은 아래 pitchChooser에서 매 투구마다 받음 — 여기서 미리 받지 않아 '첫 투구 이중 선택' 버그 제거)
      }
    }
    // 매 투구 전술 선택 콜백 — 수동일 때 결정구 전 각 투구마다 호출(공격·수비 모두 1구씩 진행).
    // 투구 선택은 playAtBatLive가 매 구 직접 받음(유저 수비=구종·코스 / 유저 공격=노림). 사전 pitchChooser 불필요.
    // 도루 작전 — 타석 진행 *전*에 도루 판정 (유저 수비 & 수동이면 견제 미니게임)
    // 도루는 타석과 독립된 이벤트: 도루만 처리하고 타격(투구)은 진행하지 않는다.
    // 같은 타자가 유지된 채 다음 턴으로 넘어간다(연속 투구 방지).
    if(stealTactic){
      const stealRes = await handleSteal(bases, stealTactic, isBot, userTurn, sideTag, battery);
      halfRuns += stealRes.runs;
      if(isBot) score.s2 += stealRes.runs; else score.s1 += stealRes.runs;
      // v159 [수정] 득점이 나도 HUD 는 이닝이 끝나야 갱신됐다.
      //   중계에는 '홈인! 득점!'이 뜨는데 점수판은 0 — 득점이 안 된 것처럼 보였다.
      if(stealRes.runs > 0) scoreFlash(score, isBot, stealRes.runs, inning);
      if(stealRes.event&&stealRes.event.success) recordLiveSteal(sideTag,stealRes.event.runner,def.pitcher,true);
      if(stealRes.outed) outs++;
      setRunnersToBases(bases);   // 도루 결과를 실제 주자로 즉시 확정 → 임시 주자(도루 연출) 잔상/1루 겹침 제거
      applyFielderRunnerShift(bases);   // 도루 후 대기 포즈에서도 야수 회피 적용
      updateSbStatus(outs, bases);
      if(outs >= 3) break;   // 견제사로 3아웃 → 타석 진행 없이 이닝 종료
      stealTurns++;
      if(stealTurns > 12) { /* 안전장치: 과도한 도루 반복 방지 */ }
      else { continue; }     // 타격(simulateOneAB) 건너뛰고 같은 타자로 다음 턴 — 타석/투구 진행 안 함
    }
    const r = await playAtBatLive(batter, def.pitcher, bases, {tactic, isBot, userTurn, outs, logPN:_pn, logBN:_bn, inning, score});
    // v87: 끝내기(KBO 공식야구규칙 7.01) — 9회말 결승점이 들어오는 순간 경기가 끝난다.
    //   홈런이 아닌 타구는 '결승 주자'까지만 득점이 인정되고 초과분은 무효.
    //   홈런은 타자·주자 전원 득점 인정(7.01 예외). 기록(박스스코어) 반영 전에 잘라야
    //   R/RBI/자책이 실제 인정 득점과 일치한다.
    let walkoffEnd = false;
    if(isBot && inning>=8 && r.runs>0 && score.s2<=score.s1){
      const need = score.s1 + 1 - score.s2;          // 결승까지 필요한 점수
      if(r.runs >= need){
        walkoffEnd = true;
        if(r.event.outcome!=='홈런' && r.runs>need){
          if(Array.isArray(r.event.runsScored)) r.event.runsScored = r.event.runsScored.slice(0, need);
          r.event._walkoffVoided = r.runs - need;     // 무효 처리된 초과 득점(기록용)
          r.runs = need;
        }
      }
    }
    recordLiveAtBat(sideTag, batter, def.pitcher, r, inning);
    // (타자 노림·투수 코스 이력은 playAtBatLive가 '실제 던진/노린 매 구'마다 누적 — 타석단위 중복 푸시 제거)
    r.event._logPitcherName = _pn;
    if(r.event.pitchName){
      // "결정구"는 ace 구종일 때만 표기. 일반 구종은 그냥 '승부'.
      addComm(`🎯 ${def.pitcher.name}, ${r.event.pitchCourse?r.event.pitchCourse+' ':''}${r.event.pitchName}${r.event.pitchAce?' 결정구':''}${r.event.pitchManual?' [수동]':''}${r.event.pitchPredict?' — 노림수에 걸렸다!':''}`, 'c-info');
      // 실투 결과별 자연스러운 표현
      if(r.event.mistake==='실투 장타') addComm(`😖 ${def.pitcher.name}, 가운데로 몰린 실투!`, 'c-err');
      else if(r.event.mistake==='사구'){ addComm(`😣 제구가 빗나가 몸에 맞는 공!`, 'c-err'); if(SC.fielders.catcher) playAct(SC.fielders.catcher,'block',420); }   // 포수 블로킹(c_block)
      else if(r.event.mistake==='볼넷') addComm(`😮‍💨 ${def.pitcher.name}, 제구가 흔들린다`, 'c-err');
      // 코스 노림 적중/빗나감 (유저 공격 수동 시)
      if(r.event.guessHit) addComm(`🎯 ${batter.name}, ${r.event.guessCourse} 노림 적중! 노렸다!`, 'c-sc');
      else if(r.event.guessMiss) addComm(`💨 ${batter.name}, ${r.event.guessCourse} 노림이 빗나갔다`, 'c-info');
    }
    if(r.event.doublePlay) addComm(`💥 히트앤런 역효과 — 주자 출발! 내야 땅볼 병살타!`, 'c-err');
    else if(r.event.caughtStealing) addComm(`💥 히트앤런 역효과 — 헛스윙! 주자 도루 실패(아웃)!`, 'c-err');
    const reached = r.event.outcome!=='out';
    if(r.isOut && outs===2 && !reachedBase && !reached) r.event.oneTwoThree=true;  // 삼자범퇴
    if(reached) reachedBase=true;
    halfRuns += r.runs;
    const bOff=isBot?score.s2:score.s1, oppS=isBot?score.s1:score.s2;
    if(isBot) score.s2+=r.runs; else score.s1+=r.runs;
    const aOff=isBot?score.s2:score.s1;
    /* v209: 점수 '표시'는 주자가 홈을 밟는 순간으로 미룬다.
       [왜] scoreFlash 는 playEvent(타구·주루 연출 전체) **앞에서** 동기 호출돼,
         배트에 맞는 프레임에 점수판이 최종 결과로 뛰고 실제 홈인은 4~5초 뒤에 나왔다
         (영상 검토 실측 125s 구간). 보는 사람에겐 결과가 과정보다 먼저 오는 화면이다.
       [안전] 상태 누적(score.s1/s2)은 위에서 이미 끝났다 — 끝내기 판정·evalSpecialLive 는
         그대로 동작한다. 여기서는 **표시만** 늦춘다. */
    /* v213 [#30]: 플레이 전체 득점을 **한 덩어리로** 실어 보내, 3루 주자가 홈을 밟는 순간
       '2점!' 이 뜨고 점수판이 한 번에 2 올랐다. 그 뒤에 2루 주자가 아직 뛰어오고 있다 —
       사용자가 못 박은 규칙('점수 표시는 주자가 홈을 밟음과 동시에')이 다득점에서 절반만 지켜졌다.
       주자 한 명당 한 번씩 부를 수 있게 **남은 횟수**를 들려 보낸다. 점수 합계는 이미 확정돼
       있으므로(엔진이 먼저 계산한다) 마지막 호출에서 실제 숫자와 맞는다. */
    if(r.runs > 0){
      let _left = r.runs;
      const _base1 = score.s1 - (isBot ? 0 : r.runs);
      const _base2 = score.s2 - (isBot ? r.runs : 0);
      r.event._scoreFlash = ()=>{
        if(_left <= 0) return;
        const _n = r.runs - _left + 1;              // 지금까지 홈을 밟은 사람 수
        _left--;
        const _partial = { s1: isBot ? _base1 : _base1 + _n,
                           s2: isBot ? _base2 + _n : _base2 };
        scoreFlash(_partial, isBot, 1, inning);
      };
      r.event._scoreFlashLeft = ()=>_left;
    }
    evalSpecialLive(r.event, bOff, oppS, aOff, oppS, isBot, inning);
    updateSbStatus(outs, r.event.bases);
    // v63: 사구 → 벤치클리어링 '결정'을 playEvent 전에 내린다.
    //   playEvent 가 사구 투구를 슬로모션으로 그린 뒤, 몸에 맞음 → 경고이펙트 → 미니게임 → 출루 순으로
    //   진행하려면 출루(animateWalk)를 미니게임 뒤로 미뤄야 한다. 결정을 미리 event 에 실어 보낸다.
    //   라이브 엔진(playAtBatLive)이 이미 결정했으면(_benchClear 세팅됨) 재판정하지 않는다(슬로모션 투구를 그 결정으로 이미 그림).
    if(r.event.mistake==='사구' && r.event._benchClear===undefined){
      r.event._benchClear = benchClearRoll(score, inning, r.event._forceBench);
    }
    await playEvent(r.event, off, sideTag, null);
    // 스킵 모드 등으로 연출이 발화하지 못했으면 여기서 반드시 반영한다(점수판 누락 방지).
    /* v213 [#30]: 클로저는 주자 한 명당 한 번이다 — 남은 몫을 전부 비운다.
       한 번만 부르면 부분합이 총점보다 작은 채로 점수판에 남는다. */
    if(r.event._scoreFlash){
      for(let _g=0; _g<12; _g++){
        r.event._scoreFlash();
        if(!r.event._scoreFlashLeft || r.event._scoreFlashLeft() <= 0) break;
      }
      r.event._scoreFlash=null;
    }
    if(r.isOut) outs++;
    // 히트앤런 병살/도루자: 추가 아웃 1개 (3아웃 초과 방지)
    if(r.event.extraOut && outs<3) outs++;
    if(r.event.extraOut2 && outs<3) outs++;   // v161: 삼중살은 아웃 하나가 더 있다
    updateSbStatus(outs, r.event.finalBases);
    if(isBot) updateSubBtn();   // 불펜 소진 시 버튼 갱신
    // v66: 아웃/기타 타석 종료 후 화면 주자를 실제 베이스 상태(bases)에 재동기화.
    //   이전엔 아웃 처리 후 setRunnersToBases 를 부르지 않아, 연출이 남긴 주자 위치와
    //   실제 상태가 어긋나는 창이 있었다(예: 상태는 3루인데 화면은 2루로 한 타석 표시).
    //   다음 타석 상단에서 어차피 재동기화되지만, 그 사이 프레임의 불일치를 없앤다.
    //   벤치클리어링·안타 경로는 자체적으로 setRunnersToBases 를 부르므로 중복 방지.
    /* v251 [사용자 지시] "이닝 변경 시 갑자기 캐릭터가 나타났다 아웃되는 에러" — 3아웃이면 다시 맞추지 않는다.
       3아웃 타석의 finalBases 에는 방금 아웃된 주자(또는 이미 다른 루로 간 주자와 같은 사람)가 남아 있어, 여기서 베이스에 다시 세운 뒤
       곧바로 이닝 정리(clearRunnersGraceful)가 그 사람을 깜빡여 지웠다(실측: 3회초 같은 이름이 1·3루에 동시에 서서 점멸). 남은 주자는 연출이 둔 그대로 정리된다. */
    if(!r.event._benchClear && r.event.outcome==='out' && r.event.finalBases && outs<3){
      setRunnersToBases(r.event.finalBases);
    }
    // ── 벤치클리어링 사기 반영 (연출·미니게임·출루는 playEvent 안에서 이미 끝났다) ──
    //   승패는 playEvent 가 event._bcWin 에 실어 준다. 사기 버프/디버프만 여기서 적용.
    if(r.event._benchClear){
      benchClearApply(r.event._bcWin);
      if(!gameSkipped && !inningSkip) await benchBanner(r.event._bcWin);
      setFieldDefense(def, batter, defColor, atkColor); setRunnersToBases(bases);
    }
    // 타석 종료: 현재 타자 참조를 즉시 비운다. 다음 타자가 루프 상단에서 다시 설정하기 전까지
    //   "현재 타석 중인 타자"가 없으므로, 이 사이에 직전 타자의 노림 이력이 노출되면 안 된다.
    G._curBatterName = '';
    nbat++;
    if(walkoffEnd){
      /* v213 [#33]: 호출부(05-playback)는 반이닝이 끝나면 무조건 updateSbStatus(3, 빈 루) 로
         덮는다. 끝내기는 3아웃이 아닌데도 아웃 점 3개가 켜지고 베이스가 전부 꺼져,
         방금 결승 주자가 들어왔고 루상에 주자가 남아 있는 화면과 어긋났다. */
      G._halfEndedByWalkoff = true;
      addComm(`🏆 끝내기 득점! 홈팀 승리 — 경기 종료!`,'c-inn');
      break;
    }
  }
  ptrObj.v = (ptrObj.v + nbat) % 4;
  G._userDefenseHalf = false; updateSubBtn();
  return halfRuns;
}


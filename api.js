/* ══════════════════════════════════════════════════════════════════════════
   api.js — 콜업나인 데이터 액세스 계층 (v89)
   ──────────────────────────────────────────────────────────────────────────
   목적: 지금은 전부 로컬에서 돌지만, 재화·가챠·보상처럼 서버 권위가 필요한
        동작을 **미리 한 곳으로 모아둔다**. 나중에 서버가 생기면
        `Api.setMode('remote')` 한 줄로 백엔드만 갈아끼운다.

   설계 원칙 (이걸 지켜야 나중에 갈아끼우기가 성립한다)
     1) 게임 코드는 G.player.points 를 **직접 증감하지 않는다.**
        반드시 Api.<트랜잭션>() 을 호출하고, 돌아온 상태를 반영한다.
        → 로컬이든 서버든 "요청 보내고 새 상태 받는다"는 흐름이 동일해진다.
     2) 모든 트랜잭션은 async 다. 로컬 백엔드도 Promise 를 돌려준다.
        → 나중에 네트워크가 끼어들어도 호출부를 다시 고칠 필요가 없다.
     3) 응답 형태는 로컬/원격이 동일하다.
        성공 { ok:true, state:{...변경된 필드}, data:{...트랜잭션 결과} }
        실패 { ok:false, code:'INSUFFICIENT_POINTS', message:'...' }
     4) 시간은 Api.now() 로만 읽는다. Date.now() 직접 호출 금지.
        → 대전권 시간 회복이 기기 시계 조작에 뚫리지 않게 하려면
          서버 시각이 기준이어야 한다.
     5) 중복 요청 방지: 같은 트랜잭션이 처리 중이면 두 번째 호출은 거절된다.
        (연타로 포인트가 두 번 빠지는 사고 예방 — 서버에서도 같은 문제가 난다)

   서버 연동 시 구현해야 할 엔드포인트 목록은 docs/SERVER_CONTRACT.md 참조.
   ══════════════════════════════════════════════════════════════════════════ */

// v111: 일일 광고 뽑기 한도 (기획 확정치 10회). 코드에 3이 하드코딩돼 있던 것을 상수로 승격.
const AD_GACHA_DAILY_MAX = 10;
(function (global) {
  'use strict';
  // NOTE: game.js 의 G / LB_TICKET_MAX 등은 top-level const 라 window 에 붙지 않는다.
  //   같은 전역 렉시컬 환경을 공유하므로 아래에서는 맨이름으로 참조한다(호출 시점 해석).

  const SAVE_KEY = 'callupNine.save.v86';   // 스키마 무변경 — 기존 세이브 호환
  const SUPPORTED_SAVE_VERSIONS = [86, 111];   // v113: 86=구 스키마(로드 시 자동 변환), 111=현행
  const DEMO_FIXTURE = 'data/demo-user.json';

  // ── 공통 응답 헬퍼 ────────────────────────────────────────────────
  const ok = (state, data) => ({ ok: true, state: state || {}, data: data || {} });
  const fail = (code, message) => ({ ok: false, code, message: message || code });

  // ── 중복 요청 가드 ────────────────────────────────────────────────
  const inflight = new Set();
  function guard(key, fn) {
    if (inflight.has(key)) return Promise.resolve(fail('IN_FLIGHT', '처리 중입니다.'));
    inflight.add(key);
    return Promise.resolve()
      .then(fn)
      .finally(() => inflight.delete(key));
  }

  /* ════════════════════════════════════════════════════════════════
     LocalBackend — 현재 동작. 판정·차감을 클라이언트에서 수행한다.
       ⚠ 이 백엔드는 개발/데모 전용이다. 콘솔에서 얼마든지 조작 가능하다.
         실서비스에서는 RemoteBackend 로 전환해야 한다.
     ════════════════════════════════════════════════════════════════ */
  /* 결정론적 의사난수 — 같은 키에 항상 같은 값. 더미 순위표가 새로고침마다
     흔들리면 UI 검증(본인 하이라이트·정렬)을 재현할 수 없다. */
  function _stubRand(key) {
    let h = 2166136261;
    for (let i = 0; i < key.length; i++) { h ^= key.charCodeAt(i); h = Math.imul(h, 16777619); }
    return ((h >>> 0) % 100000) / 100000;
  }
  const _STUB_A = ['불꽃','새벽','강속구','끝내기','대타','철벽','9회말','만루','직관','포수'];
  const _STUB_B = ['홈런왕','장인','아저씨','국민타자','대장','마니아','일지매','에이스','수집가','감독'];
  function _stubName(i) {
    const a = _STUB_A[i % _STUB_A.length], b = _STUB_B[(i * 7 + 3) % _STUB_B.length];
    return a + b + ((i % 90) + 10);
  }
  /* ── v239: 더미 랭크 모집단 — 순위표 · 매칭 후보 · 챌린저 심사가 **같은 240 계정**을 본다.
     승점은 낮은 쪽이 두터운 분포(0~2,600). 계정마다 시즌 경기 수 · 최근 경기일 · 제재/테스트 · 덱 검증 상태를
     uid 시드로 정해 둔다(새로고침해도 같다). 규칙은 전부 src/01-rank.js 의 순수 함수가 판정한다 —
     서버 전환 시 서버가 같은 판정을 실제 계정 · 등록 덱에 대해 한다(docs/RANK.md). */
  const _STUB_N = 240;
  function _stubRp(i) { const r = _stubRand('rp:' + i); return Math.floor(r * r * 2600); }
  let _rankBase = null;
  function _rankAccounts(now) {
    if (!_rankBase) {
      _rankBase = [];
      for (let i = 0; i < _STUB_N; i++) {
        const uid = 'u' + i, dk = _stubDeckOf(uid);
        _rankBase.push({
          uid, name: _stubName(i), points: _stubRp(i),
          seasonGames: Math.floor(_stubRand('sg:' + i) * 90),
          prevSeasonGames: Math.floor(_stubRand('pg:' + i) * 90),
          idleDays: Math.floor(_stubRand('idle:' + i) * 20),          // 마지막 정상 완료 경기로부터 지난 날
          reachedRank: _stubRand('rt:' + i),                           // 그 점수에 도달한 순서(작을수록 먼저)
          sanctioned: _stubRand('sx:' + i) < 0.03, test: _stubRand('tx:' + i) < 0.02,
          rulesVersion: _stubRand('rv:' + i) < 0.04 ? RANK_RULES_VERSION - 1 : RANK_RULES_VERSION,
          verified: _stubRand('vf:' + i) >= 0.04, latest: true,
          starters: dk.pitcher ? 1 : 0, batters: dk.batters.length, bullpen: dk.bullpen.length,
        });
      }
    }
    return _rankBase.map(a => Object.assign({}, a, {
      lastGameAt: now - a.idleDays * 86400000 - 3600000,
      reachedAt: 1700000000000 + Math.floor(a.reachedRank * 1e9) }));
  }
  /* 챌린저 정원 — 시즌 중에는 바꾸지 않는다(시즌 id 로 고정). 첫 시즌 30명 · 그 뒤 이전 시즌 활동 계정의 1%. */
  let _matchSeed = 0x9e3779b9;
  const _chalQuota = {};
  function _challengerQuota(sid, accounts) {
    if (!(sid in _chalQuota)) {
      _chalQuota[sid] = rankChallengerQuota(accounts.filter(rankIsActiveAccount).length, rankSeasonNo(sid) <= 1);
    }
    return _chalQuota[sid];
  }
  /* 오늘(04시 경계)의 챌린저 명단 — 더미 계정 + 나. */
  function _challengerBoard() {
    const now = Api.now(), sid = rankSeasonIdNow();   // Api.now — 검사기가 시각을 바꿔 볼 수 있게 공개 시계를 읽는다
    const acc = _rankAccounts(now);
    const quota = sid ? _challengerQuota(sid, acc) : 0;
    const all = acc.concat([rankMyAccount()]);
    return { now, sid, quota, uids: sid ? rankChallengerSet(all, quota, now) : [] };
  }
  /* 승점 → 티어(더미 계정). 1,400 이상이어도 오늘 명단에 든 계정만 챌린저다. */
  function _stubTier(rp, uid, chal) {
    return (chal && chal.indexOf(uid) >= 0) ? RANK_CHALLENGER : rankTierByPoints(rp);
  }
  /* 축별 모집단. 같은 축·같은 내 값이면 같은 표를 돌려준다(로비 배지 ↔ 화면 정합). */
  const _poolCache = {};
  function _stubPool(board, myVal) {
    const ck = board + '|' + myVal + '|' + (G.player.tier || '') + '|' + (G.player.name || '');
    if (_poolCache[ck]) return _poolCache[ck];
    const better = lbHigherIsBetter(board);
    const N = _STUB_N;
    const pool = [];
    const chal = _challengerBoard().uids;                     // v239: 오늘의 챌린저 명단
    for (let i = 0; i < N; i++) {
      const r = _stubRand(board + ':' + i);
      const rp = _stubRp(i);                                  // v239: 티어 분포용 승점 — 랭크 모집단과 같은 값
      let v;
      /* v173: 조정 지표 도입으로 더미도 리그 평균 근처에 몰리게 잡는다.
         (조정타율은 평균 회귀가 걸려 실제로도 .28~.37 범위를 벗어나기 어렵다) */
      if (board === 'avg')          v = 0.285 + r * 0.085;    // 조정타율 .285~.370
      else if (board === 'era')     v = 3.10 + r * 2.30;      // 조정 ERA 3.10~5.40
      else if (board === 'hr')      v = Math.round(r * 85);
      else if (board === 'hits')    v = Math.round(30 + r * 260);   // 누적 안타
      else if (board === 'so')      v = Math.round(20 + r * 210);   // 누적 탈삼진
      else if (board === 'weekly')  v = Math.round(r * 600);    // v239: 승 +25 눈금
      else                          v = rp;                   // 'tier' 축은 승점 그 자체
      pool.push({ uid: 'u' + i, name: _stubName(i), value: v, rp,
                  tier: _stubTier(rp, 'u' + i, chal), club: TEAMS[i % TEAMS.length].team_id,
                  title: null, me: false });
    }
    if (myVal !== null && myVal !== undefined) {
      const t = titleById(G.player.title);
      pool.push({ uid: 'me', name: G.player.name || '나', value: myVal,
                  rp: G.player.points2 | 0, tier: G.player.tier,
                  club: G.player.club || null, me: true,
                  title: (t && t.id !== 'none') ? t.name : null,
                  titleColor: t ? t.color : null });
    }
    pool.sort((a, b) => better ? (b.value - a.value) : (a.value - b.value));
    pool.forEach((e, i) => e.rank = i + 1);
    // 티어 내 순위도 함께 매긴다
    const seen = {};
    pool.forEach(e => { seen[e.tier] = (seen[e.tier] || 0) + 1; e.tierRank = seen[e.tier]; });
    _poolCache[ck] = pool;
    return pool;
  }
  /* 더미 유저의 1군 덱 — uid 시드로 결정론적 구성. */
  function _stubDeckOf(uid) {
    /* ★ 카드 항목에는 items:[] 를 함께 실어 둔다.
       선수별 장착(코스튬·장비)이 열리면 서버가 이 배열만 채우면 되고
       클라 렌더는 그대로 동작한다(빈 배열이면 '장착 없음'으로 표시). */
    const wrap = c => c ? Object.assign({}, c, { items: c.items || [] }) : null;
    /* ★ v172: 내 카드의 '강화분'을 드러낸다.
       ⚠ findCard() 는 **이미** 훈련 스탯(e.st)과 콜업 등급 상승(_up/_baseTier)을
         반영해서 돌려준다(02-state.js). 그래서 findCard 결과를 기준값으로 쓰면
         강화 전후가 같아져 배지가 뜨지 않는다(v172 초판에서 실측).
         원본은 ALL_CARDS 에서 직접 꺼내 비교해야 한다.
       ⚠ 남의 덱은 서버가 확정한 값이 와야 하므로 여기서 계산하지 않는다. */
    const wrapMine = c => {
      if (!c) return null;
      const o = wrap(c);
      const raw = ALL_CARDS.find(x => x.id === c.id) || null;
      o.stat = {};
      o.up = c._up || 0;
      if (c._baseTier && c._baseTier !== c.tier) o.baseTier = c._baseTier;
      ['def', 'atk', 'spd'].forEach(k => {
        const cur = (typeof c[k] === 'number') ? c[k] : null;
        if (cur === null) return;
        o.stat[k] = cur;
        const base = (raw && typeof raw[k] === 'number') ? raw[k] : null;
        if (base !== null && base !== cur) o.stat[k + 'Base'] = base;
      });
      return o;
    };
    if (uid === 'me') {
      const d = getActiveDeck();
      const pick = id => id ? wrapMine(findCard(id)) : null;
      const uc = G.player.userChar;
      return { name: G.player.name || '나', me: true,
               pitcher: pick(d.pitcher),
               bullpen: (d.bullpen || []).map(pick).filter(Boolean),
               batters: (d.batters || []).map(pick).filter(Boolean),
               stadium: G.player.stadium || 'empty',
               adActive: G.player.adActive || null,
               adOwned: (G.player.adCards || []).slice(),
               userCharIn: [d.pitcher, ...(d.bullpen||[]), ...(d.batters||[])]
                             .some(id => id === (uc && uc.id)) };
    }
    const P = ALL_CARDS.filter(c => c.type === 'pitcher');
    const B = ALL_CARDS.filter(c => c.type === 'batter');
    const at = (arr, k) => arr[Math.floor(_stubRand(uid + k) * arr.length) % arr.length];
    const uniq = (arr, keys) => {
      const out = [], used = {};
      for (const k of keys) {
        let c = at(arr, k), guard = 0;
        while (c && used[c.id] && guard++ < 20) c = arr[(arr.indexOf(c) + 1) % arr.length];
        if (c && !used[c.id]) { used[c.id] = 1; out.push(c); }
      }
      return out;
    };
    const sk = Object.keys(STADIUMS);
    const ad = (_stubRand(uid + ':ad') > 0.5)
             ? TEAMS[Math.floor(_stubRand(uid + ':adt') * TEAMS.length) % TEAMS.length].team_id
             : null;
    return { name: _stubName(parseInt(uid.slice(1), 10) || 0), me: false,
             pitcher: wrap(at(P, ':p')),
             bullpen: uniq(P, [':b0', ':b1']).map(wrap),
             batters: uniq(B, [':t0', ':t1', ':t2', ':t3']).map(wrap),
             stadium: sk[Math.floor(_stubRand(uid + ':st') * sk.length) % sk.length],
             adActive: ad, adOwned: ad ? [ad] : [],
             userCharIn: false };
  }

  const LocalBackend = {
    name: 'local',

    now() { return Date.now(); },

    async loadProfile() {
      try {
        const raw = localStorage.getItem(SAVE_KEY);
        if (raw) {
          const d = JSON.parse(raw);
          // v113: v111 부터 세이브 버전을 올렸는데 이 게이트가 86 고정이라
          //   새로 쓴 세이브를 전부 폐기하고 데모 픽스처로 되돌아갔다(진행 손실 + 구 카드 id 재주입).
          //   지원 버전 목록으로 바꾼다. 구 버전 변환은 applyProfile 이 담당한다.
          if (d && SUPPORTED_SAVE_VERSIONS.indexOf(d.v) >= 0) return ok({}, { profile: d, source: 'save' });
        }
      } catch (e) { /* 손상된 세이브는 무시하고 신규로 */ }
      // 세이브가 없으면 데모 픽스처를 신규 유저 초기값으로 사용
      try {
        const res = await fetch(DEMO_FIXTURE, { cache: 'no-store' });
        if (res.ok) return ok({}, { profile: await res.json(), source: 'demo' });
      } catch (e) { /* 단일 HTML(file://) 환경에선 fetch 실패 — 인라인 폴백 사용 */ }
      const inline = global.DEMO_USER_FIXTURE || null;
      return ok({}, { profile: inline, source: inline ? 'demo-inline' : 'empty' });
    },

    async saveProfile(snapshot) {
      try { localStorage.setItem(SAVE_KEY, JSON.stringify(snapshot)); return ok(); }
      catch (e) { return fail('STORAGE_FAILED', String(e)); }
    },

    async resetProfile() {
      try { localStorage.removeItem(SAVE_KEY); return ok(); }
      catch (e) { return fail('STORAGE_FAILED', String(e)); }
    },

    // ── 재화 차감 ──
    async spendPoints(amount, reason) {
      const p = G.player;
      if (p.points < amount) return fail('INSUFFICIENT_POINTS', `필요 ${amount} / 보유 ${p.points}`);
      p.points -= amount;
      return ok({ points: p.points }, { spent: amount, reason: reason || '' });
    },

    async grantPoints(amount, reason) {
      const p = G.player;
      p.points += amount;
      return ok({ points: p.points }, { granted: amount, reason: reason || '' });
    },

    // ── 대전권 ──
    async consumeTicket() {
      const p = G.player, max = LB_TICKET_MAX;
      if (p.tickets <= 0) return fail('NO_TICKET', '대전권이 없습니다.');
      if (p.tickets >= max) G.ticketAt = this.now();   // 만수위→소비 시점부터 회복 시작
      p.tickets -= 1;
      return ok({ tickets: p.tickets, ticketAt: G.ticketAt });
    },

    // v167: opts.overflow 가 true 면 상한(LB_TICKET_MAX)을 넘겨 지급한다.
    //   주간 보상 5차전(5장)·7차전(7장)처럼 상한 이상을 주는 보상이 조용히 소멸하는 것을 막는다.
    //   초과 상태에서는 시간 회복이 진행되지 않는다(ticketTick 이 max 이상이면 즉시 반환).
    //   광고·데일리 등 일상 지급은 종전대로 상한을 지킨다.
    async grantTicket(count, opts) {
      const p = G.player, max = LB_TICKET_MAX;
      const n = count || 1;
      const before = p.tickets;
      p.tickets = (opts && opts.overflow) ? (p.tickets + n) : Math.min(max, p.tickets + n);
      if (p.tickets >= max) G.ticketAt = this.now();
      return ok({ tickets: p.tickets, ticketAt: G.ticketAt },
                { granted: p.tickets - before, requested: n, overflow: !!(opts && opts.overflow) });
    },

    // ── 가챠 ──
    //  ⚠ 로컬 추첨. 실서비스에서는 반드시 서버가 뽑아야 한다
    //    (확률 공시 의무 + 클라이언트 조작 방지).
    async drawGacha(count, useAd, adToken) {
      const p = G.player;
      if (useAd) {
        if (p.adGachaCount >= AD_GACHA_DAILY_MAX) return fail('AD_LIMIT', `일일 광고 뽑기 ${AD_GACHA_DAILY_MAX}회를 모두 사용했습니다.`);
        if (!adToken) return fail('AD_TOKEN_REQUIRED', '광고 시청 토큰이 없습니다.');
        p.adGachaCount += 1;
      } else {
        const cost = count === 1 ? 100 : 900;
        if (p.points < cost) return fail('INSUFFICIENT_POINTS', `필요 ${cost} / 보유 ${p.points}`);
        p.points -= cost;
      }
      // v167: 누적 뽑기 수. 마일스톤 확률 산정 기준이며, 추첨보다 먼저 올려야
      //   '100회째 뽑기'부터 해금 확률이 적용된다.
      p.gachaTotal = (p.gachaTotal || 0) + count;
      const cards = [];
      for (let i = 0; i < count; i++) cards.push(rollGachaCard());
      return ok({ points: p.points, adGachaCount: p.adGachaCount, gachaTotal: p.gachaTotal }, { cards });
    },

    // ── 상점 ──
    async purchase(sku, price) {
      const p = G.player;
      // v263 경기 UI 테마(uiTheme:<id>) — 가격은 카탈로그(tools/ui-themes/themes.json → C9Themes.quote)가 정하고 호출부 값은 쓰지 않는다.
      //   보유 중이면 차감 없이 거절(ALREADY_OWNED), 성공하면 보유 목록까지 여기서 기록한다 — 서버 계약(docs/SERVER_CONTRACT.md)과 같은 규칙.
      let theme = null;
      if (/^uiTheme:/.test(String(sku))) {
        theme = global.C9Themes ? global.C9Themes.quote(sku, p) : { ok: false, code: 'UNKNOWN_SKU', message: '판매하지 않는 경기 UI 테마입니다.' };
        if (!theme.ok) return fail(theme.code, theme.message);
        price = theme.price;
      }
      if (p.points < price) return fail('INSUFFICIENT_POINTS', `필요 ${price} / 보유 ${p.points}`);
      p.points -= price;
      if (theme) p.ownedUiThemes = (Array.isArray(p.ownedUiThemes) ? p.ownedUiThemes : []).concat(theme.id);
      if (global.Season) Season.track('shop');   // v217 시즌 미션 집계 — 굿즈샵 구매 횟수
      return ok(theme ? { points: p.points, ownedUiThemes: p.ownedUiThemes.slice() } : { points: p.points }, { sku });
    },

    // ── 광고 보상 ──
    //  ⚠ 로컬에서는 광고 시청을 검증할 방법이 없다. 실서비스에서는
    //    광고 네트워크 S2S 콜백으로 서버가 확인한 뒤에만 지급해야 한다.
    async claimAdReward(kind, adToken) {
      if (kind === 'ticket') return this.grantTicket(1);
      return ok({}, { kind, adToken: adToken || null });
    },

    // ── 데일리 보상 ──
    async claimDaily() {
      const d = lbDaily();
      if (d.claimed) return fail('ALREADY_CLAIMED', '오늘 보상은 이미 수령했습니다.');
      if (lbDoneCount() < 4) return fail('NOT_COMPLETED', '미션을 모두 달성해야 합니다.');
      d.claimed = true;
      if (global.Season) Season.track('daily');   // v217 시즌 미션 집계 — 홈인 보상 수령 횟수
      const p = G.player;
      p.points += 500;
      await this.grantTicket(1);
      return ok({ points: p.points, tickets: p.tickets }, { points: 500, tickets: 1 });
    },

    /* ── 리더보드 (v169) ──
       ⚠ 순위는 전적으로 서버 권위 데이터다. 로컬에는 다른 유저가 존재하지 않으므로
         '표시 검증용' 결정론적 더미를 만든다(시드 고정 → 새로고침해도 같은 표).
         응답에 stub:true 를 실어 화면이 예시임을 명시하게 한다. */
    /* v170: 스코프 2종.
         scope 'top'  → 전체 상위 N
         scope 'tier' → 내 티어 전원(스크롤로 티어 전체를 훑을 수 있게)
       더미 모집단은 _stubPool() 이 한 번 만들어 캐시한다. 로비의 '티어 내 순위'
       배지와 리더보드 화면이 같은 표를 봐야 숫자가 어긋나지 않는다. */
    async fetchLeaderboard(board, opts) {
      opts = opts || {};
      const myVal = lbMyValue(board);
      if (board === 'club') {
        const rows = TEAMS.map(t => {
          const mine = (G.player.club === t.team_id);
          return { club: t.team_id, members: Math.floor(_stubRand('m' + t.team_id) * 900) + 60,
                   value: Math.round(_stubRand(board + t.team_id) * 40000 + 5000) + (mine ? lbClubScore() : 0),
                   me: mine };
        }).sort((a, b) => b.value - a.value).map((r, i) => Object.assign(r, { rank: i + 1 }));
        return ok({}, { rows, myValue: myVal, myRank: null, total: TEAMS.length, stub: true });
      }

      const pool = _stubPool(board, myVal);
      const meRow = pool.find(e => e.me);
      let rows, myIndex = -1, scopeLabel = '';

      if (opts.scope === 'tier') {
        const myTier = G.player.tier;
        rows = pool.filter(e => e.tier === myTier);
        rows.forEach((e, i) => e.tierRank = i + 1);
        myIndex = rows.findIndex(e => e.me);
        scopeLabel = myTier;
      } else {
        rows = pool.slice(0, opts.limit || LB_PAGE);
      }
      return ok({}, { rows, myValue: myVal, myRank: meRow ? meRow.rank : null,
                      myTierRank: meRow ? meRow.tierRank : null,
                      tierTotal: pool.filter(e => e.tier === G.player.tier).length,
                      myIndex, scopeLabel, total: pool.length, stub: true });
    },

    /* 내 티어 안에서의 순위만 가볍게 — 로비 캡슐 배지가 쓴다. */
    async fetchMyTierRank(board) {
      const b = board || 'tier';
      const pool = _stubPool(b, lbMyValue(b));
      const mine = pool.filter(e => e.tier === G.player.tier);
      const me = mine.find(e => e.me);
      return ok({}, { rank: me ? me.tierRank : null, total: mine.length,
                      tier: G.player.tier, stub: true });
    },

    /* 다른 유저의 1군 덱 — 순위표에서 이름을 눌렀을 때 보여 준다.
       더미는 uid 를 시드로 카드 풀에서 결정론적으로 뽑는다(같은 유저 = 항상 같은 덱). */
    async fetchUserDeck(uid) {
      const entry = _stubDeckOf(uid);
      return ok({}, entry);
    },

    // ── 대전권 포인트 구매 (v169) ──    // ── 대전권 포인트 구매 (v169) ──
    //  광고 지급과 달리 재화가 오가므로 잔액·상한을 서버가 확정해야 한다.
    async buyTicket() {
      const p = G.player;
      if (p.tickets >= LB_TICKET_MAX) return fail('TICKET_FULL', `대전권이 이미 최대치(${LB_TICKET_MAX})입니다.`);
      if (p.points < TICKET_POINT_PRICE) return fail('NO_POINTS', '포인트가 부족합니다.');
      p.points -= TICKET_POINT_PRICE;
      await this.grantTicket(1);
      return ok({ points: p.points, tickets: p.tickets, ticketAt: G.ticketAt },
                { price: TICKET_POINT_PRICE });
    },

    // ── 주간 보상 (v167) ──
    //  하루 1칸씩 순차 지급. 광고 시청이 조건이지만, 광고 로드 실패 시에도
    //  adFallback 플래그와 함께 지급한다(fill rate 미달로 진행이 막히면 안 된다).
    //  ⚠ 실서비스에서는 서버가 '오늘 수령 여부'와 광고 S2S 콜백을 검증해야 한다.
    //    로컬 판정은 기기 시각 조작에 뚫린다.
    async claimWeekly(index, adToken) {
      const w = lbWeekly();
      if (!weeklyCanClaim()) return fail('ALREADY_CLAIMED', '오늘 주간 보상은 이미 받았습니다.');
      const idx = weeklyNextIndex();
      if (typeof index === 'number' && index !== idx) {
        return fail('WRONG_INDEX', '수령 순서가 맞지 않습니다.');
      }
      const rw = WEEKLY_REWARDS[idx];
      if (!rw) return fail('BAD_INDEX', '잘못된 보상 칸입니다.');

      // 7칸을 모두 받은 상태에서 새로 받으면 새 주기를 시작한다.
      if (w.day >= WEEKLY_DAYS) { w.day = 0; w.cycle = (w.cycle || 1) + 1; }

      const p = G.player;
      if (rw.points) p.points += rw.points;
      // 주간 보상 대전권은 상한 초과를 허용한다(5장·7장이 소멸하지 않도록).
      if (rw.tickets) await this.grantTicket(rw.tickets, { overflow: true });

      w.day += 1;
      w.date = lbToday();
      if (global.Season && w.day >= WEEKLY_DAYS) Season.track('weekly');   // v217 7차전 수령 = 주간 보상 완주 1회

      return ok({ points: p.points, tickets: p.tickets, weekly: w },
                { index: idx, points: rw.points || 0, tickets: rw.tickets || 0,
                  adFallback: !adToken, day: w.day, cycle: w.cycle });
    },

    /* ── 우편함 (v217) ──
       [사용자 지시] "우편함은 운영진이 유저에게 메시지나 알림, 아이템 선물을 보낼 때 사용."
       피드는 로컬에서는 14-mailbox.js 의 MAIL_FEED(시드) 그대로다. 서버가 생기면 GET /mail 이 대신한다. */
    async fetchMail() {
      const feed = (typeof MAIL_FEED !== 'undefined') ? MAIL_FEED : [];
      return ok({}, { items: JSON.parse(JSON.stringify(feed)), stub: true });
    },
    /* 선물 수령 — 판정(중복·만료·첨부 유무)과 지급을 한 트랜잭션으로 묶는다.
       ⚠ 실서비스에서는 서버가 수령 여부를 들고 있어야 한다. 로컬 claimed 목록은 콘솔에서 지울 수 있다. */
    async claimMail(id) {
      const MB = global.Mailbox;
      if (!MB) return fail('NOT_FOUND', '우편함 모듈이 없습니다.');
      const item = MB.get(id);
      if (!item) return fail('NOT_FOUND', '우편을 찾을 수 없습니다.');
      const ms = MB.state();
      if (ms.claimed.indexOf(id) >= 0) return fail('ALREADY_CLAIMED', '이미 받은 선물입니다.');
      if (MB.isExpired(item)) return fail('EXPIRED', '기한이 지난 우편입니다.');
      const atts = item.attachments || [];
      if (!atts.length) return fail('NO_ATTACHMENT', '첨부된 선물이 없습니다.');
      const p = G.player;
      const granted = [];
      let points = 0, tickets = 0;
      for (const a of atts) {
        if (a.kind === 'points') {
          p.points += (a.qty | 0); points += (a.qty | 0);
          granted.push({ kind: 'points', qty: a.qty | 0 });
        } else if (a.kind === 'tickets') {
          // 선물 대전권은 주간 보상처럼 상한 초과를 허용한다(소멸 방지)
          await this.grantTicket(a.qty | 0, { overflow: true }); tickets += (a.qty | 0);
          granted.push({ kind: 'tickets', qty: a.qty | 0 });
        } else if (a.kind === 'card') {
          if (typeof addToCollection === 'function') addToCollection(a.id);
          const c = (typeof findCard === 'function') ? findCard(a.id) : null;
          granted.push({ kind: 'card', id: a.id, name: c ? c.name : a.id });
        } else if (a.kind === 'stadium') {
          if (!Array.isArray(p.ownedStadiums)) p.ownedStadiums = ['empty'];
          if (p.ownedStadiums.indexOf(a.id) < 0) p.ownedStadiums.push(a.id);
          const s = (typeof STADIUMS !== 'undefined') ? STADIUMS[a.id] : null;
          granted.push({ kind: 'stadium', id: a.id, name: s ? s.name : a.id });
        } else if (a.kind === 'adcard') {
          if (!Array.isArray(p.adCards)) p.adCards = [];
          if (p.adCards.indexOf(a.id) < 0) p.adCards.push(a.id);
          const t = (typeof teamById === 'function') ? teamById(a.id) : null;
          granted.push({ kind: 'adcard', id: a.id, name: t ? t.name : a.id });
        }
      }
      ms.claimed.push(id);
      return ok({ points: p.points, tickets: p.tickets }, { id, points, tickets, granted });
    },

    /* ── 시즌 미션 보상 (v217) ──
       [사용자 지시] "미션에 시즌 보상 추가."
       판정은 Season.progress(클라 집계). 실서비스에서는 서버가 경기·뽑기·구매 로그로 같은 통계를 다시 센다.
       멱등: 같은 id 두 번째 호출은 ALREADY_CLAIMED 로 거절된다(재화가 두 번 나가지 않는다). */
    async claimSeason(id) {
      const S = global.Season;
      if (!S) return fail('BAD_ID', '시즌 모듈이 없습니다.');
      const m = S.missionById(id);
      if (!m) return fail('BAD_ID', '알 수 없는 시즌 미션입니다.');
      const st = S.state();
      if (st.claimed.indexOf(id) >= 0) return fail('ALREADY_CLAIMED', '이미 받은 보상입니다.');
      const pr = S.progress(m, st);
      if (!pr.done) return fail('NOT_DONE', `아직 달성하지 못했습니다 (${pr.cur} / ${pr.target}).`);
      const p = G.player, rw = m.reward || {};
      if (rw.points) p.points += rw.points;
      if (rw.tickets) await this.grantTicket(rw.tickets, { overflow: true });
      if (rw.cardId && typeof addToCollection === 'function') addToCollection(rw.cardId);
      st.claimed.push(id);
      return ok({ points: p.points, tickets: p.tickets },
                { id, points: rw.points || 0, tickets: rw.tickets || 0, cardId: rw.cardId || null });
    },

    /* ── 랭크 매칭 (v239) ──
       등록 덱 후보 조건 · ±100 → ±150 → ±200 검색은 rankMatchSearch(src/01-rank.js). 기다리지 않고 바로 답한다.
       후보가 1명 이상이면 그 안에서 무작위로 하나 — 0명이면 NO_CANDIDATE(랭크 경기 시작 불가 · 대전권은 쓰기 전이다).
       ⚠ 로컬(데모)에서는 고른 계정의 **신원**(uid · 승점)만 쓴다. 실제 경기 상대 덱은 지금처럼 generateAIDeck 이 만든다 —
         더미 계정의 덱은 무작위 표본이라 경기 균형을 맡길 수 없다. 서버 전환 시 서버가 검증한 등록 덱이 온다. */
    async findRankMatch() {
      const my = rankInt(G.player.points2);
      const decks = _rankAccounts(Api.now());
      const res = rankMatchSearch(my, 'me', decks);
      if (!res.ok) return fail('NO_CANDIDATE', '조건에 맞는 상대 덱이 없습니다.');
      /* 고르기는 Math.random 을 쓰지 않는다 — 게임 시작 직후의 난수 순서(깃발 디자인 고르기 등)를 매칭이 밀어내지 않게 따로 굴린다. */
      _matchSeed = (Math.imul(_matchSeed ^ (Api.now() & 0x7fffffff), 1103515245) + 12345) >>> 0;
      const pick = res.candidates[(_matchSeed >>> 8) % res.candidates.length];
      return ok({}, { uid: pick.uid, name: pick.name, points: pick.points, tier: rankTierByPoints(pick.points),
                      stage: res.stage, range: res.range, candidates: res.candidates.length,
                      myPoints: my, level: null, rulesVersion: RANK_RULES_VERSION, stub: true });
    },

    /* ── 챌린저 자격 (v239) ── 하루 한 번(04시 경계) 클라가 묻는다. 서버에서는 04시에 만든 명단을 그대로 돌려준다. */
    async fetchChallenger() {
      const b = _challengerBoard(), me = rankMyAccount();
      const i = b.uids.indexOf('me');
      return ok({}, { challenger: i >= 0, rank: i >= 0 ? i + 1 : null, quota: b.quota, filled: b.uids.length,
                      eligible: rankChallengerEligible(me, b.now), season: b.sid,
                      need: { points: RANK_CHAL.minPoints, games: RANK_CHAL.minGames, activeDays: RANK_CHAL.activeDays },
                      mine: { points: me.points, games: me.seasonGames, lastGameAt: me.lastGameAt }, stub: true });
    },

    /* ── 최초 티어 달성 보상 (v239) ── 시즌 · 티어별 1회. 장부(G.rank.achieved)에 없는 티어만 준다 — 재승급 · 두 번째 호출은 0건. */
    async claimTierReward() {
      const p = G.player, tiers = rankNewlyAchieved(p.tier);
      let points = 0;
      tiers.forEach(t => { const rw = RANK_FIRST_REWARD[t]; if (rw && rw.points) points += rw.points; });
      p.points += points;
      return ok({ points: p.points }, { tiers, points, season: rankSeasonIdNow() });
    },

    // ── 경기 보상 ──
    //  matchToken/seed 는 로컬에서는 쓰이지 않지만 인터페이스를 미리 맞춰 둔다.
    //  서버 전환 시: 서버가 발급한 seed 로 재시뮬해 결과를 검증한 뒤 지급한다
    //  (엔진이 결정론임을 v87 감사에서 실측 확인 — 같은 시드 = 같은 결과).
    async grantMatchReward(matchToken, outcome, payload) {
      const p = G.player;
      // v114: 티어 배율. 서버 전환 시 배율표는 서버가 들고 있어야 한다(클라 조작 방지).
      const base = outcome === 'win' ? 250 : outcome === 'draw' ? 100 : 50;
      const pts = (typeof applyTierBonus === 'function') ? applyTierBonus(base, p.tier) : base;
      // v239: 등락폭은 경기 시작 시 실제 승점 구간으로(payload.startPoints — 서버는 매칭 때 기록해 둔 값을 쓴다)
      const before = rankInt(p.points2);
      const start = (payload && typeof payload.startPoints === 'number') ? payload.startPoints : before;
      p.points += pts;
      p.points2 = rankApplyDelta(before, rankDelta(start, outcome, payload && payload.oppLevel));
      p.tier = rankResolveTier(p.tier, p.points2);
      const rating = p.points2 - before;
      if (outcome === 'win') p.wins = (p.wins || 0) + 1;
      else if (outcome === 'lose') p.losses = (p.losses || 0) + 1;
      return ok({ points: p.points, points2: p.points2, wins: p.wins, losses: p.losses },
                { pointsReward: pts, ratingDelta: rating, matchToken, payload: payload || null });
    },
  };

  /* ════════════════════════════════════════════════════════════════
     RemoteBackend — 서버 전환용 골격.
       엔드포인트/페이로드는 docs/SERVER_CONTRACT.md 와 1:1 대응한다.
       아직 서버가 없으므로 호출 시 NOT_IMPLEMENTED 를 돌려준다
       (조용히 로컬로 폴백하면 "서버 붙은 줄 알았는데 클라 계산"이라는
        최악의 상황이 생기므로 일부러 실패시킨다).
     ════════════════════════════════════════════════════════════════ */
  function makeRemoteBackend(baseUrl) {
    let skew = 0;   // 서버-클라 시각 차이(ms)

    async function call(method, path, body) {
      const res = await fetch(baseUrl + path, {
        method,
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: body ? JSON.stringify(body) : undefined,
      });
      let json = null;
      try { json = await res.json(); } catch (e) { /* noop */ }
      if (!res.ok) {
        const f = fail((json && json.code) || 'HTTP_' + res.status, (json && json.message) || res.statusText);
        if (json && json.state && typeof json.state === 'object') f.state = json.state;   // v263: 거절과 함께 온 현재 상태(예: ALREADY_OWNED)를 넘긴다
        return f;
      }
      return json;
    }

    return {
      name: 'remote',
      now() { return Date.now() + skew; },
      async syncClock() {
        const r = await call('GET', '/time');
        if (r && r.ok && r.data && r.data.epochMs) skew = r.data.epochMs - Date.now();
        return r;
      },
      loadProfile: () => call('GET', '/profile'),
      saveProfile: (s) => call('PUT', '/profile/deck', { decks: s.decks, activeDeckId: s.activeDeckId }),
      resetProfile: async () => fail('NOT_IMPLEMENTED', '서버에서는 프로필 초기화를 지원하지 않습니다.'),
      spendPoints: (a, r) => call('POST', '/wallet/spend', { amount: a, reason: r }),
      grantPoints: async () => fail('NOT_ALLOWED', '포인트 지급은 클라이언트가 요청할 수 없습니다.'),
      consumeTicket: () => call('POST', '/ticket/consume', {}),
      grantTicket: async () => fail('NOT_ALLOWED', '대전권 지급은 광고 검증(S2S) 후 서버가 수행합니다.'),
      drawGacha: (c, useAd, adToken) => call('POST', '/gacha/draw', { count: c, useAd: !!useAd, adToken }),
      purchase: (sku) => call('POST', '/shop/purchase', { sku }),
      claimAdReward: (kind, adToken) => call('POST', '/ad/claim', { kind, adToken }),
      claimDaily: () => call('POST', '/daily/claim', {}),
      claimWeekly: (index, adToken) => call('POST', '/weekly/claim', { index, adToken }),   // v167
      buyTicket: () => call('POST', '/ticket/buy', {}),                                    // v169
      fetchLeaderboard: (board, opts) => call('GET', '/leaderboard/' + board, opts || {}), // v169
      fetchMyTierRank: (board) => call('GET', '/leaderboard/' + (board||'tier') + '/me', {}),  // v170
      fetchUserDeck: (uid) => call('GET', '/user/' + uid + '/deck', {}),                       // v170
      grantMatchReward: (token, outcome, payload) =>
        call('POST', '/match/result', { matchToken: token, outcome, replay: payload }),
      fetchMail: () => call('GET', '/mail'),                                                  // v217 우편함 피드
      claimMail: (id) => call('POST', '/mail/claim', { id }),                                // v217 우편 선물 수령
      claimSeason: (id) => call('POST', '/season/claim', { id }),                            // v217 시즌 미션 보상
      findRankMatch: () => call('POST', '/match/find', {}),                                  // v239 랭크 매칭(등록 덱 후보 검색)
      fetchChallenger: () => call('GET', '/rank/challenger'),                                // v239 챌린저 자격(매일 04시 명단)
      claimTierReward: () => call('POST', '/rank/tier-reward', {}),                          // v239 최초 티어 달성 보상
    };
  }

  /* ════════════════════════════════════════════════════════════════
     공개 API
     ════════════════════════════════════════════════════════════════ */
  let backend = LocalBackend;

  const Api = {
    get mode() { return backend.name; },

    /** 'local' | 'remote'. remote 로 바꾸면 이후 모든 트랜잭션이 서버로 나간다. */
    setMode(mode, baseUrl) {
      backend = (mode === 'remote') ? makeRemoteBackend(baseUrl || '/api/v1') : LocalBackend;
      return backend.name;
    },

    /** 서버 기준 현재 시각(ms). 대전권 회복 계산은 반드시 이걸 쓴다. */
    now() { return backend.now(); },
    syncClock() { return backend.syncClock ? backend.syncClock() : Promise.resolve(ok()); },

    loadProfile() { return backend.loadProfile(); },
    saveProfile(s) { return backend.saveProfile(s); },
    resetProfile() { return backend.resetProfile(); },

    spendPoints(a, r) { return guard('spend', () => backend.spendPoints(a, r)); },
    grantPoints(a, r) { return guard('grant', () => backend.grantPoints(a, r)); },
    consumeTicket() { return guard('ticket', () => backend.consumeTicket()); },
    grantTicket(n) { return guard('ticket', () => backend.grantTicket(n)); },
    drawGacha(c, useAd, adToken) { return guard('gacha', () => backend.drawGacha(c, useAd, adToken)); },
    purchase(sku, price) { return guard('purchase', () => backend.purchase(sku, price)); },
    claimAdReward(kind, adToken) { return guard('adreward', () => backend.claimAdReward(kind, adToken)); },
    claimDaily() { return guard('daily', () => backend.claimDaily()); },
    claimWeekly(index, adToken) { return guard('weekly', () => backend.claimWeekly(index, adToken)); },   // v167
    buyTicket() { return guard('ticketBuy', () => backend.buyTicket()); },                                // v169
    fetchLeaderboard(board, opts) { return guard('leaderboard', () => backend.fetchLeaderboard(board, opts)); },   // v169
    fetchMyTierRank(board) { return guard('tierRank', () => backend.fetchMyTierRank(board)); },                    // v170
    fetchUserDeck(uid) { return guard('userDeck', () => backend.fetchUserDeck(uid)); },                            // v170
    grantMatchReward(t, o, p) { return guard('matchreward', () => backend.grantMatchReward(t, o, p)); },
    fetchMail() { return guard('mail', () => backend.fetchMail()); },                        // v217
    claimMail(id) { return guard('mailclaim', () => backend.claimMail(id)); },               // v217
    claimSeason(id) { return guard('season', () => backend.claimSeason(id)); },              // v217
    findRankMatch() { return guard('rankmatch', () => backend.findRankMatch()); },           // v239
    fetchChallenger() { return guard('challenger', () => backend.fetchChallenger()); },      // v239
    claimTierReward() { return guard('tierreward', () => backend.claimTierReward()); },      // v239
  };

  global.CallupApi = Api;
  global.Api = Api;
})(window);

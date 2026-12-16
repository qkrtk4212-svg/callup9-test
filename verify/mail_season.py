#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mail_season.py — 우편함 + 시즌 미션 (v217)

[사용자 지시] "우편함은 운영진이 유저에게 메시지나 알림, 아이템 선물을 보낼 때 사용." /
              "미션에 시즌 보상 추가. 3개월 기준으로 둔 시즌에 이룰 만한 다양한 업적들을 미션으로 마련할 것."
[계약]
  S1 시즌 탭  — 미션 ≥16 개가 시즌 이름과 함께 화면에 그려진다
  S2 집계     — Season.onGame 3승 → '3연승' 3/3 · 버튼 '보상 수령' 활성 · 탭 점 켜짐
  S3 멱등 수령 — claimSeasonMission 을 두 번 불러도 포인트는 보상 1회분만 늘고, G.season.claimed 와 세이브에 남는다
  S4 시즌 교체 — G.season.id='S0' → Season.state() → 새 통계 + history 1개('S0')
  S5 가독성   — 시즌 줄 글자 ≥11px, 버튼 ≥44px (430/710 양쪽)
  M1 목록     — openMailbox 가 시드 3통을 그린다(고정 선물이 맨 위)
  M2 배지     — 로비 #lb-qk-mail-dot 텍스트 == Mailbox.badgeCount() (>0) 이고 실제로 보인다
  M3 멱등 수령 — 선물 1,000P + 대전권 3 이 정확히 한 번, 두 번째는 ALREADY_CLAIMED, 버튼은 '수령 완료'
  M4 삭제     — remove() 가 줄을 지우고 G.mail.deleted 와 세이브에 남는다 / 안 읽은 통은 지울 수 없다
  M5 진입     — 로비 퀵아이콘 lbQuick(btn,'mail') → #s-mail.on 600ms 안
  JS 오류 0
[음성 대조]  MAILSEASON_NEGCTRL=1 → Api.claimMail 이 수령 검사를 건너뛴다(M3 가 울어야 한다)
             MAILSEASON_NEGCTRL=2 → Season.state 가 시즌 교체 시 보관·초기화하지 않는다(S4 가 울어야 한다)
⚠ 시계는 시즌 S1 한가운데(2026-11-15 12:00 로컬)로 고정한다 — 달력이 시즌을 지나도 계약은 계속 검증된다.
사용: node tools/py.mjs verify/mail_season.py [port]     (port 기본 8971, 8971~8979 대역)
      MAILSEASON_SHOTS=<dir> 를 주면 화면 캡처를 저장한다.
"""
from __future__ import annotations
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
import os
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "verify"))
from _game_harness import serve                    # noqa: E402
from _chrome import find_chrome                    # noqa: E402
from _negctrl import Control                       # noqa: E402
from playwright.sync_api import sync_playwright    # noqa: E402

NEG = Control("MAILSEASON", {
    "1": "Api.claimMail 이 '이미 수령' 검사를 건너뛴다 — 두 번째 수령도 지급된다. M3 가 깨져야 한다",
    "2": "Season.state 가 시즌 id 가 바뀌어도 보관·초기화하지 않는다. S4 가 깨져야 한다",
})
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8971
VIEWS = [("phone", 430, 932), ("embed", 710, 800)]
SHOTS = os.environ.get("MAILSEASON_SHOTS") or ""
GIFT = "m-2026-10-open-gift"
SEEDS = ["콜업나인 오픈 기념 선물", "베타 시즌 안내", "운영진 인사"]
SAVE_KEY = "callupNine.save.v86"

ENTER = "()=>{try{TapGate.disable()}catch(e){} G._openingStarted=true; goScreen('lobby');}"
# 시계 고정 + 시즌/우편 상태 초기화(세이브가 남아 있어도 같은 출발점)
PIN = """()=>{const t=new Date(2026,10,15,12,0,0).getTime(); Api.now=()=>t;
  G.season=null; G.mail=null; return {active:Season.current().status, id:Season.current().id};}"""
NEG1 = """()=>{const o=Api.claimMail.bind(Api);
  Api.claimMail=(id)=>{const st=Mailbox.state(); st.claimed=st.claimed.filter(x=>x!==id); return o(id);};}"""
NEG2 = """()=>{Season.state=()=>{ if(!G.season||typeof G.season!=='object'){
    G.season={id:Season.current().id, startedAt:Api.now(), stats:seasonBlankStats(), claimed:[], history:[]}; }
  return G.season; };}"""

# 진입은 따로 — .scr.on 의 scrIn2(.30s) 가 scale(.996) 에서 시작하므로 같은 evaluate 안에서 재면
# 44px 버튼이 43.82px 로 읽힌다(2026-10-06 실측). 애니메이션이 끝난 뒤(≥400ms) S1 이 잰다.
S1_NAV = """()=>{ goScreen('mission');
  const b=document.querySelector('#s-mission .ms-seg button[data-ms-tab="season"]');
  if(!b) return {err:'no season tab button'};
  switchMissionTab('season', b); return {ok:true}; }"""
S1 = """()=>{ const b=document.querySelector('#s-mission .ms-seg button[data-ms-tab="season"]');
  if(!b) return {err:'no season tab button'};
  const rows=[...document.querySelectorAll('#ms-body .ms-season .ms-srow')];
  const h=document.querySelector('#ms-body .ms-season .ms-head h4');
  const els=rows.flatMap(r=>[...r.querySelectorAll('*')]).filter(e=>e.getBoundingClientRect().height>0 && e.textContent.trim());
  const fonts=els.map(e=>parseFloat(getComputedStyle(e).fontSize));
  const btns=rows.map(r=>r.querySelector('.ms-btn')).filter(Boolean);
  const body=document.getElementById('ms-body');
  return {n:rows.length, head:h?h.textContent:null, name:Season.current().name, tabOn:b.classList.contains('on'),
    visible: rows.length ? rows[0].getBoundingClientRect().height>0 : false,
    minFont: fonts.length ? Math.min(...fonts) : null,
    minBtnH: btns.length ? Math.min(...btns.map(x=>x.getBoundingClientRect().height)) : null,
    overflowX: body ? (body.scrollWidth > body.clientWidth+1) : null,
    cats: [...document.querySelectorAll('#ms-body .ms-season .ms-cat')].map(e=>e.textContent)}; }"""

S2 = """()=>{ Season.state();
  const g={box:{player:{batters:[{hr:1,h:2,sb:1,r:1}],pitchers:[{so:3}],h:2}},score1:3,score2:1};
  for(let i=0;i<3;i++) Season.onGame(g,true,false);
  renderMissionScreen();
  const m=Season.missionById('s_streak3'); const p=Season.progress(m);
  const row=document.querySelector('#ms-body .ms-srow[data-sm="s_streak3"]'); const btn=row&&row.querySelector('.ms-btn');
  const dot=document.querySelector('#s-mission .ms-seg button[data-ms-tab="season"] .ms-dot');
  const st=G.season.stats;
  return {cur:p.cur,target:p.target,done:p.done,claimed:p.claimed,
    cnt:row?row.querySelector('.ms-scnt').textContent.trim():null,
    rowOn: row? row.classList.contains('on') : null,
    btnOn: btn? (!btn.disabled && btn.textContent.trim()==='보상 수령') : false,
    dot: dot? !dot.hidden : null,
    games:st.games, wins:st.wins, hr:st.hr, so:st.so, hits:st.hits, sb:st.sb, streakBest:st.streakBest}; }"""

S3 = """async ()=>{ const before=G.player.points;
  const r1=await claimSeasonMission('s_streak3');
  const modal=!!document.getElementById('reward-modal');
  try{ closeRewardModal(); }catch(e){}
  const r2=await claimSeasonMission('s_streak3');
  document.querySelectorAll('.gdlg-wrap').forEach(e=>e.remove());
  try{ closeRewardModal(); }catch(e){}
  const row=document.querySelector('#ms-body .ms-srow[data-sm="s_streak3"]'); const btn=row&&row.querySelector('.ms-btn');
  let saved=null; try{ saved=JSON.parse(localStorage.getItem('%s')); }catch(e){}
  return {delta:G.player.points-before, reward:Season.missionById('s_streak3').reward.points,
    r1ok:!!(r1&&r1.ok), r2code:r2?r2.code:null, modal,
    btnTxt:btn?btn.textContent.trim():null, btnDis:btn?btn.disabled:null,
    rowClaimed: row? row.classList.contains('claimed') : null,
    inClaimed:G.season.claimed.includes('s_streak3'),
    savedClaimed: !!(saved&&saved.season&&Array.isArray(saved.season.claimed)&&saved.season.claimed.includes('s_streak3'))}; }""" % SAVE_KEY

S4 = """()=>{ const cur=Season.current().id; G.season.id='S0'; const s=Season.state();
  renderMissionScreen();
  const head=document.querySelector('#ms-body .ms-season .ms-head span');
  return {id:s.id, cur, games:s.stats.games, claimedN:s.claimed.length, hist:s.history.length,
    h0:s.history[0]&&s.history[0].id, h0games:s.history[0]&&s.history[0].stats.games,
    h0claimed:!!(s.history[0]&&s.history[0].claimed.includes('s_streak3')),
    headCnt: head?head.textContent.trim():null}; }"""

M2 = """()=>{ const d=document.getElementById('lb-qk-mail-dot'); const n=Mailbox.badgeCount();
  const r=d?d.getBoundingClientRect():null;
  return {exists:!!d, hidden:d?d.hidden:null, txt:d?d.textContent.trim():null, n,
    shown: r? (r.width>0 && r.height>0) : false, lobbyOn: document.getElementById('s-lobby').classList.contains('on')}; }"""

M1 = """()=>{ const rows=[...document.querySelectorAll('#ml-wrap .ml-row')];
  const wrap=document.getElementById('ml-wrap');
  const els=rows.flatMap(r=>[...r.querySelectorAll('*')]).filter(e=>e.getBoundingClientRect().height>0 && e.textContent.trim());
  const fonts=els.map(e=>parseFloat(getComputedStyle(e).fontSize));
  return {n:rows.length, titles:rows.map(r=>r.querySelector('.ml-title').textContent.replace('📌','').trim()),
    on:document.getElementById('s-mail').classList.contains('on'),
    count:(document.getElementById('ml-count')||{textContent:null}).textContent,
    first:rows[0]&&rows[0].dataset.mail,
    unreadDots: rows.filter(r=>!r.querySelector('.ml-dot').hidden).length,
    minMainH: rows.length ? Math.min(...rows.map(r=>r.querySelector('.ml-main').getBoundingClientRect().height)) : null,
    minFont: fonts.length ? Math.min(...fonts) : null,
    overflowX: wrap ? (wrap.scrollWidth > wrap.clientWidth+1) : null}; }"""

M3 = """async ()=>{ const id='%s'; const p0=G.player.points, t0=G.player.tickets;
  Mailbox.open(id);
  const r1=await Mailbox.claim(id);
  const modal=!!document.getElementById('reward-modal');
  try{ closeRewardModal(); }catch(e){}
  const r2=await Mailbox.claim(id);
  document.querySelectorAll('.gdlg-wrap').forEach(e=>e.remove());
  try{ closeRewardModal(); }catch(e){}
  const row=document.querySelector('#ml-wrap .ml-row[data-mail="'+id+'"]'); const btn=row&&row.querySelector('.ml-claim');
  const del=row&&row.querySelector('.ml-del');
  return {dp:G.player.points-p0, dt:G.player.tickets-t0, r1ok:!!(r1&&r1.ok), r2code:r2?r2.code:null, modal,
    btnTxt:btn?btn.textContent.trim():null, btnDis:btn?btn.disabled:null, delOn: del? !del.disabled : null,
    claimed:G.mail.claimed.includes(id), read:G.mail.read.includes(id),
    bodyOpen: row? !row.querySelector('.ml-body').hidden : null, badge:Mailbox.badgeCount()}; }""" % GIFT

M4 = """()=>{ const id='%s';
  const refused = Mailbox.remove('m-2026-10-hello');            // 안 읽은 통 — 거절돼야 한다
  const stillThere = !!document.querySelector('#ml-wrap .ml-row[data-mail="m-2026-10-hello"]');
  const ok=Mailbox.remove(id);
  const row=document.querySelector('#ml-wrap .ml-row[data-mail="'+id+'"]');
  let saved=null; try{ saved=JSON.parse(localStorage.getItem('%s')); }catch(e){}
  return {ok, gone:!row, n:document.querySelectorAll('#ml-wrap .ml-row').length, del:G.mail.deleted.includes(id),
    saved: !!(saved&&saved.mail&&Array.isArray(saved.mail.deleted)&&saved.mail.deleted.includes(id)),
    listed: Mailbox.list().some(x=>x.id===id), refused, stillThere,
    count:(document.getElementById('ml-count')||{textContent:null}).textContent}; }""" % (GIFT, SAVE_KEY)

M5_CLICK = """()=>{ const b=document.querySelector('#s-lobby .lb-qk[data-go="mail"]'); if(!b) return 'nobtn';
  lbQuick(b,'mail'); return 'ok'; }"""
M5_ON = "()=>document.getElementById('s-mail').classList.contains('on')"


def main():
    fails, notes = [], []
    def ck(name, good, detail=""):
        (notes if good else fails).append(name + ("" if good else f" — {detail}"))
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
    if NEG.is_("1"): NEG.expects("M3")
    if NEG.is_("2"): NEG.expects("S4")
    srv = serve(str(ROOT), PORT)
    samples = 0
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(executable_path=find_chrome(), args=["--no-sandbox", "--disable-gpu"])
            for vname, vw, vh in VIEWS:
                ctx = br.new_context(viewport={"width": vw, "height": vh})
                pg = ctx.new_page(); errs = []
                pg.on("pageerror", lambda e: errs.append(str(e)))
                pg.goto(f"http://127.0.0.1:{PORT}/game.html", wait_until="load"); pg.wait_for_timeout(2200)
                pg.evaluate(ENTER); pg.wait_for_timeout(500)
                pin = pg.evaluate(PIN)
                if pin.get("active") != "active":
                    ck(f"[{vname}] 전제 — 고정 시계에서 시즌이 진행 중", False, str(pin)); ctx.close(); continue
                if NEG.is_("1"): pg.evaluate(NEG1)
                if NEG.is_("2"): pg.evaluate(NEG2)
                samples += 1

                # ── 시즌 ──
                nav = pg.evaluate(S1_NAV); pg.wait_for_timeout(450)
                s1 = pg.evaluate(S1) if nav.get("ok") else nav
                ck(f"[{vname}] S1 시즌 탭에 미션 ≥16 + 시즌 이름",
                   s1.get("n", 0) >= 16 and s1.get("head") and s1["name"] in s1["head"] and s1.get("tabOn") and s1.get("visible"),
                   f"n={s1.get('n')} head={s1.get('head')} name={s1.get('name')} tabOn={s1.get('tabOn')} visible={s1.get('visible')} {s1.get('err','')}")
                ck(f"[{vname}] S5 시즌 줄 글자 ≥11px · 버튼 ≥44px · 가로 넘침 없음",
                   s1.get("minFont") is not None and s1["minFont"] >= 11 and s1.get("minBtnH") is not None and s1["minBtnH"] >= 44 and s1.get("overflowX") is False,
                   f"minFont={s1.get('minFont')} minBtnH={s1.get('minBtnH')} overflowX={s1.get('overflowX')}")
                if SHOTS: pg.screenshot(path=os.path.join(SHOTS, f"season-{vname}.png"), full_page=True)

                s2 = pg.evaluate(S2); pg.wait_for_timeout(100)
                ck(f"[{vname}] S2 Season.onGame 3승 → 3연승 3/3 · 수령 가능",
                   s2["cur"] == 3 and s2["target"] == 3 and s2["done"] and not s2["claimed"] and s2["cnt"] == "3 / 3"
                   and s2["btnOn"] and s2["dot"] is True and s2["rowOn"]
                   and s2["games"] == 3 and s2["wins"] == 3 and s2["streakBest"] == 3 and s2["hr"] == 3 and s2["so"] == 9 and s2["hits"] == 6 and s2["sb"] == 3,
                   str(s2))

                s3 = pg.evaluate(S3)
                ck(f"[{vname}] S3 claimSeasonMission 두 번 → 포인트는 한 번만(+{s3['reward']}) · claimed 에 남고 세이브됨",
                   s3["delta"] == s3["reward"] and s3["r1ok"] and s3["r2code"] == "ALREADY_CLAIMED" and s3["modal"]
                   and s3["btnTxt"] == "수령 완료" and s3["btnDis"] is True and s3["rowClaimed"] and s3["inClaimed"] and s3["savedClaimed"],
                   str(s3))

                s4 = pg.evaluate(S4)
                ck(f"[{vname}] S4 시즌 교체(S0→{s4['cur']}) → 새 통계 + history 1개",
                   s4["id"] == s4["cur"] and s4["games"] == 0 and s4["claimedN"] == 0 and s4["hist"] == 1
                   and s4["h0"] == "S0" and s4["h0games"] == 3 and s4["h0claimed"] and s4["headCnt"] == f"0 / {s1.get('n')}",
                   str(s4))

                # ── 우편함 ──
                pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(400)
                m2 = pg.evaluate(M2)
                ck(f"[{vname}] M2 로비 배지 == Mailbox.badgeCount() (>0) 이고 보인다",
                   m2["exists"] and m2["lobbyOn"] and m2["n"] > 0 and m2["hidden"] is False and m2["txt"] == str(m2["n"]) and m2["shown"],
                   str(m2))

                pg.evaluate("()=>goScreen('mail')"); pg.wait_for_timeout(400)
                m1 = pg.evaluate(M1)
                ck(f"[{vname}] M1 openMailbox 가 시드 3통을 그린다(고정 선물 맨 위)",
                   m1["on"] and m1["n"] == 3 and all(t in m1["titles"] for t in SEEDS) and m1["first"] == GIFT
                   and m1["unreadDots"] == 3 and (m1["count"] or "").startswith("전체 3"),
                   str(m1))
                ck(f"[{vname}] M6 우편 줄 글자 ≥11px · 머리줄 ≥44px · 가로 넘침 없음",
                   m1.get("minFont") is not None and m1["minFont"] >= 11 and m1.get("minMainH") is not None and m1["minMainH"] >= 44 and m1.get("overflowX") is False,
                   f"minFont={m1.get('minFont')} minMainH={m1.get('minMainH')} overflowX={m1.get('overflowX')}")
                if SHOTS: pg.screenshot(path=os.path.join(SHOTS, f"mail-{vname}.png"), full_page=True)

                m3 = pg.evaluate(M3)
                ck(f"[{vname}] M3 선물 수령 1,000P + 대전권 3 이 정확히 한 번(두 번째 ALREADY_CLAIMED)",
                   m3["dp"] == 1000 and m3["dt"] == 3 and m3["r1ok"] and m3["r2code"] == "ALREADY_CLAIMED" and m3["modal"]
                   and m3["btnTxt"] == "수령 완료" and m3["btnDis"] is True and m3["delOn"] is True
                   and m3["claimed"] and m3["read"] and m3["bodyOpen"] and m3["badge"] == 2,
                   str(m3))
                if SHOTS: pg.screenshot(path=os.path.join(SHOTS, f"mail-open-{vname}.png"), full_page=True)

                m4 = pg.evaluate(M4)
                ck(f"[{vname}] M4 remove() 가 줄을 지우고 G.mail.deleted 와 세이브에 남는다 (안 읽은 통은 거절)",
                   m4["ok"] and m4["gone"] and m4["n"] == 2 and m4["del"] and m4["saved"] and not m4["listed"]
                   and m4["refused"] is False and m4["stillThere"] and (m4["count"] or "").startswith("전체 2"),
                   str(m4))

                pg.evaluate("()=>goScreen('lobby')"); pg.wait_for_timeout(400)
                r = pg.evaluate(M5_CLICK)
                elapsed, landed = 0, False
                while elapsed <= 600:
                    if pg.evaluate(M5_ON): landed = True; break
                    pg.wait_for_timeout(50); elapsed += 50
                ck(f"[{vname}] M5 lbQuick(btn,'mail') → #s-mail.on 600ms 안", r == "ok" and landed, f"click={r} landed={landed} after≈{elapsed}ms")

                ck(f"[{vname}] JS 오류 0", not errs, str(errs[:2]))
                ctx.close()
            br.close()
    finally:
        srv.shutdown()
    print("\n".join("  ✅ " + n for n in notes))
    if fails: print("\n".join("  ❌ " + f for f in fails))
    if NEG.on:
        raise SystemExit(NEG.verdict([f.split(" — ")[0] for f in fails]))
    if samples == 0:
        print("\n═══ 표본 0 — 검사를 하나도 수행하지 못했다(통과 아님) ═══"); return 1
    if fails:
        print(f"\n═══ 통과 {len(notes)} / 실패 {len(fails)} ═══"); return 1
    print(f"\n═══ 전부 통과 ({len(notes)}항목) ═══"); return 0


if __name__ == "__main__":
    sys.exit(main())

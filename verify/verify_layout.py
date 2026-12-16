# v227 [감사] Windows 콘솔·게이트 로그는 cp949 라 이 검증기의 한글 출력이 전부 깨졌다
#   (gate226b.log: '���� m360 ����  ���� 0��' — 어느 화면·어느 결함인지 읽을 수 없었다).
#   다른 검증기들(v201 _game_harness, v214 옛 검증기들)과 같은 조치를 넣는다.
import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

import os
"""verify_layout.py — 뷰포트별 UI 정합성 상시 검증 (v134)

전 화면을 여러 뷰포트에서 열어 레이아웃 결함을 자동으로 잡아낸다.
v132 에서 설정 버튼을 헤더 그리드에 잘못 넣어 리소스 칩이 다음 행으로 밀려난 사고가
육안으로만 발견됐다. 같은 종류의 사고를 코드로 막기 위한 회귀 장치다.

검사 항목
  1) 문서 가로 스크롤 발생 (docOverflow > 0)
  2) 자식이 부모 박스를 벗어남 (가로 스크롤 컨테이너는 제외)
  3) 텍스트 잘림 (scrollWidth > clientWidth + 1)
  4) 같은 행에 놓인 버튼들의 높이 불일치 / 중심선 어긋남
  5) 그리드 컨테이너에서 예상 행 수를 초과 (헤더처럼 열 수가 고정된 곳)
  6) 터치 타깃 최소 크기 미달 (28px 미만)

사용:  python3 verify/verify_layout.py [--json]
"""
import asyncio, json, sys
from playwright.async_api import async_playwright
from local_server import serve_directory

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 9201
CHROME = (__import__("os").environ.get("CHROME_BIN") or __import__("shutil").which("chromium") or __import__("shutil").which("google-chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or __import__("shutil").which("chrome") or (__import__("os").path.isfile(r"C:/Program Files/Google/Chrome/Application/chrome.exe") and r"C:/Program Files/Google/Chrome/Application/chrome.exe") or (__import__("os").path.isfile("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") and "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome") or "/opt/pw-browsers/chromium-1194/chrome-linux/chrome")
VIEWPORTS = [(360,780,'m360'), (390,844,'m390'), (412,915,'m412'),
             (540,1155,'m540'), (768,1024,'t768'), (1280,900,'pc1280')]
SCREENS = [
    ('lobby',   'goScreen("lobby")'),
    ('gacha',   'goScreen("gacha")'),
    ('deck',    'goScreen("deck")'),
    ('col',     'goScreen("col")'),
    ('shop',    'goScreen("shop")'),
    ('records', 'goScreen("records")'),
    ('result',  'goScreen("result")'),
    # v145: 경기 화면은 그동안 검사 사각지대였다.
    #   HUD·중계 자막·컨트롤바에 최장 카드명(9자)이 들어가면 넘칠 수 있다.
    ('game',    'goScreen("game"); try{showGameHud(true);}catch(e){}'),
]


AUDIT = r"""(screenId)=>{
  const scr = document.getElementById('s'+'-'+screenId);
  if(!scr || !scr.classList.contains('on')) return {skipped:true};
  const out = [];
  const vis = el => { const r=el.getBoundingClientRect();
    return r.width>0 && r.height>0 && getComputedStyle(el).visibility!=='hidden'; };
  const scrollable = el => { const cs=getComputedStyle(el);
    return /auto|scroll/.test(cs.overflowX+cs.overflowY); };

  // 1) 문서 가로 스크롤
  const docOvf = document.documentElement.scrollWidth - document.documentElement.clientWidth;
  if(docOvf > 1) out.push({t:'문서 가로 넘침', v:docOvf});

  // 2) 자식이 부모를 벗어남
  scr.querySelectorAll('*').forEach(el=>{
    if(!vis(el)) return;
    const p = el.parentElement; if(!p || p===scr) return;
    if(scrollable(p)) return;                       // 스크롤 컨테이너는 정상
    const cs = getComputedStyle(el);
    if(cs.position==='absolute'||cs.position==='fixed') return;
    const r=el.getBoundingClientRect(), pr=p.getBoundingClientRect();
    if(pr.width<1||pr.height<1) return;
    const dx = Math.max(pr.left - r.left, r.right - pr.right);
    if(dx > 2) out.push({t:'부모 밖으로 넘침', el:(el.className||el.tagName).toString().slice(0,30), v:Math.round(dx)});
  });

  // 3) 텍스트 잘림
  scr.querySelectorAll('button,span,b,small,div').forEach(el=>{
    if(!vis(el)) return;
    if(el.children.length) return;                  // 잎 노드만
    const cs = getComputedStyle(el);
    if(cs.overflow==='hidden' && cs.textOverflow==='ellipsis') return;   // 말줄임은 의도된 것
    if(scrollable(el)) return;
    const ovf = el.scrollWidth - el.clientWidth;
    if(ovf > 1 && (el.textContent||'').trim())
      out.push({t:'텍스트 잘림', el:(el.className||el.tagName).toString().slice(0,26),
                txt:(el.textContent||'').trim().slice(0,10), v:ovf});
  });

  // 4) 같은 행 버튼 높이·중심선
  const rows = scr.querySelectorAll('.col-tabs,.box-tabs,.post-box-tabs,.gctrl-l,.gctrl-r,.lb-res,.deck-selector-scroll');
  rows.forEach(row=>{
    const kids=[...row.children].filter(vis);
    if(kids.length<2) return;
    const rs=kids.map(k=>k.getBoundingClientRect());
    const ys=[...new Set(rs.map(r=>Math.round(r.top)))];
    if(ys.length>1){                                 // 여러 행이면 행 내부끼리만 비교
      ys.forEach(y=>{
        const same=rs.filter(r=>Math.abs(r.top-y)<2);
        if(same.length<2) return;
        const hs=same.map(r=>+r.height.toFixed(1));
        const d=Math.max(...hs)-Math.min(...hs);
        if(d>1) out.push({t:'같은 행 높이 불일치', el:(row.className||'').toString().slice(0,26), v:+d.toFixed(1)});
      });
    } else {
      const hs=rs.map(r=>+r.height.toFixed(1));
      const d=Math.max(...hs)-Math.min(...hs);
      if(d>1) out.push({t:'같은 행 높이 불일치', el:(row.className||'').toString().slice(0,26), v:+d.toFixed(1)});
      const cy=rs.map(r=>r.top+r.height/2);
      const dc=Math.max(...cy)-Math.min(...cy);
      if(dc>1) out.push({t:'중심선 어긋남', el:(row.className||'').toString().slice(0,26), v:+dc.toFixed(1)});
    }
  });

  // 5) 고정 열 그리드에서 행 넘침 (헤더처럼 1행이어야 하는 곳)
  //   그리드 열은 높이가 달라 top 이 제각각이므로 '세로로 겹치는가'로 판정해야 한다.
  //   (top 비교로 하면 정상 레이아웃도 여러 행으로 오탐한다)
  const oneRow = scr.querySelectorAll('.lb-top');
  oneRow.forEach(g=>{
    const rs=[...g.children].filter(vis).map(k=>k.getBoundingClientRect());
    if(rs.length<2) return;
    const bands=[];
    rs.forEach(r=>{
      const hit=bands.find(b=> r.top < b.bottom-2 && r.bottom > b.top+2);
      if(hit){ hit.top=Math.min(hit.top,r.top); hit.bottom=Math.max(hit.bottom,r.bottom); }
      else bands.push({top:r.top, bottom:r.bottom});
    });
    if(bands.length>1) out.push({t:'헤더가 여러 행으로 깨짐', el:(g.className||'').toString().slice(0,20), v:bands.length});
  });

  // 6) 터치 타깃
  scr.querySelectorAll('button,[onclick]').forEach(el=>{
    if(!vis(el)) return;
    const r=el.getBoundingClientRect();
    if(r.height < 28 && r.width < 28)
      out.push({t:'터치 타깃 과소', el:(el.className||el.tagName).toString().slice(0,26),
                v:Math.round(r.width)+'x'+Math.round(r.height)});
  });
  return {issues:out};
}"""

# v227 [감사] 예전 WORST 는 최장 카드명을 hud-bat·hud-pit·hud-bn·hud-pn 에 넣었다. 이 id 들은 v226 의
#   game.html·src·styles 어디에도 없다 — put() 이 조용히 아무것도 안 해 HUD 이름 칸에는 최악 조건이
#   한 번도 들어가지 않았다(감사는 통과로 찍혔다). 지금 HUD 의 이름 칸은 둘이다:
#     hud-n1  유저 닉네임   (src/05-playback.js updateHudNames(G.player.name, …))
#     hud-n2  상대 이름     (같은 곳, 'AI 상대')
#   둘 다 .hud-tn(styles/02-main.css: max-width 62px · 말줄임)이다. 여기에 팀명·카드명 중 더 긴 것을 넣는다.
#   점수(hud-r1/r2)·이닝(hud-inn)은 이름 칸이 아니라 예전 WORST 의 대상이 아니었다 — 범위를 넓히지 않는다.
#   같은 일이 다시 조용히 지나가지 않도록, 채울 대상이 없으면 'WORST 대상 없음' 결함으로 센다.
WORST = """()=>{
  const long = ALL_CARDS.map(c=>c.name).sort((a,b)=>b.length-a.length)[0] || '장바구니 알리바이';
  const team = TEAMS.map(t=>t.name).sort((a,b)=>b.length-a.length)[0] || '';
  const miss = [];
  const put=(id,v)=>{ const e=document.getElementById(id); if(e) e.textContent=v; else miss.push('#'+id); };
  const hudName = (long.length >= team.length) ? long : team;
  put('hud-n1', hudName);
  put('hud-n2', team || hudName);
  if(!document.querySelector('#s-game .hud-tn')) miss.push('#s-game .hud-tn');
  const gi=document.getElementById('game-info');
  if(gi) gi.textContent = long + ' 타석 — ' + team + ' 공격'; else miss.push('#game-info');
  const cw=document.querySelector('#s-game .cw');
  if(cw) cw.innerHTML = '<div>⚾ '+long+' vs '+long+' — '+team+' 선취점!</div>'.repeat(3);
  else miss.push('#s-game .cw');
  return {missing: miss};
}"""

async def main():
    as_json = '--json' in sys.argv
    results = {}
    with serve_directory(ROOT) as base_url:
      async with async_playwright() as pw:
          br = await pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox','--allow-file-access-from-files'])
          # v146: 앱을 뷰포트마다 다시 부팅하지 않고 한 페이지에서 viewport만 바꿔 검사한다.
          # HTTP 개발 빌드를 사용해 병합본 base64 파싱 비용이 결과를 왜곡하지 않게 한다.
          pg = await br.new_page(viewport={'width': VIEWPORTS[0][0], 'height': VIEWPORTS[0][1]})
          errs = []
          pg.on('pageerror', lambda e: errs.append(str(e)))
          await pg.goto(base_url+"/game.html", wait_until="load", timeout=90000)
          await pg.wait_for_timeout(1300)
          await pg.evaluate("()=>{localStorage.clear();}")
          await pg.reload(wait_until='domcontentloaded', timeout=120000)
          await pg.wait_for_timeout(1100)
          await pg.evaluate("startGame()")
          await pg.wait_for_timeout(1300)
          await pg.evaluate("""()=>{ G.player.points=999999;
            G.collection=ALL_CARDS.map(c=>({cardId:c.id,count:1})); }""")

          for w, h, lab in VIEWPORTS:
              await pg.set_viewport_size({'width': w, 'height': h})
              await pg.wait_for_timeout(180)
              per = {}
              err_start = len(errs)
              for sid, nav in SCREENS:
                  try: await pg.evaluate(f"()=>{{{nav};}}")
                  except Exception: pass
                  await pg.wait_for_timeout(260)
                  worst_issue = None
                  if sid == 'game':
                      #  v227 [감사] 예전엔 WORST 의 예외도 삼켰다(except: pass) — 최악 조건이 안 들어가도 감사는 통과였다.
                      try:
                          wr = await pg.evaluate(WORST); await pg.wait_for_timeout(180)
                          miss = (wr or {}).get('missing') or []
                      except Exception as e:
                          miss = ['WORST 실행 실패: ' + str(e)[:60]]
                      if miss:
                          worst_issue = {'t': 'WORST 대상 없음', 'el': ','.join(miss)[:26], 'v': len(miss)}
                  r = await pg.evaluate(AUDIT, sid)
                  #  v227 [감사] 화면이 켜지지 않아 {skipped:true} 가 오면 결함 0 으로 조용히 셌다 —
                  #    표본 0 은 통과가 아니다. 결함으로 세지는 않되(옛 동작 유지) 화면 이름을 SKIP 으로 남긴다.
                  if not r or r.get('skipped'):
                      per.setdefault('_skipped', []).append(sid)
                  elif r.get('issues'):
                      per[sid] = r['issues']
                  if worst_issue:
                      per.setdefault(sid, []).append(worst_issue)
              if len(errs) > err_start:
                  per['_pageErrors'] = errs[err_start:err_start+3]
              results[lab] = per
          await pg.close()
          await br.close()

    if as_json:
        print(json.dumps(results, ensure_ascii=False, indent=1)); return
    total = 0; skipped_total = 0
    for lab, per in results.items():
        n = sum(len(v) for k, v in per.items() if not k.startswith('_'))
        total += n
        sk = per.get('_skipped', [])
        skipped_total += len(sk)
        #  v227 [감사] 실제로 감사한 화면 수를 찍는다 — 48(6뷰×8화면) 중 몇 개가 돌았는지 로그로 보이게.
        head = f"── {lab} ──  감사 {len(SCREENS)-len(sk)}/{len(SCREENS)}화면 · 결함 {n}건"
        print(head)
        for sid, issues in per.items():
            if sid == '_skipped':
                print(f"   ⏭ SKIP  화면 미표시(표본 0): {', '.join(issues)}"); continue
            if sid.startswith('_'):
                print(f"   [페이지 에러] {issues}"); continue
            for it in issues:
                print(f"   {sid:<8} {it['t']:<16} {it.get('el','')[:26]:<28} {it.get('txt','')}{it['v']}")
    print(f"\n총 결함 {total}건" + (f" · SKIP {skipped_total}화면" if skipped_total else ""))
    sys.exit(1 if total else 0)

try:
    asyncio.run(asyncio.wait_for(main(), timeout=180))
except asyncio.TimeoutError:
    print(json.dumps({
        "error": "verify_layout timeout",
        "timeoutSeconds": 180,
        "hint": "Check Chromium availability and merged-build load time."
    }, ensure_ascii=False, indent=1))
    raise SystemExit(124)

# v266 A급 연출 이식 — 원본 파일을 읽어 허용된 치환만 적용해 src/06-v266-major-fx.js 를 만든다(한 번만 쓰는 생성기).
import pathlib, sys
MG = pathlib.Path(r'C:/CALLUP9/work/mg')
art = (MG/'pace/art.js').read_text(encoding='utf-8')
stadium = (MG/'size/stadium.js').read_text(encoding='utf-8')
icons = (MG/'major/icons.js').read_text(encoding='utf-8')
glue_head = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')
glue_tail = pathlib.Path(sys.argv[2]).read_text(encoding='utf-8')
out = pathlib.Path(sys.argv[3])

def rep(s, a, b, n=1):
    c = s.count(a)
    assert c == n, (a, c)
    return s.replace(a, b)

# ① 고정 점수 → 실제 점수(L). 프로토타입의 +1(앞선 동점 득점 연출)은 뺀다.
stadium = rep(stadium,
  "       const [,b,r,d]=games[key];\n       const before=key==='reverse'?b+1:b;\n       roll(-33,before,b+d,.148,'#5eeaff');digit(33,r,'#ff6858');",
  "       roll(-33,L.before,L.after,.148,L.batTint);digit(33,L.opp,L.oppTint);")
# ② 두 자리 점수: 같은 칸(40×50) 안에 두 숫자를 0.6배 폭으로 나란히 그린다(원본 표는 0~9 뿐).
stadium = rep(stadium,
  "  function digit(x,n,tint){\n    const lit=[63,6,91,79,102,109,125,7,127,111][n];\n    c.save();c.translate(x,0);",
  "  function digit(x,n,tint){\n    n=Math.max(0,Math.min(99,n|0));\n    if(n>9){c.save();c.translate(x,0);c.scale(.6,1);digit(-17,Math.floor(n/10),tint);digit(17,n%10,tint);c.restore();return}\n    const lit=[63,6,91,79,102,109,125,7,127,111][n];\n    c.save();c.translate(x,0);")
art = rep(art, "/*STADIUM*/", stadium)
# ③ 고정 얼굴 → 실제 선수 얼굴(L.face). 얼굴이 아직 없으면 그 두 그림만 건너뛴다.
art = rep(art, "const face=sprites[p.portrait],e=out(t,.012,.239);", "const face=L.face,e=out(t,.012,.239);")
#    v266 고침: 그리기는 faceImg(head.js) — 카드 포트레이트는 원본과 같은 drawImage, 큰 원화는 늘이지 않고 같은 구도로 잘라 그린다.
art = rep(art, "c.drawImage(face,-245+84*t,-349,768,896);c.restore();", "if(face)faceImg(c,face,-245+84*t,-349,768,896);c.restore();")
art = rep(art, "   c.imageSmoothingEnabled=false;\n   c.drawImage(face,-271,p.portrait==='b124'?-228:-253,440,492);c.restore();",
               "   c.imageSmoothingEnabled=!!L.smooth;\n   if(face)faceImg(c,face,-271,L.faceId==='b124'?-228:-253,440,492);c.restore();")
# ④ 글꼴: 'Slug' = BlackHanSans = 게임의 CallupDisplay
art = rep(art, "ctx.font='144px Slug';", "ctx.font=FONT144;")
art = rep(art, "c.font=/[가-힣]/.test(text)?(h+'px Slug'):('italic 1000 '+h+'px Arial, sans-serif');",
               "c.font=/[가-힣]/.test(text)?(h+'px '+FONT):('italic 1000 '+h+'px Arial, sans-serif');")
assert 'Slug' not in art and 'sprites' not in art and 'games' not in art, 'leftover'
# ⑤ 글자 캐시를 비울 수 있게(글꼴이 늦게 도착했을 때) 돌려준다
art = rep(art, " return {draw,presets};\n})();", " return {draw,presets,glyph,glyphs};\n})();")
body = glue_head + "\n// ── work/mg/major/icons.js (원본 그대로) ──\n" + icons.strip() + "\n\n// ── work/mg/pace/art.js + work/mg/size/stadium.js (원본 그대로 · 위 ①~⑤만 바꿈) ──\n" + art.strip() + "\n\n" + glue_tail
out.write_text(body, encoding='utf-8', newline='\n')
print('wrote', out, len(body))

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
inject_opening.py — opening.html 을 game.html 의 iframe srcdoc 으로 주입.

srcdoc 은 HTML 속성이므로 &, <, >, " 를 엔티티로 이스케이프한다.
assets/asset_NN.ext 문자열은 이스케이프 대상 문자가 없어 그대로 남으므로
merge.py 의 data URI 치환이 srcdoc 안에서도 동일하게 동작한다.
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(ROOT, "game.html")
OPEN = os.path.join(ROOT, "opening.html")

doc = open(OPEN, encoding="utf-8").read()
game = open(GAME, encoding="utf-8").read()

esc = html.escape(doc, quote=True)

pat = re.compile(r'(<iframe class="opening-frame"[^>]*?srcdoc=")(.*?)("\s*>)', re.S)
m = pat.search(game)
if not m:
    sys.exit("iframe srcdoc 을 찾지 못했습니다.")

before_len = len(m.group(2))
game2 = game[:m.start(2)] + esc + game[m.end(2):]

# 검증: 태그 구조가 깨지지 않았는지
assert game2.count('<iframe class="opening-frame"') == 1
assert game2.count("</iframe>") == game.count("</iframe>")

open(GAME, "w", encoding="utf-8").write(game2)
print(f"srcdoc 교체: {before_len} → {len(esc)} bytes")

# srcdoc 안에 남은 원본 asset 참조 확인 (merge.py 가 치환할 대상)
refs = sorted(set(re.findall(r"assets/asset_[\w.]+", esc)))
print("srcdoc 내 asset 참조:", len(refs), "종")
for r in refs:
    if not os.path.exists(os.path.join(ROOT, r)):
        sys.exit(f"에셋 없음: {r}")
print("에셋 존재 확인 완료")

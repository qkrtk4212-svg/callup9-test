# CSS 선택자 인덱스 (styles/)

`game.html` 의 `<style>` 블록 10개를 파일로 분리했다.
**파일 이름 앞 번호가 곧 캐스케이드 순서다.** 스타일이 안 먹으면 **가장 뒤 파일의 정의**를 본다.

- 선택자 **1381종** · 2회 이상 **205종** · 3회 이상 **48종** · `!important` **530개**

## 파일 구성

> 이 인덱스의 원본 분리 표는 v144 시점의 10개 기본 CSS를 기록한다. 이후 버전 오버라이드가 추가됐다.
> **현재 최종 캐스케이드는 `styles/22-character-camera.css`까지이며, 같은 선택자가 겹치면 이 파일이 최종 우선한다.** `21-v196.css`까지는 v196의 기존 계약이고, 22번 파일은 v197의 캐릭터·카메라 통합 레이아웃을 담당한다.


| 파일 | 원본 | 크기 |
|---|---|---|
| `01-base.css` | 첫 <style> | 2,097자 |
| `02-main.css` | 두 번째 <style> | 103,189자 |
| `03-v76-overrides.css` | &lt;style id="v76-overrides"&gt; | 4,451자 |
| `04-v76-reward-position-fix.css` | &lt;style id="v76-reward-position-fix"&gt; | 1,372자 |
| `05-v76-reward-order-fix.css` | &lt;style id="v76-reward-order-fix"&gt; | 4,720자 |
| `06-v78-overrides.css` | &lt;style id="v78-overrides"&gt; | 14,174자 |
| `07-v80-deck-icon-fix.css` | &lt;style id="v80-deck-icon-fix"&gt; | 2,009자 |
| `08-v81-deck-icon-style.css` | &lt;style id="v81-deck-icon-style"&gt; | 2,758자 |
| `09-v84-deck-icon-size-fix.css` | &lt;style id="v84-deck-icon-size-fix"&gt; | 11,980자 |
| `10-v102-final.css` | &lt;style id="v102-final"&gt; | 90,597자 |

## 3회 이상 재정의 — 정리 우선순위

| 횟수 | 선택자 | 정의 위치(캐스케이드 순) |
|---|---|---|
| 6 | `.pt-btn` | 02-main.css:139 → 02-main.css:306 → 02-main.css:346 → 10-v102-final.css:607 → 10-v102-final.css:993 → 10-v102-final.css:1022 |
| 5 | `#s-gres` | 02-main.css:80 → 02-main.css:295 → 02-main.css:366 → 05-v76-reward-order-fix.css:13 → 10-v102-final.css:298 |
| 5 | `#s-lobby .lb-nav.app-bottom-nav .lb-i-deck` | 06-v78-overrides.css:9 → 06-v78-overrides.css:54 → 07-v80-deck-icon-fix.css:8 → 08-v81-deck-icon-style.css:8 → 09-v84-deck-icon-size-fix.css:9 |
| 5 | `.app-bottom-nav .lb-i-deck::after` | 02-main.css:1237 → 02-main.css:1239 → 06-v78-overrides.css:10 → 06-v78-overrides.css:58 → 08-v81-deck-icon-style.css:20 |
| 5 | `.app-bottom-nav .lb-i-deck::before` | 02-main.css:1237 → 02-main.css:1238 → 06-v78-overrides.css:10 → 06-v78-overrides.css:61 → 08-v81-deck-icon-style.css:20 |
| 4 | `#s-game .skip-btn` | 10-v102-final.css:1025 → 10-v102-final.css:1027 → 10-v102-final.css:1051 → 10-v102-final.css:1052 |
| 4 | `#s-gres>.gres-c` | 02-main.css:84 → 02-main.css:85 → 10-v102-final.css:301 → 10-v102-final.css:309 → 24-v215-wide.css(820↑ max-width:var(--app-max-w)) |
| 4 | `#s-lobby .lb-nav.app-bottom-nav` | 02-main.css:1246 → 03-v76-overrides.css:10 → 03-v76-overrides.css:22 → 05-v76-reward-order-fix.css:12 |
| 4 | `#s-lobby .lb-nav.app-bottom-nav .lb-i-deck::after` | 06-v78-overrides.css:10 → 06-v78-overrides.css:58 → 08-v81-deck-icon-style.css:20 → 09-v84-deck-icon-size-fix.css:31 |
| 4 | `#s-lobby .lb-nav.app-bottom-nav .lb-i-deck::before` | 06-v78-overrides.css:10 → 06-v78-overrides.css:61 → 08-v81-deck-icon-style.css:20 → 09-v84-deck-icon-size-fix.css:31 |
| 4 | `#s-lobby .lb-rw` | 02-main.css:1157 → 02-main.css:1263 → 03-v76-overrides.css:34 → 04-v76-reward-position-fix.css:7 |
| 4 | `#s-lobby .lb-rw img` | 02-main.css:1159 → 02-main.css:1264 → 03-v76-overrides.css:41 → 04-v76-reward-position-fix.css:8 |
| 4 | `#s-lobby .lb-rw>div` | 03-v76-overrides.css:42 → 04-v76-reward-position-fix.css:9 → 05-v76-reward-order-fix.css:7 → 10-v102-final.css:1213 |
| 4 | `#s-shop .col-tabs` | 02-main.css:1252 → 06-v78-overrides.css:105 → 10-v102-final.css:381 → 10-v102-final.css:1072 |
| 4 | `.app-bottom-nav .lb-i-deck` | 06-v78-overrides.css:9 → 06-v78-overrides.css:54 → 07-v80-deck-icon-fix.css:8 → 08-v81-deck-icon-style.css:8 |
| 4 | `.deck-slot-thumb` | 06-v78-overrides.css:107 → 10-v102-final.css:393 → 10-v102-final.css:1086 → 10-v102-final.css:1089 |
| 4 | `.pt-btn.act` | 02-main.css:140 → 02-main.css:347 → 10-v102-final.css:995 → 10-v102-final.css:1022 |
| 3 | `#gacha-pre .gp-stage` | 02-main.css:705 → 02-main.css:714 → 10-v102-final.css:285 |
| 3 | `#gacha-pre .gp-txt` | 02-main.css:820 → 02-main.css:839 → 10-v102-final.css:281 |
| 3 | `#s-col .pt-btn.act` | 02-main.css:1258 → 10-v102-final.css:995 → 10-v102-final.css:1022 |
| 3 | `#s-deck .deck-m` | 02-main.css:1226 → 06-v78-overrides.css:35 → 06-v78-overrides.css:72 |
| 3 | `#s-deck .deck-pool` | 02-main.css:1252 → 02-main.css:1253 → 06-v78-overrides.css:74 |
| 3 | `#s-deck .deck-slots` | 02-main.css:1253 → 06-v78-overrides.css:47 → 06-v78-overrides.css:73 |
| 3 | `#s-game .spd-btn` | 10-v102-final.css:1025 → 10-v102-final.css:1051 → 10-v102-final.css:1052 |
| 3 | `#s-lobby .lb-hero-lg` | 02-main.css:629 → 02-main.css:969 → 02-main.css:974 |
| 3 | `#s-lobby .lb-hero-pl` | 02-main.css:627 → 02-main.css:969 → 02-main.css:973 |
| 3 | `#s-lobby .lb-plus` | 02-main.css:617 → 10-v102-final.css:1014 → 10-v102-final.css:1195 |
| 3 | `#s-lobby .lb-rw button` | 02-main.css:1162 → 02-main.css:1267 → 03-v76-overrides.css:43 |
| 3 | `#s-lobby .lb-tier` | 02-main.css:581 → 10-v102-final.css:421 → 10-v102-final.css:1189 |
| 3 | `#s-records .records-emblem .re-tier` | 10-v102-final.css:123 → 10-v102-final.css:155 → 10-v102-final.css:555 |
| 3 | `#s-shop .pt-btn.act` | 02-main.css:1259 → 10-v102-final.css:995 → 10-v102-final.css:1022 |
| 3 | `#tier-up-fx .tu-rays` | 10-v102-final.css:150 → 10-v102-final.css:182 → 10-v102-final.css:877 |
| 3 | `.ad-thumb` | 10-v102-final.css:388 → 10-v102-final.css:408 → 10-v102-final.css:1086 |
| 3 | `.app-bottom-nav .lb-i` | 02-main.css:1233 → 03-v76-overrides.css:28 → 06-v78-overrides.css:8 |
| 3 | `.battle-b` | 02-main.css:61 → 02-main.css:306 → 02-main.css:314 |
| 3 | `.box-tabs button` | 02-main.css:651 → 02-main.css:1338 → 10-v102-final.css:1015 |
| 3 | `.btn` | 02-main.css:26 → 02-main.css:306 → 10-v102-final.css:980 |
| 3 | `.conf .cx` | 10-v102-final.css:805 → 10-v102-final.css:932 → 10-v102-final.css:963 |
| 3 | `.deck-head h2` | 02-main.css:122 → 02-main.css:1219 → 02-main.css:1255 |
| 3 | `.deck-slot-thumb::after` | 06-v78-overrides.css:108 → 06-v78-overrides.css:110 → 10-v102-final.css:394 |
| 3 | `.deck-slot-thumb::before` | 06-v78-overrides.css:108 → 06-v78-overrides.css:109 → 10-v102-final.css:394 |
| 3 | `.scr` | 02-main.css:11 → 02-main.css:294 → 02-main.css:365 |
| 3 | `.shop-buy` | 02-main.css:154 → 10-v102-final.css:607 → 10-v102-final.css:1000 |
| 3 | `.tcard` | 10-v102-final.css:478 → 10-v102-final.css:508 → 10-v102-final.css:776 |
| 3 | `.tcard-n` | 10-v102-final.css:484 → 10-v102-final.css:509 → 10-v102-final.css:780 |
| 3 | `.tcard-tag` | 10-v102-final.css:487 → 10-v102-final.css:499 → 10-v102-final.css:510 |
| 3 | `:root` | 02-main.css:293 → 02-main.css:1217 → 03-v76-overrides.css:8 |
| 3 | `body` | 02-main.css:10 → 02-main.css:299 → 02-main.css:1218 |

## 2회 정의

| 선택자 | 위치 |
|---|---|
| `#gacha-pre` | 02-main.css:702 → 10-v102-final.css:277 |
| `#gacha-pre .gp-b2` | 02-main.css:727 → 02-main.css:728 |
| `#gacha-pre .gp-b3` | 02-main.css:727 → 02-main.css:732 |
| `#gacha-pre .gp-beams::after` | 02-main.css:777 → 02-main.css:783 |
| `#gacha-pre .gp-beams::before` | 02-main.css:777 → 02-main.css:781 |
| `#gacha-pre .gp-ray` | 02-main.css:836 → 10-v102-final.css:876 |
| `#gacha-pre .gp-sub` | 02-main.css:823 → 10-v102-final.css:283 |
| `#game-end-fx .ge-rays` | 10-v102-final.css:695 → 10-v102-final.css:877 |
| `#game-end-fx .ge-score` | 10-v102-final.css:167 → 10-v102-final.css:681 |
| `#game-end-fx .ge-score small` | 10-v102-final.css:169 → 10-v102-final.css:684 |
| `#live-sb` | 02-main.css:604 → 02-main.css:939 |
| `#live-sb .lsb` | 02-main.css:606 → 02-main.css:940 |
| `#s-ad` | 02-main.css:164 → 02-main.css:297 |
| `#s-col` | 02-main.css:143 → 02-main.css:1220 |
| `#s-col .col-tabs` | 02-main.css:1252 → 10-v102-final.css:1072 |
| `#s-deck` | 02-main.css:119 → 02-main.css:1220 |
| `#s-deck .deck-selector-bar` | 06-v78-overrides.css:36 → 06-v78-overrides.css:63 |
| `#s-deck .deck-selector-scroll` | 06-v78-overrides.css:37 → 06-v78-overrides.css:64 |
| `#s-deck .deck-tab` | 06-v78-overrides.css:39 → 06-v78-overrides.css:65 |
| `#s-deck .deck-tab span` | 06-v78-overrides.css:41 → 06-v78-overrides.css:67 |
| `#s-deck .deck-tab strong` | 06-v78-overrides.css:40 → 06-v78-overrides.css:66 |
| `#s-deck .deck-tab.first::after` | 06-v78-overrides.css:43 → 06-v78-overrides.css:68 |
| `#s-deck .first-team-btn` | 06-v78-overrides.css:45 → 06-v78-overrides.css:70 |
| `#s-deck .pool-grid` | 06-v78-overrides.css:76 → 06-v78-overrides.css:82 |
| `#s-deck .pool-sort-trigger` | 06-v78-overrides.css:92 → 10-v102-final.css:1012 |
| `#s-deck .pool-toolbar` | 03-v76-overrides.css:62 → 06-v78-overrides.css:75 |
| `#s-gacha` | 02-main.css:65 → 02-main.css:1220 |
| `#s-gacha .gacha-rates` | 02-main.css:1252 → 02-main.css:1253 |
| `#s-gres .card.is-new` | 10-v102-final.css:148 → 10-v102-final.css:206 |
| `#s-gres .gres-c` | 02-main.css:686 → 05-v76-reward-order-fix.css:16 (v216: `.gres-c>div{max-width:680px}` 삭제 — 10-v102 의 !important 뒤에서 죽어 있던 캡) |
| `#s-gres .gres-grid` | 05-v76-reward-order-fix.css:19 → 10-v102-final.css:303 (v216: 토큰 `--card-w`/`--card-gap`, !important 제거) → 24-v215-wide.css(820↑ minmax(var(--card-w),1fr) 유동, 도감과 글자·높이 공유) |
| `#s-gres .gres-side:active` | 02-main.css:685 → 10-v102-final.css:1010 |
| `#s-gres>.gres-top` | 02-main.css:84 → 10-v102-final.css:300 |
| `#s-lobby` | 02-main.css:48 → 02-main.css:640 |
| `#s-lobby .lb` | 02-main.css:566 → 03-v76-overrides.css:60 |
| `#s-lobby .lb-card` | 02-main.css:891 → 02-main.css:1054 |
| `#s-lobby .lb-cn` | 02-main.css:1080 → 02-main.css:1219 |
| `#s-lobby .lb-i-deck::after` | 02-main.css:1183 → 02-main.css:1185 |
| `#s-lobby .lb-i-deck::before` | 02-main.css:1183 → 02-main.css:1184 |
| `#s-lobby .lb-main` | 02-main.css:620 → 02-main.css:639 |
| `#s-lobby .lb-ms-h h3` | 02-main.css:1101 → 02-main.css:1219 |
| `#s-lobby .lb-nav` | 02-main.css:636 → 02-main.css:1174 |
| `#s-lobby .lb-nav.app-bottom-nav .lb-i` | 03-v76-overrides.css:28 → 06-v78-overrides.css:8 |
| `#s-lobby .lb-nav.app-bottom-nav .lb-i-records` | 06-v78-overrides.css:9 → 06-v78-overrides.css:17 |
| `#s-lobby .lb-nav.app-bottom-nav .lb-i-shop` | 06-v78-overrides.css:9 → 06-v78-overrides.css:18 |
| `#s-lobby .lb-nav.app-bottom-nav button` | 02-main.css:1247 → 03-v76-overrides.css:24 |
| `#s-lobby .lb-nm` | 02-main.css:579 → 10-v102-final.css:1187 |
| `#s-lobby .lb-node b` | 02-main.css:1129 → 03-v76-overrides.css:52 |
| `#s-lobby .lb-now` | 02-main.css:1040 → 02-main.css:1145 |
| `#s-lobby .lb-rw small` | 02-main.css:1161 → 02-main.css:1266 |
| `#s-lobby .lb-rw strong` | 02-main.css:1160 → 02-main.css:1265 |
| `#s-lobby .lb-rw.t2 button` | 02-main.css:1172 → 03-v76-overrides.css:50 |
| `#s-lobby .lb-rw>div button` | 04-v76-reward-position-fix.css:10 → 05-v76-reward-order-fix.css:8 |
| `#s-lobby .lb-set` | 10-v102-final.css:1141 → 10-v102-final.css:1179 |
| `#s-match` | 02-main.css:175 → 02-main.css:296 |
| `#s-records .records-emblem` | 10-v102-final.css:152 → 10-v102-final.css:550 |
| `#s-records .records-emblem img.re-ico` | 10-v102-final.css:423 → 10-v102-final.css:553 |
| `#s-records .records-emblem.tappable::after` | 10-v102-final.css:427 → 10-v102-final.css:531 |
| `#team-info-modal .ti-crest` | 10-v102-final.css:540 → 10-v102-final.css:782 |
| `#tier-up-fx` | 10-v102-final.css:179 → 10-v102-final.css:871 |
| `#tier-up-fx .ge-sweep` | 10-v102-final.css:892 → 10-v102-final.css:896 |
| `#tier-up-fx .tu-box` | 10-v102-final.css:185 → 10-v102-final.css:872 |
| `#tier-up-fx .tu-sp` | 10-v102-final.css:193 → 10-v102-final.css:858 |
| `#tier-up-fx.tu-settled .tu-glow` | 10-v102-final.css:836 → 10-v102-final.css:918 |
| `.ad-box` | 02-main.css:165 → 02-main.css:322 |
| `.ad-content` | 02-main.css:167 → 02-main.css:323 |
| `.ad-label` | 02-main.css:166 → 02-main.css:324 |
| `.app-bottom-nav` | 02-main.css:1228 → 05-v76-reward-order-fix.css:12 |
| `.app-bottom-nav .lb-i-records` | 06-v78-overrides.css:9 → 06-v78-overrides.css:17 |
| `.app-bottom-nav .lb-i-records::after` | 02-main.css:1243 → 06-v78-overrides.css:10 |
| `.app-bottom-nav .lb-i-records::before` | 02-main.css:1242 → 06-v78-overrides.css:10 |
| `.app-bottom-nav .lb-i-shop` | 06-v78-overrides.css:9 → 06-v78-overrides.css:18 |
| `.app-bottom-nav .lb-i-shop::after` | 02-main.css:1245 → 06-v78-overrides.css:10 |
| `.app-bottom-nav .lb-i-shop::before` | 02-main.css:1244 → 06-v78-overrides.css:10 |
| `.app-bottom-nav button` | 02-main.css:892 → 02-main.css:1230 |
| `.app-bottom-nav button.on` | 02-main.css:893 → 02-main.css:1231 |
| `.app-bottom-nav button.on::after` | 02-main.css:1232 → 03-v76-overrides.css:29 |
| `.b-gold` | 02-main.css:29 → 02-main.css:308 |
| `.banner` | 02-main.css:50 → 02-main.css:317 |
| `.banner h2` | 02-main.css:52 → 02-main.css:318 |
| `.banner::before` | 02-main.css:51 → 02-main.css:368 |
| `.box-tab-panel.on` | 02-main.css:643 → 02-main.css:1341 |
| `.box-tabs button:active` | 02-main.css:652 → 10-v102-final.css:1016 |
| `.box-title h3` | 02-main.css:1219 → 02-main.css:1323 |
| `.btn:disabled` | 02-main.css:28 → 10-v102-final.css:986 |
| `.card` | 02-main.css:91 → 02-main.css:329 |
| `.card .new-badge` | 10-v102-final.css:141 → 10-v102-final.css:201 |
| `.card .pos` | 02-main.css:97 → 02-main.css:332 |
| `.card .stats` | 02-main.css:98 → 02-main.css:333 |
| `.card.dim::after` | 02-main.css:117 → 02-main.css:340 |
| `.card.sel` | 02-main.css:115 → 02-main.css:339 |
| `.cd-team-go` | 10-v102-final.css:341 → 10-v102-final.css:502 |
| `.cd-team-n` | 10-v102-final.css:340 → 10-v102-final.css:343 |
| `.col-m` | 02-main.css:144 → 02-main.css:358 |
| `.col-teams .tchip` | 10-v102-final.css:373 → 10-v102-final.css:607 |
| `.col-teams .tchip.on` | 10-v102-final.css:376 → 10-v102-final.css:500 |
| `.col-teams-view` | 10-v102-final.css:477 → 10-v102-final.css:507 |
| `.conf` | 02-main.css:273 → 10-v102-final.css:721 |
| `.conf .cflash` | 10-v102-final.css:811 → 10-v102-final.css:964 |
| `.cw` | 02-main.css:249 → 02-main.css:430 |
| `.cw-wrap` | 02-main.css:243 → 02-main.css:428 |
| `.deck-head p` | 02-main.css:123 → 02-main.css:1256 |
| `.deck-m` | 02-main.css:120 → 02-main.css:358 |
| `.deck-pool` | 02-main.css:137 → 02-main.css:321 |
| `.deck-slot-thumb span` | 06-v78-overrides.css:111 → 10-v102-final.css:394 |
| `.dslot` | 02-main.css:128 → 02-main.css:342 |
| `.dslot-l` | 02-main.css:132 → 02-main.css:344 |
| `.dslot.filled` | 02-main.css:129 → 02-main.css:343 |
| `.gacha-banner` | 02-main.css:67 → 02-main.css:319 |
| `.gacha-banner h2` | 02-main.css:69 → 02-main.css:1219 |
| `.gacha-banner p` | 02-main.css:70 → 02-main.css:1251 |
| `.gacha-m` | 02-main.css:66 → 02-main.css:358 |
| `.gacha-opt` | 02-main.css:75 → 02-main.css:320 |
| `.gacha-rates` | 02-main.css:71 → 02-main.css:320 |
| `.gdlg-wrap` | 10-v102-final.css:574 → 10-v102-final.css:581 |
| `.hd` | 02-main.css:14 → 02-main.css:301 |
| `.line-score th` | 02-main.css:1329 → 02-main.css:1330 |
| `.lobby-m` | 02-main.css:49 → 02-main.css:358 |
| `.mgrid` | 02-main.css:54 → 02-main.css:374 |
| `.mic` | 02-main.css:58 → 02-main.css:355 |
| `.mitem` | 02-main.css:56 → 02-main.css:370 |
| `.mitem:hover` | 02-main.css:326 → 02-main.css:373 |
| `.mlb` | 02-main.css:59 → 02-main.css:327 |
| `.modal` | 02-main.css:278 → 02-main.css:349 |
| `.post-box-panel.on` | 02-main.css:861 → 05-v76-reward-order-fix.css:46 |
| `.post-box-tabs button` | 02-main.css:869 → 10-v102-final.css:1015 |
| `.post-box-tabs button:active` | 02-main.css:870 → 10-v102-final.css:1016 |
| `.r-item` | 02-main.css:22 → 02-main.css:303 |
| `.r-v` | 02-main.css:23 → 02-main.css:304 |
| `.records-hero h2` | 02-main.css:1219 → 02-main.css:1277 |
| `.records-section-head h3` | 02-main.css:1219 → 02-main.css:1292 |
| `.sb-t th` | 02-main.css:209 → 02-main.css:210 |
| `.scr.on` | 02-main.css:12 → 02-main.css:673 |
| `.shop-buy.done` | 06-v78-overrides.css:112 → 10-v102-final.css:1003 |
| `.shop-card` | 02-main.css:149 → 10-v102-final.css:247 |
| `.shop-name` | 02-main.css:152 → 02-main.css:1260 |
| `.shop-sub` | 02-main.css:153 → 02-main.css:1261 |
| `.skip-btn` | 02-main.css:234 → 02-main.css:306 |
| `.spd-btn` | 02-main.css:232 → 02-main.css:306 |
| `.stat-table td` | 02-main.css:1349 → 02-main.css:1351 |
| `.stat-table th` | 02-main.css:1349 → 02-main.css:1350 |
| `.stats .s-v` | 02-main.css:102 → 02-main.css:334 |
| `.tcard-ad` | 10-v102-final.css:485 → 10-v102-final.css:514 |
| `.tcard-b` | 10-v102-final.css:482 → 10-v102-final.css:779 |
| `.tcard-bar` | 10-v102-final.css:489 → 10-v102-final.css:512 |
| `.tcard-c` | 10-v102-final.css:491 → 10-v102-final.css:513 |
| `.tcard-eff` | 10-v102-final.css:488 → 10-v102-final.css:511 |
| `.tcard-em` | 10-v102-final.css:539 → 10-v102-final.css:777 |
| `.tcard-fill` | 10-v102-final.css:490 → 10-v102-final.css:571 |
| `.tcard-go` | 10-v102-final.css:492 → 10-v102-final.css:515 |
| `.ti-crest` | 10-v102-final.css:355 → 10-v102-final.css:461 |
| `.tier-b` | 02-main.css:114 → 02-main.css:335 |
| `.tier-bg` | 02-main.css:16 → 02-main.css:302 |
| `.tier-chal` | 10-v102-final.css:104 → 10-v102-final.css:107 |
| `.tier-dia` | 10-v102-final.css:103 → 10-v102-final.css:107 |
| `.tier-plat` | 10-v102-final.css:102 → 10-v102-final.css:107 |
| `.tr-card` | 10-v102-final.css:466 → 10-v102-final.css:607 |


## v216 — 로비 메인 비주얼 (styles/25-v216-keyvisual.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-lobby.scr.on` 배경 | 25-v216 | 키비주얼 = 화면 배경(cover), 폰은 `:where(:not([data-bp~="600"])) > #s-lobby` 로 위치만 다름 |
| `#s-lobby .lb-hero` / `.lb-hero-sun` / `.lb-hero-pl` / `.lb-hero-cf` | 25-v216 (기본은 02-main.css:622~631) | 상자가 아니라 flex:1 비주얼 영역. `.lb-hero-pl`·`.lb-flash` 클래스명은 TILT·아이들 키프레임(02-main.css:960~1001)이 본다 |
| `#s-lobby .lb-quick` / `.lb-qk` | 25-v216 | 우측 세로 퀵아이콘(미션·보상) |
| `#s-lobby .lb-cta` | 25-v216 | 게임 시작 — 기존 `lobby-hero-title.png`, 투명 여백은 음수 % 마진 |
| `#s-lobby .lb-grid` / `.lb-card` / `.lb-cn` | 02-main.css:1053~1087 → 25-v216 | 한 줄 유리 버튼(아이콘·색 띠·lbTilePress 유지) |
| `#s-lobby .lb-ev*` | 25-v216 | 이벤트/공지 캐러셀(JS: 03-ui.js startLobbyEvents). 슬라이드는 **absolute** — 각자 `--k − --lb-ev-i` 로 위치(verify_layout 부모 이탈 규칙 때문) |
| `#s-lobby .lb-ms` (단일 열) | 02-main.css:1091 → 25-v216 | `:where(:not([data-bp~="820"])) > #s-lobby .lb-ms(.no-dm)` 한 줄 압축 카드. 와이드는 24-v215 ③·⑬ |


## v217 — 합본 키비주얼·퀵아이콘·버튼 모션·우편함/시즌·카드 스킨 (styles/26~29)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-lobby .lb-kv` / `.lb-kv-frame` / `.lb-kv-bg` / `.lb-kv-shade` | 26-v217-lobby | **합본 키비주얼 레이어**(배경+타자+콘페티가 1672:941 프레임 안). 프레임 변수 `--kv-w/h/l/t` 는 `LB.placeKeyVisual()`(03-ui.js)이 인라인으로 쓴다 |
| `#s-lobby .lb-hero-pl` | 02-main.css:631 → 26-v217 | 프레임 기준 % 좌표(합본 템플릿 매칭 실측). 아이들 키프레임 `lbIdlePlayer`(02-main.css:960~)는 그대로, TILT 변수는 제거됨 |
| `#s-lobby .lb-hero-cf(.lb-cf-far) i` | 25-v216 → 26-v217 | 콘페티 2층(타자 뒤/앞), `lbCfDrift` — 프레임 크기 비례, 오른쪽으로 바람 |
| `#s-lobby .lb-quick` / `.lb-qk` | 25-v216 → 26-v217 | 박스 없는 아이콘(60px)+글자 3종(카드뽑기·우편함·리더보드), 우편함 배지 `#lb-qk-mail-dot` |
| `#s-lobby .lb-cta` | 25-v216 → 26-v217 | 폭 `min(100%,640px)`(2배). 숨쉬기는 안쪽 `img` 로 이동 — 버튼의 hover/press transform 과 합성 |
| `#s-lobby .lb-ev*` 높이 100px / `.lb-ev-tx` | 25-v216 → 26-v217 | 배너 100px (v218: BETA 배지·장식 화살표 제거) |
| `#s-lobby .lb-ms` 단일 열 정렬 / 와이드 2열 | 25-v216, 24-v215 ⑬ → 26-v217 | 단일 열: 한 줄 가운데 정렬 · 와이드: `"h h" "side route" "chips chips"` |
| 전역 버튼 hover/press/focus | 02-main.css:892 → 27-v217-motion | 토큰 `--mo-*`/`--ease-*`, `(hover:hover)` 에서만 오버, `#s-game` 제외 |
| `#s-mail .ml-*` / `#s-mission .ms-season*` | 28-v217-mail-season | 우편함·시즌 미션 (14-mailbox.js / 13-season.js) |
| `.card .cd-bg` / `.cd-frame` / `[data-cskin]` / 도감 3열 토큰 | 29-v217-cards | 카드 스킨(assets/cards/*.svg 9등급), `:is(#s-col .col-grid, #s-gres .gres-grid)` 공통 트랙 |

## v218 — 배너 좌우 버튼 · 보상 터짐 · 설정 세그먼트 · 카드 상세 팝업 (styles/30-v218.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-lobby .lb-ev-nav(.prev/.next)` | 30-v218 ① | 배너 좌우 이동 버튼(36px 원형, 하드 섀도). JS: 03-ui.js startLobbyEvents |
| `.claim-burst` / `.cb-ring` / `.cb-sp` | 30-v218 ② | 보상 수령 터짐(body 직속 fixed, playClaimFx → spawnClaimBurst) |
| `#s-lobby .lb-home-ov` 금테 / `.lb-home-ic` 들썩임 | 11-v167 → 26-v217(단색) → 30-v218 ③ | 4/4 미수령 오버레이 |
| `#profile-modal .st-seg` | 30-v218 ④ | 설정 세그먼트(메인 비주얼 기존/신규, setKeyVisual) |
| `#card-detail-modal .cdm-*` | 30-v218 ⑤ | 도감/덱 카드 상세 팝업(스킨 카드 150px + 정보 패널). 구단 칩 `.cd-team`·소개문 `.cd-bio` 는 10-v102 그대로 |
| `#s-lobby .lb-kv-frame{aspect-ratio:var(--kv-ar)}` / `.lb-hero-pl{left/top/width:var(--pl-*)}` | 26-v217(v218 변수화) | 키비주얼 세트(KV_SETS, LB.applyKeyVisual) |
| `.card[data-cskin]{box-shadow:none}` | 29-v217(v218) | 덱 카드 바깥 오프셋 그림자 제거 |

## v219 — 미션 현황 와이드 재배치 · 보상 수령 연출 · 설정 썸네일 그리드 (styles/26 ⑧ 수정, styles/31-v219.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `:where([data-bp~="820"]) #s-lobby .lb-ms` 템플릿 `"route side"/"route chips"` / `.lb-chips` 1열 | 26-v217 ⑧(v219) | 마름모 두 줄, 칩 1열 종대 우측. 검출기 K6/K6b |
| `.rw-stamp` / `.rw-confetti` / `.rw-coin` / `.rw-bump` | 31-v219 ①~③ | 수령 연출 한 벌(03-ui.js playRewardFx). body 직속 fixed |
| `#profile-modal .st-kv` / `.kv-opt` / `.kvt*` | 31-v219 ④ | 설정 메인 비주얼 썸네일 그리드(kvOptionHTML/kvThumbStyle). v218 `.st-seg` 는 제거 |

## v220 — 보상 연출 롤백 · 키비주얼 얼굴 목표점
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `.rw-stamp` / `.rw-confetti` / `.rw-coin` / `.rw-bump` | (삭제) | v219 연출 — 사용자 지시로 롤백. 31-v219.css 는 설정 그리드만 남음 |
| `.claim-fx` / `.claim-flash` / `.claim-burst` | 11-v167 · 30-v218 ② | 현행 수령 연출(v218 수준) |

## v221 — 포트레이트 · 모바일 도감 2열 · 뽑기 초록 링 제거 · 상세 팝업 세로 배치 · 보상 연출(박스 발광·후광·광선) (styles/32-v221.css, 30-v218.css ② 수정)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `.cspr.por` / `.card[data-cskin] .cspr.por` / `.dslot .cspr.por` | 32-v221 ① | 선수 포트레이트(01-portraits.js PORTRAITS → cardSprite/cardSpriteImg/덱 슬롯). contain·center bottom, pixelated 끔. 크기 58%/92px · 슬롯 42px |
| `:where(:not([data-bp~="600"])) > #s-col .col-grid` `--card-w` | 32-v221 ② | 호스트 600 미만 도감만 2열(130~176px). 결과 .gres-grid 는 29-v217 3열 그대로. 검출기 gres_cards G5(2열)·G1m |
| `#s-gres .card.is-new` box-shadow:none | 32-v221 ③ | 10-v102:206 초록 링 제거('n' 배지 유지). 검출기 G8 |
| `@media (max-width:379px) #card-detail-modal .cdm-card` flex:0 0 auto | 32-v221 ④ | 세로 배치에서 basis 150px 이 높이가 되던 버그(이름 겹침) 수정 |
| `.claim-fx`(재정의) / `.claim-box` / `.claim-burst .cb-halo` / `.cb-ray` / `.cb-star` | 32-v221 ⑤ | 보상 수령: 대상 발광(크기 불변) + 박스 팝(--pop) + 후광 2·광선 12·별 8. `.cb-sp` 는 30-v218 ②, `.cb-ring` 삭제. 검출기 verify_v167 |

## v222 — 카드 키트 레이어 · 메뉴 상단 비주얼 · 덱 구장 (styles/33-v222-cards.css · 34-v222-kitmap.css(생성))
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `.card[data-cskin]` aspect-ratio 4/5 · container-type · `--card-inset` · `--logo-size` | 33-v222 ①② | 패딩 0 · min-height 0. 여백 clamp(9px,8.5cqw,22px)(사용자 지시 — 키트 기본 4cqw) · 아이콘 clamp(22px,20cqw,48px) |
| `.card[data-cskin]>.cd-bg` / `.em>img` / `.cd-shade` / `.cd-frame` | 33-v222 ② | 배경 cover+계단 클리핑 · 포트레이트 3%/4%/94%×91% · 셰이드 35% · 프레임 100%×100% |
| `.card[data-cskin]>.nm` (`--nw` 인라인) | 33-v222 ② | 이름 좌하단. 글자 min(11.5cqw, 57cqw÷--nw). 검출기 gres_cards K4 |
| `.card[data-cskin]>.cd-club` | 33-v222 ② | 구단 아이콘 V3 — 요소 상자 = 그림 영역(`--lg-w/h/bw/bh/x/y`). 오른쪽 = 아래 = --card-inset. K2 |
| `.card[data-cteam=T][data-cskin=S]{--cd-bg}` · `[data-cskin]{--cd-frame}` · `[data-cteam]{--cd-logo; --lg-*}` | 34-v222-kitmap(생성) | 72+9+8. tools/import_card_kit.py 가 쓴다 — 손으로 고치지 말 것 |
| `.mh` / `.mh-img` / `.mh-t` / `.mh-k` / `.mh-h` / `.mh-s` · `#s-gacha .gacha-banner.mh` | 33-v222 ③ | 메뉴 상단 비주얼(3:1, 상한 280). 검출기 menu_hero H1~H5 |
| `#s-deck .deck-field` (+ `.dslot` 반투명) | 33-v222 ④ | 덱 구장 배경(첨부 구장 cover). menu_hero H4 · verify_v176 순서 |
| `.card[data-cskin] .cspr` / `.cspr.por` 크기 · `--cd-frame` SVG 9줄 | (삭제) 29-v217 · 32-v221 | 33 ② · 34 로 |

## v223 — 메뉴 상단 배경 · 덱 라인업 보드 · 카드뽑기 타일 · 유저캐 배경 (styles/35-v223.css · 30-v218 ① 수정 · 33-v222 ③④ 삭제)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-lobby .lb-ev-nav` (+ `::before`) | 30-v218 ① (v223) | 배너 화살표 — 원형 버튼 → 꺾쇠 + 하드 섀도. 상자 36×44 투명. 검출기 menu_hero A1 |
| `.mh > .lb-top.us-top`(+ `.lb-av` · `.lb-nm` · `.lb-xpw small` · `.lb-xp` · `.lb-chip` · `.lb-tier.lb-title`) | 35-v223 ⑤ | 메뉴 상단의 유저 스테이터스 — **자리**(첫 자식 · 여백 8px · z 3)와 메뉴에서만 다른 것(큰 판 없음: 뿌리 투명 · 요소별 판/그림자). 검출기 menu_hero U1 · U6 |
| `:is(#s-shop,#s-col,#s-deck,#s-records,#s-gacha) .lb-*` 77규칙 | **36-v223-userstatus.css** (자동 생성) | 로비 스테이터스 규칙을 범위만 바꿔 옮겨 적은 것 — **손으로 고치지 않는다**. `python tools/gen_userstatus_css.py`(다시 생성) · `--check`(게이트 test:usercss). 검출기 menu_hero U2 |
| `.mh{display:flex; --mh-open; min-height}` | 35-v223 ① | 상단 배경 높이 = 스테이터스 + --mh-open(제목 자리). aspect-ratio 없음. 마스크는 58% 부터 |
| `.mh` / `.mh>.mh-img`(mask) / `.mh>.mh-t` · `.mh-h` / `.mh>.mh-chip` | 35-v223 ① | 메뉴 상단 **배경**(상자 아님): 스크롤 컨테이너 첫 자식, 끝에서 끝, 아래(넓은 화면은 좌우도)를 mask 로 녹임. 제목만 + 칩. H0~H5 |
| `#s-col .col-m` · `#s-shop .col-m` · `#s-records .records-m` · `#s-gacha .gacha-m` · `#s-deck .deck-m` padding-top 0 | 35-v223 ① | 상단 배경이 화면 맨 위에 닿게(덱은 06-v78 의 !important 를 같은 특이도로) |
| `.hd`(굿즈샵·도감·덱·기록실) · `.mh-k` · `.mh-s` | (삭제) game.html | 02-main:1226~1229 의 `.hd/.uname/.back-b/.r-item` 규칙은 미션·우편·리더보드만 쓴다 |
| `#s-deck .deck-m > .df-head`(`.df-title` · `.df-save`) | 35-v223 ② | 보드 머리 — `.deck-m` 직속 자식, **sticky top 0**(저장 버튼이 스크롤해도 남는다). 판은 끝에서 끝(margin 0 −10px), 안쪽 여백 `max(14px, 50% − --df-w/2 + 14px)` 로 글자를 보드 기둥에. 붙기 전 투명 · `.is-stuck`(src/03-ui.js deckHeadWatch — 스크롤 위치)이면 `--ui-bg1` 불투명. 검출기 menu_hero B7 · B8 |
| `#s-deck .deck-m{--df-w}` | 35-v223 ② | 보드 폭 = min(460px, max(260px, (100dvh − 내비 − 66px) × 1122/1402)) — 높이로도 줄여 머리 + 구장이 한 화면. `.deck-field{max-width}` 와 머리 줄 안쪽 여백이 같이 쓴다. 검출기 B8(대조 tallboard) |
| `#s-deck .deck-field` > `.df-pitch` | 35-v223 ② | 라인업 보드. 구장 1122/1402 · 100% 100%(안 잘림) |
| `#s-deck .df-pitch .dslot` + `#ds-pitcher/#ds-bp0/#ds-bp1/#ds-b0~b3{--x;--y}` | 35-v223 ② | 칸 7개 좌표 배치(.deck-slots 는 display:contents). 값은 verify/menu_hero.py SLOT_XY 와 같이 고친다 |
| `.dslot > .card[data-cskin]` · `.dslot-empty` · `.dslot-l`(역할 칩) · `.dslot-n`(이름) · `.dslot-hint` | 35-v223 ② | 채워진 칸 = 키트 카드(이름은 아래 줄) · 빈 칸 = 점선 카드 |
| `#s-gacha .gacha-opts` / `.gacha-opt:nth-child(1~3)` / `.go-info` / `.btn` | 35-v223 ③ | 카드뽑기 세 타일(파랑·금·보라, 남색 칩 버튼) |
| `.card[data-ctype="userchar"][data-cskin]{--cd-bg}` | 35-v223 ④ | 유저캐 전용 카드 배경(assets/userchar/uc-bg.webp) |
| `.mh` 상자형 · `.deck-field` 슬롯 두 줄 배경 | (삭제) 33-v222 ③④ | 35-v223 ①② 로 대체 |

## v224 — 덱 정방형 카드·연출 · 메뉴 상단 높이 · 스테이터스 두 묶음 · 로비 배너·공지 팝업 · 카드 이름 굵기 (styles/37-v224.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-deck #ds-*{--x;--y}` | 37-v224 ① | 칸 좌표(v224 · 7차) — 가운데 일직선 · 불펜 1·2 = 선발 좌우 · 지명타자 = 포수 오른쪽. verify/menu_hero.py SLOT_XY 와 같이 고친다(35-v223 ② 의 옛 좌표를 덮는다) |
| `#s-deck .df-pitch .dslot > .card[data-cskin]`(+ `.cd-bg` · `.em` · `.em>img` · `.cd-shade` · `.cd-frame` · `.nm`) | 37-v224 ① | 필드 위 정방형 **키트 카드** — 1:1 · 프레임은 1.5배 9조각(`border:1px solid transparent; border-image:var(--cd-frame) 120 / calc(22.5% + .5px) / 0 repeat` — 조각 폭은 퍼센트(cqw 금지: 미지원 브라우저에서 프레임이 사라진다), +.5px 는 Chromium 의 정수 px 내림 때문) · 이름은 카드 안 · 카드 바깥의 테두리·바탕·그림자 없음. 검출기 B9 · B14 |
| `#s-deck .df-pitch .dslot.active > .card / .dslot-empty{outline:none}` | 37-v224 ① | 활성 칸의 옥색 외곽선(35-v223:130)을 없앤다(8차). 검출기 B15 |
| `#s-deck .deck-m > .team-set-panel` | 37-v224 ① | 세트 효과 띠 — 보드 아래 가운데(16-v176 의 margin !important 를 덮는다). 자리는 game.html 의 순서 |
| `.dslot.dfx-in` · `.dfx-out` · `.dfx-empty` · `.pool-grid > .card.pfx-used/.pfx-back` + `@keyframes dslot* · pool*` | 37-v224 ② | 넣고 빼는 연출 — 클래스는 src/03-ui.js deckSlotFx · deckPoolFx 가 건다. ⚠ `fx-in` 은 세트 패널의 이름(17-v177:73 overflow:hidden). 검출기 B10~B13 |
| `.mh{--mh-open; min-height}` · `.mh>.mh-img{mask-image … 70%}` | 37-v224 ③ | 상단 배경 높이 30% 단축 · 아래 녹임 70% 부터(35-v223 ① 의 값을 덮는다). 검출기 H6 · U12 |
| `.mh > .lb-top.us-top`(격자 3열 · `--us-h` · `--us-chip-h` · `--us-plate`) · `> .lb-avwrap` · `> .lb-prof` · `> .lb-res` · `.lb-av` · `.lb-xp` · `.lb-chip` · `.lb-chip img` · `.lb-chip b` · `.lb-cl` · `.lb-plus`(:hover · :focus-visible) · `.lb-tixt` · `.lb-tier-rk`(좁은 폰) | 37-v224 ④ | 메뉴의 스테이터스 두 묶음(프로필 판 = 칩과 같은 판 · 재화 묶음 높이 · 칩 축소 · 아이콘 2배 · ＋ 끝 마개). 35-v223 ⑤ 위에 덮는다. 로비는 그대로. 검출기 U6~U12 |
| `#s-lobby .lb-ev-nav{display:flex}` · `#s-lobby .lb-ev:hover .lb-ev-slide` · `.lb-ev .lb-ev-slide:active` · `.lb-ev.swiping .lb-ev-slide` · `.lb-ev-slide.tapped` | 37-v224 ⑤ | 배너 꺾쇠 세로 가운데 · 오버/누름 모션(개별 속성 scale — 자리의 transform 과 겹치지 않는다 · 선택자는 26-v217:183 과 같은 특이도). 검출기 A1 · A2 · A7 |
| `.ln-wrap`(= #lb-notice) · `.ln-box` · `.ln-img` · `.ln-body` · `.ln-tag` · `.ln-title` · `.ln-ok` · `.ln-x` + `@keyframes lnBgIn · lnIn` | 37-v224 ⑥ | 공지 팝업 — **클래스에 건다**(closeModalFx 가 id 를 먼저 뗀다). 검출기 A2~A8 |
| `.card[data-cskin] > .nm{font-weight:700}` | 37-v224 ⑦ | 키트 카드의 선수명 굵기(900 → 700) — 뽑기·도감·덱 공통. 검출기 gres_cards K9 |

## v225 — 덱 선택 표시·빼기·PC 두 열 · 스테이터스 한 벌(로비 = 메뉴) · 기록실 '내 순위' · 도감 간격·3열 (styles/38-v225.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-deck #ds-*{--x;--y}` | 38-v225 ① | 칸 좌표(9차: 모든 칸 y + 3% — 14 · 37 · 60 · 83). verify/menu_hero.py SLOT_XY 와 같이 고친다(37-v224 ① 의 좌표를 덮는다) |
| `#s-deck .df-pitch .dslot.active:not(.filled)::before` + `> .dslot-empty` + `@keyframes dslotSel` | 38-v225 ② | 선택한 포지션의 표시 — 빈 활성 칸에만. 금색 고리(칸 바깥 4px) 1.8s 점멸 · 빈 상자 테두리 금색. ::after 는 넣는 고리(dfx-in)의 것. 검출기 B15 |
| `.dslot.dfx-out > .card` · `.dfx-empty > .dslot-empty` · `.pool-grid > .card.pfx-back`(animation-duration) | 38-v225 ③ | 빼는 연출 ÷ 1.3 — src/03-ui.js DECK_OUT_MS(146)와 같이 고친다. 검출기 B10 |
| `#s-deck .df-pitch .dslot > .card[data-cskin] > .nm` | 38-v225 ④ | 필드 위 선수명 — 상한 17cqw · 낱말 수(--nc)로도 묶는다. 검출기 B18 · B9 · B16 |
| `#s-deck .deck-m{--df-w}` · `#s-deck .df-pitch > .df-save` | 38-v225 ⑤ | 한 열(폰): 보드 폭의 높이 제한 · 저장 버튼은 구장 안 오른쪽 위(right/top — transform 금지: .btn 의 오버가 transform 을 쓴다). 검출기 B8 |
| `#s-deck .deck-tab` · `.deck-tab.locked .deck-tab-ic` · `.first-team-btn` | 38-v225 ⑥ | 덱 탭 줄 55 → 32px(06-v78 의 !important 를 같은 특이도·뒤 파일로 덮는다). 검출기 B19 |
| `:is(#s-lobby.scr .lb > .lb-top, :is(#s-shop, #s-col, #s-deck, #s-records, #s-gacha) .mh > .lb-top.us-top)` 와 그 안의 `.lb-avwrap` · `.lb-prof` · `.lb-av` · `.lb-nm` · `.lb-xp` · `.lb-res` · `.lb-chip`(img · b · .lb-cl · .lb-plus · .lb-tixt) · `.lb-tier-rk` | 38-v225 ⑦ | 유저 스테이터스 한 벌(로비 + 메뉴): 2행 56px · 아바타 40×40 · 아이콘 상자 35px(absolute) · 로비만 `--us-plate` 불투명. ⚠ 로비 쪽은 `#s-lobby.scr …` 로 쓴다 — `#s-lobby .lb-…` 꼴은 생성기(gen_userstatus_css.py)가 36 으로 옮겨 적는다. 검출기 U1~U13 |
| `:where([data-bp~="600"]) #s-deck .deck-m`(격자 · --df-fit-in · --df-fit-pin · --df-w) · `> .mh` · `> .deck-selector-bar` · `> .deck-field`(sticky) · `> .team-set-panel` · `> .deck-pool` · `> .team-set-panel:not(:empty) + .deck-pool` · `> .deck-bottom-spacer` · `.pool-title` | 38-v225 ⑧ | PC 두 열(상자 폭 600 이상 — 710 임베드 포함): 보드 | [세트 효과 + 보유 카드] 한 묶음. ⚠ 행은 max-content(auto 면 목록이 넘친다) · --df-top 은 src/03-ui.js deckFitBoard 가 잰다. 검출기 B6 · B20 |
| `#s-deck .deck-selector-bar > .df-save` · `:where([data-bp~="600"]) #s-deck .deck-selector-bar` · `:where([data-bp~="600"]) #s-deck .df-pitch > .df-save` | 38-v225 ⑧ | 저장 버튼 둘 중 하나만 보인다 — 한 열: 구장 안 / 두 열: 탭 줄의 1군 지정 옆. 검출기 B8 |
| `#s-records .records-hero .rank-b` | 38-v225 ⑨ | 기록실 '내 순위' 버튼 — 안내문 아래(금색 버튼 모양은 12-v169). 검출기 R1 |
| `:where(:not([data-bp~="600"])) > #s-col .col-grid`(column-gap) + `@media (min-width:480px)`(3열) | 38-v225 ⑩ | 도감: 2열의 가운데 틈 = max(10px, 남는 폭 ÷ 3) · 480~599 3열. 검출기 gres_cards G5 · G6 · G12 · G13 |

## v226 — PC 덱 보유 카드 안쪽 스크롤 · 폰 저장 버튼 · 폰 가로 목록 (styles/38-v225.css ⑧ 고쳐 씀 · ⑪ ⑫ 새로 — 새 파일 없음)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `:where([data-bp~="600"]) #s-deck .deck-m`(--dk-avail · --df-fit · --df-w · 4행 minmax(max-content, 1fr) · 아래 패딩 내비 + 8) · `> .deck-field`(sticky 아님) · `> .team-set-panel`(상한 · 제 스크롤) · `> .deck-pool`(높이 = --dk-avail − --fx-h, 하한 180) · `> .deck-pool > .pool-grid`(overflow-y:auto · overscroll-behavior:contain) · `> .deck-bottom-spacer`(감춤) | 38-v225 ⑧ | 두 열: 페이지는 스크롤하지 않고 보유 카드만 제 안에서. --df-top · --fx-h 는 src/03-ui.js deckFitBoard 가 잰다. 검출기 B20 · B6 |
| `:where([data-bp~="600"]) #s-deck .deck-selector-bar > .df-save:not(.is-dirty)` | 38-v225 ⑧ | 탭 줄 저장 버튼 — '저장됨'이면 금색을 낮춘다. 검출기 B23 |
| `#s-deck .df-save .df-save-ic` · `:where(:not([data-bp~="600"])) > #s-deck .df-pitch > .df-save` · `#s-deck .df-pitch > .df-save`(.is-dirty · hover · active · focus-visible) | 38-v225 ⑪ | 폰 구장 안 저장 버튼: 남색 판 · 금색 체크 · 30px. ⚠ .btn.b-gold(10-v102)의 !important 를 같은 속성 !important 로 덮는다. 검출기 B8 · B23 |
| `#s-deck .df-tray` · `:where(:not([data-bp~="600"])) > #s-deck .df-tray:not([hidden])` · `.df-tray-h` · `.df-tray-t` · `.df-tray-n` · `.df-tray-ctl` · `.df-tray-dd(::after) > select` · `.df-tray-x` | 38-v225 ⑫ | 폰 가로 목록: 판 · 머리 줄 한 줄(정렬·구단 선택 상자). 검출기 B22 |
| `#s-deck .df-tray .pool-grid.df-tray-list`(> .card · .is-lifted · img · > .card[data-cskin] > .nm) · `#s-deck .pool-grid.df-ghost`(> .card) · `#s-deck.tray-dragging .df-pitch .dslot.drop-ok/.drop-over` | 38-v225 ⑫ | 가로 한 줄 · 64px 카드 · 이름은 카드 아래 한 줄(--nt — deckTrayRender) · 끄는 카드 · 놓을 칸 표시. ⚠ .pool-grid 의 격자·폭 !important(06-v78 · 16-v176)를 더 높은 특이도로 덮는다(카드 키트 규칙이 .pool-grid > .card 에 걸려 있어 클래스를 같이 쓴다). 검출기 B22 |

## v227 — 로비 그림자 은은하게 (styles/39-v227.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `:is(#s-lobby.scr .lb > .lb-top, :is(#s-shop, #s-col, #s-deck, #s-records, #s-gacha) .mh > .lb-top.us-top) > .lb-avwrap` · `> .lb-prof` · `.lb-chip` | 39-v227 ① | 스테이터스(로비 = 메뉴 한 벌) 그림자: 0 4px 10px .30 + 0 1px 3px .26. 38-v225 ⑦ 의 하드 섀도를 같은 선택자 · 뒤 파일로 덮는다. 검출기 menu_hero U13 · U2 |
| `#s-lobby .lb-ev` · `#s-lobby .lb-ms` · `:where([data-bp~="820"]) #s-lobby .lb-wk-host` · `:where(:not([data-bp~="820"])) > #s-lobby .lb-ms` | 39-v227 ① | 공지 배너 · 미션 · 주간 패널: 0 8px 18px + 0 2px 5px(26-v217-lobby 의 하드 섀도를 덮는다). 검출기 menu_hero A10 |
| `#s-lobby .lb-qk img` · `#s-lobby .lb-ev-nav`(filter) | 39-v227 ① | 퀵아이콘 그림 · 배너 화살표 drop-shadow 도 번지게. 검출기 A10 · A1 |

## v228 — 대전권 잔량 여백 · 대전 준비 화면 (styles/40-v228.css) · PC 덱 오른쪽 열(38-v225 ⑧ 수정)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `:is(#s-lobby.scr .lb > .lb-top, :is(#s-shop, #s-col, #s-deck, #s-records, #s-gacha) .mh > .lb-top.us-top) .lb-chip > :is(#lb-tix, [data-us-id="lb-tix"])` | 40-v228 ① | 대전권 잔량 글자 padding-inline 3px. 검출기 menu_hero U14 · U2 |
| ~~`#s-faceoff` · `.fo2-*`~~ | ~~40-v228 ②~~ | v229 에서 제거 — 대전 준비 화면은 41-v229 ① 의 `.fo3-*`(아래 v229 절). verify_v228 은 은퇴 |
| `#s-deck .deck-m > .deck-side`(폰 display:contents · 두 열 스크롤 상자) · `.deck-side > .team-set-panel` · `.deck-side > .deck-pool` | 38-v225 ⑧(v228 수정) | 두 열에서 오른쪽 묶음 전체가 한 스크롤. 세트 효과 · 목록 · 격자는 제 스크롤 없음. 검출기 menu_hero B20 |
| `#s-deck :is(.deck-m, .deck-side) > .team-set-panel` | 37-v224(v228 수정) | 폰 세트 효과 가운데 정렬(래퍼 안으로 들어가 선택자를 넓혔다 — 같은 특이도) |

## v229 — 대전 준비 화면 (styles/41-v229.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| ~~`#s-faceoff` · `.fo3-*`~~ | ~~41-v229 ①~~ | v230 에서 42-v230 ① 로 옮겨 다시 씀(이름표 제거 · PC 두 모드 · 단위 --q). 41-v229 에는 머리 주석만 남았다. verify_v229 는 은퇴 |

## v230 — 대전 준비 화면 (styles/42-v230.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| ~~`#s-faceoff` · `.fo3-*`~~ | ~~42-v230 ①~~ | v232 에서 44-v232 ① 로 옮겨 다시 씀(테마 레이어 스테이지 05 · 모드 phone/pcp/pcw · 상자 contain). 42-v230 에는 머리 주석만 남았다. verify_v230 · v231 은 은퇴 |

## v231 — 대전 준비 구장 정보 판 (styles/43-v231.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| ~~`#s-faceoff .fo3-venue` 일가~~ | ~~43-v231 ①~~ | v232 에서 44-v232 ① 로 옮김(같은 납작한 두 줄 판). 43-v231 에는 머리 주석만 남았다 |

## v232 — 대전 준비 테마 '레이어 스테이지 05' (styles/44-v232.css — 42-v230 · 43-v231 은 머리 주석만 · 위 v230 · v231 절의 규칙은 여기로 옮겨 다시 썼다 · verify_v230/v231 은퇴)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `@font-face CallupDisplay` · `#s-faceoff`(--fo-display) | 44-v232 ① | Black Han Sans(OFL) — 닉네임 · AI 상대 · 게임 시작 |
| `#s-faceoff .fo3-stage`(--fo-mode · --A0 · --BW/--BH · --yl/--yr · --ang · --cosa · --hb · --q) · `.fo3-board`(--by · --y0 · --yW · --ym) | 44-v232 ① | 무대 = 화면 · 상자 contain · 사선 공식 |
| `.fo4-stadium` · `.fo4-fx.fo4-behind/.fo4-front.fo4-blue/.fo4-red`(clip-path 사선) · `.fo4-line.fo4-blue/.fo4-red` · `.fo4-vs` | 44-v232 ① | 팩 층(z 0 · 10 · 30 · 40 · 45 · 투명도 .88/.94/.8/.8) |
| `.fo3-players` · `.fo3-p`(--X/--Y/--W/--Z ← --x?/--y?/--w?/--z? — 모드 꼬리 p · s · w) · `.fo3-por` · `.fo3-flip` | 44-v232 ① | 선수 칸 — 배치표는 src/15-faceoff.js FO_SLOTS |
| `.fo3-tn` · `.fo3-tnm` · `.fo3-ttl` · `.fo3-venue` 일가 · `.fo3-start` 일가 · 등장 애니메이션 | 44-v232 ① | v230/v231 규칙을 옮겨 옴(글꼴 · 글자 모양만 새로) |
| `@container fo-screen (min-width:600px) and (min-aspect-ratio:4/5)` → pcp · `(… 1/1)` → pcw | 44-v232 ① | PC 두 모드 |

## v233 — 대전 준비 무리 끝단 고정 (styles/45-v233.css — 44-v232 ① 의 `.fo3-players` 가로 자리만 덮어쓴다)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-faceoff .fo3-players.fo3-home` | 45-v233 ① | `left:0` — 블루 틀은 화면 왼끝(크기 · 세로 자리는 44-v232 ① 그대로) |
| `#s-faceoff .fo3-players.fo3-away` | 45-v233 ① | `left:calc(100cqw − var(--hb) × var(--A0))` — 레드 틀은 화면 오른끝 |

## v234 — 깃발 장면 전환 · 광고 카드 · 콜업 연출 · 게임 안 선택창 (styles/46-v234.css · 47-v234-callup.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#flag-wipe` · `.fw-*`(캔버스 셋 · 카드 자리) | 46-v234 ① | src/16-flags.js 가 body 에 붙였다 뗀다 · z 9580 |
| `.c9-adcard` 일가(`.c9-ad-corner` · `.c9-ad-crest` · `.c9-ad-ball` · `.c9-ad-title` · `.c9-ad-slot` · `.c9-ad-label` · `.c9-ad-btn`) | 46-v234 ② | 깃발 위 매치 광고 · 광고 화면 공용 |
| `#s-ad` · `#s-ad .ad-box.c9-adcard …` | 46-v234 ③ | 광고 화면을 카드로(02-main.css 의 .ad-* 를 덮어씀) |
| `#callup-fx` · `.cux-*` | 47-v234-callup ① | 콜업 연출(z 9540) |
| `.osh-*` · `#train-tier-trigger` | 47-v234-callup ② | 게임 안 선택창(z 9500) · 훈련 등급 단추 |

## v235 — 대전 준비 등장 · PLAY BALL · 연출 캔버스 (styles/48-v235.css)
| 셀렉터 | 소유 | 비고 |
|---|---|---|
| `#s-faceoff.fofx` · `.fofx-pre` · `.fofx-prevs` · `.fofx-vsoff` | 48-v235 ① | FaceoffFX 상태 — 화면 전환 끔 · 등장 전 선수 숨김 · VS 숨김 |
| `#s-faceoff.fofx .fo3-start` | 48-v235 ② | '게임 시작' 알약 숨김(DOM 은 남김) |
| `.fo3-fxb` · `.fo3-fxf` | 48-v235 ③ | 연출 캔버스 — 뒤 z 42(빛줄기 · 광채 · 입자) · 앞 z 50(섬광 · 충격파 · 먼지) |
| `.fo3-pbw` · `.fo3-pb` | 48-v235 ④ | PLAY BALL(z 46 · VS 자리 · --pbw/--pbh) |
| `#flag-wipe .c9-adcard.loading` | 48-v235 ⑤ | 광고 카드 '불러오는 중' |

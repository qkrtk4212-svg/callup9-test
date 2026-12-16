/* ═══════════════════════════════════════════════════════════
   06-maps-reg.js — 생성 파일(tools/build_maps.py). 손으로 고치지 않는다.
   출처: CALLUP9_Map_AssetPack v1.0.0 · integration/map_registry.json
   t = 월드 → 경기 그림 틀 [scaleX, scaleY, translateX, translateY] — v240: **원본 비율**(scaleX = scaleY) · 사각형은 [x, y, w, h]
   fy = 에셋팩 등록값(packT)이 세로로 눌러 두었던 것을 편 배율(scaleX ÷ scaleY). 경기 좌표가 이만큼 세로로 옮겨 간다(06-render.js)
   thumb = 상점 썸네일 [1x, 2x, 3x](84×64 CSS px)
   whole = 월드 전체보기(1536² · 문서 안) — 맵 폴더를 못 받으면 이것으로 월드를 깐다(v241 · 06-maps.js lite)
   layers[].s = 그림 안 sourceRect · .w = 월드 worldRect · .p = 조각 [파일, x, y, w, h]
   core = 옛 그림 범위가 걸치는 512 타일 [r0, c0, r1, c1] — 경기 시작 전에 준비하는 몫
   hole = 중앙 원본이 불투명하게 덮어 타일에서 비운 월드 사각형
   ═══════════════════════════════════════════════════════════ */
const C9_MAP_REG = {
  ver: '1.0.0', dir: 'maps/1.0.0/', world: 3072, tile: 512, lod: ['lod768.webp', 768], mid: ['lod1536.webp', 1536],
  maps: {
    empty: { t: [0.7063365346162793, 0.7063365346162793, -584.2734235522803, -559.8609457041111], fy: 1.5156058762815898, packT: [0.7063365346162793, 0.4660423568356808, -584.2734235522803, -199.29851968137643], orig: [1000, 1000], core: [1, 1, 4, 4], hole: [0,0,0,0], rev: 'r7',
      thumb: ['assets/stadium-thumb-empty-1x.webp', 'assets/stadium-thumb-empty-2x.webp', 'assets/stadium-thumb-empty-3x.webp'],
      whole: 'assets/stadium-world-empty.webp',
      layers: [{"k":"north_bank_r7","size":[2304,1080],"s":[0,0,2304,1080],"w":[960,318,1152,540],"p":[["north_bank_r7_00.webp",0,0,2304,1080]]},{"k":"park_field_r5","size":[1254,1254],"s":[0,0,1254,1254],"w":[768,640,1536,1536],"p":[["park_field_r5_00.webp",0,0,1254,1254]]},{"k":"ground_r3","size":[3456,3456],"s":[0,0,3456,3456],"w":[768,640,1536,1536],"p":[["ground_r3_00.webp",0,0,1728,1728],["ground_r3_01.webp",1728,0,1728,1728],["ground_r3_10.webp",0,1728,1728,1728],["ground_r3_11.webp",1728,1728,1728,1728]]}] },
    town: { t: [1.092274571007913, 1.092274571007913, -1176.5725539379823, -1225.440182417626], fy: 0.9086867977773504, packT: [1.092274571007913, 1.202036360250439, -1176.5725539379823, -1398.828272445529], orig: [1000, 1000], core: [2, 2, 3, 3], hole: [1096, 1096, 880, 880],
      thumb: ['assets/stadium-thumb-town-1x.webp', 'assets/stadium-thumb-town-2x.webp', 'assets/stadium-thumb-town-3x.webp'],
      whole: 'assets/stadium-world-town.webp',
      layers: [{ k: 'center', size: [1254, 1254], s: [78.375, 78.375, 1097.25, 1097.25], w: [1088, 1088, 896, 896], p: [['center.webp', 0, 0, 1254, 1254]] },
               { k: 'detail', size: [2304, 2304], s: [0, 0, 2304, 2304], w: [1128.5231259968102, 1121.9904306220096, 823.1196172248804, 823.1196172248804], p: [['detail.webp', 0, 0, 2304, 2304]] }] },
    school: { t: [0.78125, 0.78125, -700, -700], fy: 1, packT: [0.78125, 0.78125, -700, -700], orig: [1000, 1000], core: [1, 1, 4, 4], hole: [1096, 1096, 880, 880],
      thumb: ['assets/stadium-thumb-school-1x.webp', 'assets/stadium-thumb-school-2x.webp', 'assets/stadium-thumb-school-3x.webp'],
      whole: 'assets/stadium-world-school.webp',
      layers: [{ k: 'center', size: [1254, 1254], s: [78.375, 78.375, 1097.25, 1097.25], w: [1088, 1088, 896, 896], p: [['center.webp', 0, 0, 1254, 1254]] },
               { k: 'detail', size: [2304, 2304], s: [0, 0, 2304, 2304], w: [1126.88995215311, 1139.1387559808613, 823.1196172248804, 823.1196172248804], p: [['detail.webp', 0, 0, 2304, 2304]] }] },
    pro: { t: [1.029296875, 1.029296875, -954, -954], fy: 1, packT: [1.029296875, 1.029296875, -954, -954], orig: [1254, 1254], core: [1, 1, 4, 4], hole: [1096, 1096, 880, 880],
      thumb: ['assets/stadium-thumb-pro-1x.webp', 'assets/stadium-thumb-pro-2x.webp', 'assets/stadium-thumb-pro-3x.webp'],
      whole: 'assets/stadium-world-pro.webp',
      layers: [{ k: 'center', size: [1254, 1254], s: [78.375, 78.375, 1097.25, 1097.25], w: [1088, 1088, 896, 896], p: [['center.webp', 0, 0, 1254, 1254]] },
               { k: 'detail', size: [2304, 2304], s: [0, 0, 2304, 2304], w: [1085.244019138756, 1077.078149920255, 898.2456140350877, 898.2456140350877], p: [['detail.webp', 0, 0, 2304, 2304]] }] },
    retro: { t: [1.7128630705394192, 1.7128630705394192, -1380.957676348548, -1381.7041643753441], fy: 1.0318452232165178, packT: [1.7128630705394192, 1.6599999999999997, -1380.957676348548, -1300.3599999999997], orig: [2508, 2508], core: [1, 1, 4, 4], hole: null,
      thumb: ['assets/stadium-thumb-retro-1x.webp', 'assets/stadium-thumb-retro-2x.webp', 'assets/stadium-thumb-retro-3x.webp'],
      whole: 'assets/stadium-world-retro.webp',
      layers: [{ k: 'center', size: [3072, 3072], s: [0, 0, 3072, 3072], w: [1024, 1024, 1024, 1024], p: [['center_00.webp', 0, 0, 1536, 1536], ['center_01.webp', 1536, 0, 1536, 1536], ['center_10.webp', 0, 1536, 1536, 1536], ['center_11.webp', 1536, 1536, 1536, 1536]] }] },
    dome: { t: [1.7578125, 1.7578125, -1450, -1500], fy: 1, packT: [1.7578125, 1.7578125, -1450, -1500], orig: [2508, 2508], core: [1, 1, 4, 4], hole: [1096, 1096, 880, 880],
      thumb: ['assets/stadium-thumb-dome-1x.webp', 'assets/stadium-thumb-dome-2x.webp', 'assets/stadium-thumb-dome-3x.webp'],
      whole: 'assets/stadium-world-dome.webp',
      layers: [{ k: 'center', size: [1254, 1254], s: [78.375, 78.375, 1097.25, 1097.25], w: [1088, 1088, 896, 896], p: [['center.webp', 0, 0, 1254, 1254]] },
               { k: 'detail', size: [2816, 2304], s: [0, 0, 2816, 2304], w: [910.2222222222222, 1024, 1251.5555555555557, 1024], p: [['detail.webp', 0, 0, 2816, 2304]] }] },
    paradise: { t: [1.8524822803577394, 1.8524822803577394, -1590.2236935291012, -1560.9775002642268], fy: 1.1263250890825407, packT: [1.8524822803577394, 1.6447136784165015, -1590.2236935291012, -1245.2584534871676], orig: [2508, 2508], core: [1, 1, 4, 4], hole: [1096, 1096, 880, 880],
      thumb: ['assets/stadium-thumb-paradise-1x.webp', 'assets/stadium-thumb-paradise-2x.webp', 'assets/stadium-thumb-paradise-3x.webp'],
      whole: 'assets/stadium-world-paradise.webp',
      layers: [{ k: 'center', size: [1254, 1254], s: [78.375, 78.375, 1097.25, 1097.25], w: [1088, 1088, 896, 896], p: [['center.webp', 0, 0, 1254, 1254]] },
               { k: 'detail', size: [3456, 2304], s: [0, 0, 3456, 2304], w: [1081.1610845295056, 1121.9904306220096, 906.4114832535885, 604.274322169059], p: [['detail_00.webp', 0, 0, 1728, 1152], ['detail_01.webp', 1728, 0, 1728, 1152], ['detail_10.webp', 0, 1152, 1728, 1152], ['detail_11.webp', 1728, 1152, 1728, 1152]] }] },
  },
};

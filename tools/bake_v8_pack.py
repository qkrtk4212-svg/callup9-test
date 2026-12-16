"""v247: CALLUP9_All_Players_v8_5 팩을 기존 CHARACTER_PACK 형식(같은 클립 키)으로 굽는다.

사용: python -I tools/bake_v8_pack.py <팩 루트> <작업 트리>
- 출력: assets/characters_v8/*.png (클립군마다 8방향 행 × 셀) + src/06-character-pack.js
- 옛 팩(src/06-character-pack.js · assets/characters)은 legacy/v246-character-pack 로 보존한다.
- 렌더러 계약(클립 키 · 프레임 이름 · phase 이름)은 v246 그대로. 프레임마다 scale 을 둔다
  (새 원화는 팩 배율 92/116 을 쓰므로, 렌더러의 클립 배율로 나눈 값을 넣는다).
- 야수 시트에는 팩의 finish-plan 을 굽고, 타자에는 plate_v246.js 의 gameKit 색 치환을 굽는다.
"""
import json, os, sys
import numpy as np
from PIL import Image

K, WS = sys.argv[1], sys.argv[2]
OUT_DIR = os.path.join(WS, 'assets', 'characters_v8')
os.makedirs(OUT_DIR, exist_ok=True)
DIRS = ["UP", "UP-RIGHT", "RIGHT", "DOWN-RIGHT", "DOWN", "DOWN-LEFT", "LEFT", "UP-LEFT"]
KIT = 'classic'
BATTER_BODY_SCALE = 1.35          # src/06-render.js 와 같은 값
BATTER_ANCHOR_BODY_SCALE = 1.01

J = lambda p: json.load(open(os.path.join(K, p), encoding='utf-8'))
roles = J('roles.json'); fm = J('fielder/runtime/manifest.json')
cm = J('catcher/manifest.json'); bm = J('batter/manifest.json')
plan = J('fielder/integration/finish-plan.json')


def load(path, finish_key=None):
    a = np.array(Image.open(os.path.join(K, path)).convert('RGBA'))
    if finish_key and finish_key in plan:
        trim, ink = plan[finish_key]
        for p in trim:
            a[(p >> 7) & 127, (p >> 14) * 128 + (p & 127)] = 0
        for p in ink:
            y, x = (p >> 7) & 127, (p >> 14) * 128 + (p & 127)
            if a[y, x, 3] == 255:
                a[y, x, :3] = (4, 5, 14)
    return a


def over(dst, src):
    al = src[..., 3:4].astype(np.float32) / 255
    out = dst.astype(np.float32)
    out[..., :3] = src[..., :3] * al + out[..., :3] * (1 - al)
    out[..., 3:4] = np.maximum(out[..., 3:4], src[..., 3:4])
    return out.astype(np.uint8)


def stack(layers):
    base = None
    for l in layers:
        base = l if base is None else over(base, l)
    return base


def cell(strip, i, rect=None):
    if rect:
        x, y, w, h = rect
        return strip[y:y + h, x:x + w]
    return strip[:, i * 128:(i + 1) * 128]


def ink(c):
    ys, xs = np.nonzero(c[..., 3] > 8)
    if not len(xs):
        return [0, 0, 0, 0]
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


TEX, FRAMES, CLIPS, TEX_RED = {}, {}, {}, {}


def red(sheet):
    """v249: 상대팀 빨강 — 채도 있는 파랑 계열(모자·헬멧·소매·바지 줄·스타킹)만 색상을 빨강으로 돌린다. 피부·머리·글러브·흰색은 그대로."""
    hsv = np.array(Image.fromarray(np.ascontiguousarray(sheet[..., :3])).convert('HSV')).astype(np.int32)
    m = (hsv[..., 0] >= 130) & (hsv[..., 0] <= 195) & (hsv[..., 1] > 55) & (sheet[..., 3] > 0)
    # 눈동자(파랑)는 그대로 — 피부에 셋 이상의 방향(6px 안)으로 둘러싸인 파랑은 눈으로 본다
    skin = (hsv[..., 0] >= 5) & (hsv[..., 0] <= 30) & (hsv[..., 2] > 175) & (hsv[..., 1] > 40) & (sheet[..., 3] > 0)
    def near(dy, dx):
        acc = np.zeros_like(skin)
        for k in range(1, 7):
            acc |= np.roll(np.roll(skin, dy * k, 0), dx * k, 1)
        return acc.astype(np.int32)
    m &= (near(0, 1) + near(0, -1) + near(1, 0) + near(-1, 0)) < 3
    hsv[..., 0] = np.where(m, (hsv[..., 0] - 166) % 256, hsv[..., 0])
    rgb = np.array(Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB'))
    out = sheet.copy(); out[..., :3] = rgb
    return out


def family(fid, texkey, rows, pivot, scale):
    """rows: {dir: [cell arrays]} → 한 장의 아틀라스, 프레임 이름 fid.DIR.NN"""
    n = max(len(v) for v in rows.values())
    sheet = np.zeros((128 * len(rows), 128 * n, 4), np.uint8)
    for r, (d, cells) in enumerate(rows.items()):
        for i, c in enumerate(cells):
            sheet[r * 128:(r + 1) * 128, i * 128:(i + 1) * 128] = c
            FRAMES[f'{fid}.{d}.{i:02d}'] = {"x": i * 128, "y": r * 128, "w": 128, "h": 128,
                                           "texture": texkey, "pivot": list(pivot), "ink": ink(c),
                                           "scale": round(scale, 6)}
    fn = texkey.split('/')[-1]
    Image.fromarray(sheet).save(os.path.join(OUT_DIR, fn), optimize=True)
    TEX[texkey] = 'assets/characters_v8/' + fn
    fr_ = fn[:-4] + '_red.png'
    Image.fromarray(red(sheet)).save(os.path.join(OUT_DIR, fr_), optimize=True)
    TEX_RED[texkey] = 'assets/characters_v8/' + fr_


def clip(key, character, action, d, fid, durs, loop, phases=None):
    keys, t = [], 0
    for i, du in enumerate(durs):
        keys.append({"frame": f'{fid}.{d}.{i:02d}', "start_ms": t, "duration_ms": int(du),
                     "phase": (phases[i] if phases else None) or f'{action}_{i}'})
        t += int(du)
    CLIPS[key] = {"character": character, "action": action, "direction": d, "loop": loop,
                  "duration_ms": t, "keys": keys, "on_complete": "loop" if loop else "hold",
                  "root_motion": "none; game controls world position"}


def phases_from(durs, marks, default=None):
    """marks: [(경계 ms, 그 경계에서 끝나는 칸의 phase)] + 꼬리 구간 phase"""
    out, t = [], 0
    for du in durs:
        t0, t = t, t + du
        ph = default
        for ms, name in marks:
            if t == ms or (t0 < ms < t and name == 'release'):
                ph = name
        out.append(ph)
    return out


def tail(ph, durs, after_ms, name):
    t = 0
    for i, du in enumerate(durs):
        if t >= after_ms and ph[i] is None:
            ph[i] = name
        t += du
    return ph


def role_rows(action, layers=('classic',), helmet=True):
    a = roles['actions'][action]; c = a['clocks']['12']
    rows = {}
    for d in DIRS:
        s = a['sheets'][d]
        ls = [load(s[KIT])] + ([load(s['helmet'])] if helmet and s.get('helmet') else [])
        st = stack(ls)
        rows[d] = [cell(st, i) for i in c['source_indices']]
    return rows, c['durations_ms'], a


def fielder_strip(d, act):
    sh = fm['directions'][d]['sheets'][act + '.' + KIT + ('.no_ball' if act in ('throw', 'catch') else '')]
    rel = sh['12']
    return load('fielder/runtime/' + rel, rel)


S = roles['actions']['pitcher.pitch']['body_scale']   # 92/116

# ── 투수 ─────────────────────────────────────────────
rows, durs, a = role_rows('pitcher.pitch')
family('pitcher_pitch', 'atlases/pitcher_pitch.png', rows, a['pivot_px'], S)
ph = phases_from(durs, [(a['events_ms']['release'], 'release')])
ph[0] = 'set'; tail(ph, durs, a['events_ms']['release'], 'followthrough')
for d in DIRS: clip(f'pitcher.pitch.{d}', 'pitcher', 'pitch', d, 'pitcher_pitch', durs, False, ph)
rows, durs, a = role_rows('pitcher.ready')
family('pitcher_anchor', 'anchors/01_pitcher_anchor_8way.png', rows, a['pivot_px'], S)
for d in DIRS: clip(f'pitcher.anchor.{d}', 'pitcher', 'anchor', d, 'pitcher_anchor', durs, True)

# ── 주자 ─────────────────────────────────────────────
rows, durs, a = role_rows('runner.run')
family('runner_run', 'atlases/runner_run.png', rows, a['pivot_px'], S)
for d in DIRS: clip(f'runner.run.{d}', 'runner', 'run', d, 'runner_run', durs, True)
rows, durs, a = role_rows('runner.slide')
family('runner_slide', 'atlases/runner_slide.png', rows, a['pivot_px'], S)
for d in DIRS: clip(f'runner.slide.{d}', 'runner', 'slide', d, 'runner_slide', durs, False,
                    tail([None] * len(durs), durs, a['events_ms']['base_touch'], 'secure'))
rows, durs, a = role_rows('runner.ready')
family('runner_anchor', 'anchors/05_runner_anchor_8way.png', rows, a['pivot_px'], S)
for d in DIRS: clip(f'runner.anchor.{d}', 'runner', 'anchor', d, 'runner_anchor', durs, True)
# 타석 밖 타자(대기·걷기)는 주자 리드 자세(헬멧)로 — 렌더러 배율 1.01 을 상쇄한다
family('batter_anchor', 'anchors/02_batter_anchor_8way.png', {d: [rows[d][0]] for d in DIRS},
       a['pivot_px'], S / BATTER_ANCHOR_BODY_SCALE)
for d in DIRS: clip(f'batter.anchor.{d}', 'batter', 'anchor', d, 'batter_anchor', [1000], True)

# ── 야수 ─────────────────────────────────────────────
fc = fm['clocks']['12']
FP = [64, 122]


def frows(act):
    c = fc[act]
    return {d: [cell(fielder_strip(d, act), i) for i in c['source_indices']] for d in DIRS}, c


r, c = frows('run'); family('fielder_run', 'atlases/fielder_run.png', r, FP, S)
for d in DIRS: clip(f'fielder.run.{d}', 'fielder', 'run', d, 'fielder_run', c['durations_ms'], True)
r, c = frows('focus'); family('fielder_anchor', 'anchors/04_fielder_anchor_8way.png', r, FP, S)
for d in DIRS: clip(f'fielder.anchor.{d}', 'fielder', 'anchor', d, 'fielder_anchor', c['durations_ms'], True)
r, c = frows('throw'); family('fielder_throw', 'atlases/fielder_throw.png', r, FP, S)
rel = c['events'][0]['elapsed_ms']; du = c['durations_ms']
ph = tail(phases_from(du, [(rel, 'release')]), du, rel + 240, 'followthrough')
for d in DIRS: clip(f'fielder.throw.{d}', 'fielder', 'throw', d, 'fielder_throw', du, False, ph)
r, c = frows('catch'); family('fielder_field', 'atlases/fielder_field.png', r, FP, S)
du = c['durations_ms']; sec = [e['elapsed_ms'] for e in c['events'] if e['name'] == 'secure'][0]
ph = tail([None] * len(du), du, sec, 'secure')
for d in DIRS: clip(f'fielder.field.{d}', 'fielder', 'field', d, 'fielder_field', du, False, ph)
rows, durs, a = role_rows('fielder.dive')
family('fielder_dive', 'atlases/fielder_dive.png', rows, a['pivot_px'], S)
ph = tail([None] * len(durs), durs, a['events_ms']['recover'], 'recovery')
for d in DIRS: clip(f'fielder.sliding_catch.{d}', 'fielder', 'sliding_catch', d, 'fielder_dive', durs, False, ph)

# ── 포수 ─────────────────────────────────────────────
cc = cm['clocks']['12']


def crow(d, act):
    L = cm['sheets'][d][act + '.' + KIT]
    st = stack([load('catcher/' + L[k]) for k in ('base', 'gear', 'mask')])
    return [cell(st, i) for i in cc[act]['source_indices']]


home = stack([load('catcher/' + cm['home'][KIT][k]) for k in ('base', 'gear', 'mask')])
recv = [cell(home, i) for i in cc['catch']['source_indices']]
anchor = {d: [recv[0]] if d == 'UP' else [crow(d, 'run')[0]] for d in DIRS}
family('catcher_anchor', 'anchors/03_catcher_anchor_8way.png', anchor, FP, S)
for d in DIRS: clip(f'catcher.anchor.{d}', 'catcher', 'anchor', d, 'catcher_anchor', [1000], True)
family('catcher_catch_back', 'atlases/catcher_catch_back.png', {'BACK': recv}, FP, S)
du = cc['catch']['durations_ms']; sec = [e['elapsed_ms'] for e in cc['catch']['events'] if e['name'] == 'secure'][0]
clip('catcher.catch_back.BACK', 'catcher', 'catch_back', 'BACK', 'catcher_catch_back', du, False,
     tail([None] * len(du), du, sec, 'secure'))
family('catcher_throw_back', 'atlases/catcher_throw_back.png', {'BACK': crow('UP', 'throw')}, FP, S)
du = cc['throw']['durations_ms']; rel = cc['throw']['events'][0]['elapsed_ms']
clip('catcher.throw_back.BACK', 'catcher', 'throw_back', 'BACK', 'catcher_throw_back', du, False,
     tail(phases_from(du, [(rel, 'release')]), du, rel + 240, 'followthrough'))

# ── 타자(타석) ─────────────────────────────────────────
KITMAP = {0x0d43b3: 0x243754, 0x07369b: 0x1e304c, 0x021e66: 0x18233c, 0x255ed9: 0x344c68,
          0x5084ed: 0x526984, 0x021755: 0x151e33, 0x153b92: 0x243754, 0x111b3e: 0x18233c,
          0x151b3d: 0x18233c, 0xfdf7f0: 0xeee7d3, 0xfbf7f1: 0xeee7d3, 0xb4b5ca: 0xcecab8,
          0x747897: 0xa4acaa, 0x65708b: 0x737e89, 0xe1dfe6: 0xfff3d8}


def gamekit(a):
    key = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]
    for s, t in KITMAP.items():
        m = (key == s) & (a[..., 3] == 255)
        a[m, 0], a[m, 1], a[m, 2] = t >> 16, (t >> 8) & 255, t & 255
    return a


def bclip(name):
    tx = bm['clips'][name]['textures'][KIT]
    # v248: gameKit(옛 v246 남색·아이보리) 치환을 하지 않는다 — 새 야수·투수와 같은 팩 원색 그대로(사용자: '타자가 적용되지 않음')
    return stack([load('batter/' + tx[l]) for l in bm['layers']])


BS = bm['body_scale'] / BATTER_BODY_SCALE
BP = bm['pivot_top_left_px']
sw, rd = bclip('swing'), bclip('ready')
clk = bm['clocks_ms']['12']
cells = [cell(sw, 0, bm['clips']['swing']['poses'][i]['rect']) for i in clk['indices']]
family('batter_swing_back', 'atlases/batter_swing_back.png', {'BODY_RIGHT_HEAD_UP': cells}, BP, BS)
du = clk['durations']; ct = bm['swing_events_ms']['contact_visual']
ph = phases_from(du, [(ct, 'contact')])
t = 0
for i, d_ in enumerate(du):
    if t >= 1140 and ph[i] is None: ph[i] = 'followthrough' if t < 1540 else 'ready_return'
    t += d_
ph[0] = 'ready'
clip('batter.swing_back.BODY_RIGHT_HEAD_UP', 'batter', 'swing_back', 'BODY_RIGHT_HEAD_UP',
     'batter_swing_back', du, False, ph)
rp = bm['clips']['ready']['poses']
family('batter_ready', 'atlases/batter_ready.png',
       {'BODY_RIGHT_HEAD_UP': [cell(rd, 0, p['rect']) for p in rp]}, BP, BS)
rc = bm['ready_clock_ms']
CLIPS['batter.ready.BODY_RIGHT_HEAD_UP'] = {
    "character": "batter", "action": "ready", "direction": "BODY_RIGHT_HEAD_UP", "loop": True,
    "duration_ms": rc['total_ms'], "on_complete": "loop", "root_motion": "none; game controls world position",
    "keys": [{"frame": f'batter_ready.BODY_RIGHT_HEAD_UP.{i:02d}', "start_ms": s, "duration_ms": d_,
              "phase": "waggle" if i else "settle"} for i, s, d_ in zip(rc['indices'], rc['starts'], rc['durations'])]}

pack = {"version": "8.5.0", "source": "CALLUP9_All_Players_v8_5", "textures": TEX, "textures_red": TEX_RED, "frames": FRAMES, "clips": CLIPS}
js = ('// v247: CALLUP9_All_Players_v8_5 팩을 tools/bake_v8_pack.py 가 v246 클립 계약으로 구운 것. 손으로 고치지 않는다.\n'
      '// 옛 승인 팩(v246)은 legacy/v246-character-pack/ 에 보존.\n'
      'const CHARACTER_PACK = ' + json.dumps(pack, ensure_ascii=False, separators=(',', ':')) + ';\n')
open(os.path.join(WS, 'src', '06-character-pack.js'), 'w', encoding='utf-8', newline='\n').write(js)
print(len(TEX), 'textures', len(FRAMES), 'frames', len(CLIPS), 'clips')

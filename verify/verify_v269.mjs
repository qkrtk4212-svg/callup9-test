// node verify/verify_v269.mjs [repo-root]
// 오프라인 계약 검사. 실제 픽셀·경기 속도·포구 연출은 브라우저에서 별도 확인한다.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import vm from 'node:vm';

const root = resolve(process.argv[2] || dirname(fileURLToPath(import.meta.url)) + '/..');
const read = file => readFileSync(resolve(root, file), 'utf8');
const scripts = [...read('game.html').replace(/<!--[\s\S]*?-->/g, '').matchAll(/<script\b[^>]*\bsrc=["']([^"']+)["']/gi)]
  .map(m => m[1].split(/[?#]/)[0].replace(/^\.\//, ''));
const sources = ['src/05-v267a-dots-data.js', 'src/05-v267b-dots.js', 'src/05-v269-hunter.js', 'src/98-gear24-2ui.js'];
for (const file of [...sources, 'src/06-render.js']) {
  assert.equal(scripts.filter(k => k === file).length, 1, 'game.html · ' + file);
}
assert(scripts.indexOf(sources[0]) < scripts.indexOf(sources[1]), 'DOT9_DATA must load before DOT9');

// 실제로 요청된 무손실 WebP를 연다. RIFF 길이 및 VP8L 헤더의 14비트 폭·높이 확인.
function webp(file) {
  const b = readFileSync(resolve(root, file));
  assert.equal(b.toString('ascii', 0, 4), 'RIFF', file);
  assert.equal(b.readUInt32LE(4) + 8, b.length, file);
  assert.equal(b.toString('ascii', 8, 16), 'WEBPVP8L', file);
  assert.equal(20 + b.readUInt32LE(16) + (b.readUInt32LE(16) & 1), b.length, file);
  assert.equal(b[20], 0x2f, file);
  const bits = b.readUInt32LE(21);
  assert.equal(bits >>> 29, 0, file);
  return [(bits & 16383) + 1, ((bits >>> 14) & 16383) + 1];
}
const loaded = new Map();
class Image {
  set src(url) {
    const file = String(url).split(/[?#]/)[0].replace(/^\.\//, '');
    assert(/^assets\/hunter269\/hunter-[a-z]+-\d+\.webp$/.test(file), file);
    this.file = file;
    const size = webp(file);
    [this.naturalWidth, this.naturalHeight] = size;
    loaded.set(file, size);
    this.complete = true;
    this.onload?.();
  }
}
function canvas() {
  const cv = {};
  cv.getContext = () => ({
    clearRect() { cv.copy = null; },
    drawImage(img, ...coords) { cv.copy = [img.file, ...coords]; }
  });
  return cv;
}
const ctx = vm.createContext({
  console, performance, URLSearchParams, atob, Image, document: {createElement: canvas},
  CustomEvent: class {}, dispatchEvent() {}, G: {player: {}}, saveGame() {},
  location: {search: ''}, localStorage: {getItem: () => null}
});
ctx.window = ctx;
for (const file of scripts.filter(s => sources.includes(s))) vm.runInContext(read(file), ctx, {filename: file});
const {DOT9_DATA: D, DOT9: dots, Hunter269: hunter, GearUI: gear} =
  vm.runInContext('({DOT9_DATA, DOT9, Hunter269, GearUI})', ctx);

// 같은 장비 화면에서 이름·로어·미리보기·저장 후 선택을 확인한다.
const id = 'hunter269';
let detail;
ctx.GearDetail = {open(info) { detail = info; }};
gear.inspect(id);
assert.equal(gear.catalog.find(item => item.id === id)?.name, '버그 사냥꾼');
assert.equal(detail.name, '전설의 점검반 · 컴뱃 엔지니어');
assert.equal(detail.origin, '베타테스터 한정 · 버그 사냥꾼');
assert.equal(detail.desc, '0번 구장에 접속할 수 있었던 버그 사냥꾼의 장비. 현재는 권한을 잃었지만 버그를 때려잡던 성능은 여전하다. 마지막 버그 한 마리는 정이 들어서 그냥 키우기로 했다.');
assert.deepEqual(webp(detail.art), [128, 128]);
await hunter.prepare();
assert.equal(loaded.size, 0, 'Unequipped hunter should not fetch an atlas');
for (const pos of ['P', 'SS', 'C']) {
  assert(gear.set(pos, id), pos);
  assert(gear.items(pos).includes(id), pos);
}
await hunter.prepare();

// v268 기본 동작표. [본 동작 장수, ms, 복귀 장수, ms, 단일 방향 여부]
// 포구 속도 조정은 동작표를 자르지 않고 경기에서 처리한다.
const native = {
  'pitcher.pitch':[22,796,13,1360], 'pitcher.anchor':[9,2502], 'pitcher.stand':[1,1000],
  'fielder.anchor':[11,1804], 'fielder.run':[12,576], 'fielder.throw':[20,750,7,420],
  'fielder.field':[16,680,6,360], 'fielder.catch':[17,680,5,300], 'fielder.sliding_catch':[18,636,6,390],
  'runner.anchor':[12,2700], 'runner.lead':[11,1804], 'runner.run':[12,576], 'runner.slide':[12,580,9,600],
  'batter.anchor':[1,1000], 'batter.idle':[12,1596,0,0,true], 'batter.swing_back':[37,1461,5,300,true],
  'catcher.anchor':[10,1800,0,0,true], 'catcher.stand':[12,2700], 'catcher.run':[12,576],
  'catcher.catch_back':[13,680,8,600,true], 'catcher.block':[16,680,9,700,true], 'catcher.throw_back':[20,750,9,640]
};
const counts = {pitcher:328, fielder:944, runner:448, batter:61, catcher:480};
const allDirs = ['UP','UP-RIGHT','RIGHT','DOWN-RIGHT','DOWN','DOWN-LEFT','LEFT','UP-LEFT'];
const seen = new Map();
assert.deepEqual(Object.keys(D.clips).sort(), Object.keys(native).sort());
for (const [name, [n, ms, back = 0, backMs = 0, single]] of Object.entries(native)) {
  const c = D.clips[name], role = name.split('.')[0];
  assert.equal(c.ms, ms, name);
  assert.deepEqual(Object.keys(c.d).sort(), single ? ['UP'] : [...allDirs].sort(), name);
  for (const [dir, [main, tail]] of Object.entries(c.d)) {
    const suffix = single && role === 'batter' ? 'BODY_RIGHT_HEAD_UP' : name.endsWith('_back') && dir === 'UP' ? 'BACK' : dir;
    const key = name + '.' + suffix, tl = dots.timeline(key);
    assert(tl, key);
    for (const [part, ids, count, duration] of [[tl, main, n, ms], [tl.tail, tail, back, backMs]]) {
      assert.equal(ids.length, count, key);
      assert.equal(part?.duration || 0, duration, key);
      assert.equal(part?.keys.length || 0, count, key);
      let elapsed = 0;
      for (let i = 0; i < count; i++) {
        const k = part.keys[i], fr = dots.frame(k.frame), pic = ids[i];
        assert.equal(k.start, elapsed, key);
        assert(k.dur > 0, key);
        elapsed += k.dur;
        assert.deepEqual([...fr.dot], [role, pic], key);
        assert(Number.isInteger(pic) && pic >= 0 && pic < counts[role], key);
        seen.set(role + '/' + pic, fr);
      }
      assert.equal(elapsed, duration, key);
    }
  }
}
assert.equal(seen.size, 2261);

// 128칸 캐시가 순환할 때에도 실제 drawImage 요청이 해당 페이지와 칸을 가리켜야 한다.
let pages = 0;
for (const [role, count] of Object.entries(counts)) {
  assert.equal(D.ink4[role].length, count, role);
  const pos = role === 'pitcher' ? 'P' : role === 'catcher' ? 'C' : 'SS';
  const items = gear.items(pos, role);
  assert(items.includes(id), role);
  for (let pic = 0; pic < count; pic++) {
    const file = 'assets/hunter269/hunter-' + role + '-' + (pic >> 8) + '.webp';
    if (pic % 256 === 0) {
      pages++;
      assert.deepEqual(loaded.get(file), [2048, Math.ceil(Math.min(256, count - pic) / 16) * 128], file);
    }
    const cell = dots.plain(seen.get(role + '/' + pic), false, 'user', {items});
    assert.deepEqual(cell?.copy, [file, (pic % 16) * 128, Math.floor((pic % 256) / 16) * 128, 128, 128, 0, 0, 128, 128], role + '/' + pic);
  }
}
assert.equal(loaded.size, pages);
console.log('v269 OK ·', Object.keys(native).length, 'motions ·', seen.size, 'DOT9 cells ·', pages, 'WebP pages · Hunter gear & lore');

// 원화 시간표와 화면 재생 시간은 분리되어 있다. 1배속과 구버전 복귀를 함께 검사한다.
const render = read('src/06-render.js');
const clock = vm.createContext({DOT9:{on:true}, gameSpeed:1, PACK_TIMELINE:dots.clips});
const hard = render.match(/const HARD_CEL_MS\s*=\s*\d+;/)[0];
const wall = render.match(/const DOT_CATCH_MS\s*=[\s\S]*?function actWallMs\([\s\S]*?\n\}/)[0];
vm.runInContext(hard+'\n'+wall,clock);
for(const dir of allDirs) {
  for(const name of ['fielder.catch','fielder.field']) {
    assert.equal(clock.actWallMs(name+'.'+dir,380),440);
  }
  assert.equal(clock.actWallMs('pitcher.pitch.'+dir,0),796);
  assert.equal(clock.actWallMs('fielder.sliding_catch.'+dir,520),636);
}
assert.equal(clock.actWallMs('batter.swing_back.BODY_RIGHT_HEAD_UP',0),1461);
assert.equal(clock.actWallMs('catcher.catch_back.BACK',0),440);
assert(clock.actWallMs('catcher.catch_back.BACK',0,.3)<440);
clock.DOT9.on=false;
assert.equal(clock.actWallMs('fielder.field.UP',380),680);
assert.equal(clock.actWallMs('catcher.catch_back.BACK',0),680);
console.log('v269 OK · 1× playback, fast catches and legacy timing');

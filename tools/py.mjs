#!/usr/bin/env node
/* py.mjs — 검증기를 **올바른 파이썬**으로 실행한다 (v215)
 *
 * [왜 생겼나] v215 파이프라인 점검에서 드러난 것 —
 *   package.json 의 모든 검증 스크립트가 `python3` 를 부르는데, 이 개발 기계에서는
 *     python3 → C:\Users\…\Local\Python\pythoncore-3.14-64\python.exe   (playwright 없음)
 *     python  → C:\Users\…\Programs\Python\Python314\python.exe          (playwright 있음)
 *   로 **서로 다른 인터프리터**다. 그래서 `npm test` 는 첫 브라우저 검증기에서
 *   `ModuleNotFoundError: No module named 'playwright'` 로 죽는다.
 *   이 프로젝트의 QA 기록은 전부 사람이 `python verify/...` 를 손으로 돌려 모은 것이었고,
 *   게이트 자체는 **한 번도 브라우저 검증기에 도달한 적이 없다.**
 *
 * [무엇을 하는가] 후보 인터프리터를 순서대로 시험해 **playwright 를 실제로 import 할 수
 *   있는** 첫 번째를 고른다. 없으면 그냥 존재하는 첫 번째로 실행해
 *   원래 오류(ModuleNotFoundError)가 그대로 드러나게 한다 — 조용히 건너뛰지 않는다.
 *
 * [v227 감사 — 선택 캐시] 사용자 지시: "작업에 지나치게 오랜 시간이 소요된다".
 *   게이트는 이 파일을 스크립트마다 새로 띄운다(npm run 이 각각 별도 프로세스라 환경변수로는
 *   선택을 물려줄 수 없다). 그래서 매번 후보를 처음부터 탐색했다 — 앞 후보가 playwright 없는
 *   기계에서는 스크립트당 파이썬을 두 번 이상 헛기동한다.
 *   → 고른 후보를 os.tmpdir() 의 작은 파일에 **6시간** 적어 둔다(키 = 후보 목록).
 *   → 캐시를 믿기 전에 그 후보가 **지금도 playwright 를 빨리 import 하는지** 한 번 확인한다
 *     (spawnSync timeout). 실패·시간 초과면 캐시를 버리고 예전처럼 전부 탐색한다.
 *   → 캐시에는 **후보 번호만** 적는다. 임시 폴더의 파일이 임의 명령을 실행시키지 못하게,
 *     읽은 값은 CANDIDATES 안의 항목과 정확히 같을 때만 쓴다.
 *   → playwright 없는 '존재만 하는' 폴백은 캐시하지 않는다(다음 판에 다시 찾아야 한다).
 *   강제로 다시 탐색하려면 캐시 파일(callup9-py-<키>.json, os.tmpdir())을 지우면 된다.
 *
 * [v227 감사 — 스크립트별 소요 시간] 52분 57초짜리 게이트 로그에 스크립트별 시각이 없어
 *   어느 단계가 시간을 먹는지 코드로 **추정**해야 했다. 자식이 끝나면 stderr 에 한 줄을 남긴다:
 *     [py.mjs] <script> <elapsed>s exit <code>
 *   종료코드는 예전과 똑같이 그대로 넘긴다(시그널 종료·기동 실패는 1).
 *
 * 사용:  node tools/py.mjs verify/play_feel.py 8940 300
 */
import { spawnSync as run } from 'node:child_process'
import { createHash } from 'node:crypto'
import { readFileSync, writeFileSync, renameSync, writeSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const args = process.argv.slice(2)
if (args.length === 0) {
  console.error('usage: node tools/py.mjs <script.py> [args...]')
  process.exit(2)
}

const CANDIDATES =
  process.platform === 'win32'
    ? [['py', ['-3']], ['python', []], ['python3', []]]
    : [['python3', []], ['python', []]]

const CACHE_TTL_MS = 6 * 60 * 60 * 1000 // 6시간
const VALIDATE_TIMEOUT_MS = 5000 // 캐시 확인용 import 는 이 안에 끝나야 '빨리' 다
const CACHE_KEY = createHash('sha1')
  .update(JSON.stringify([process.platform, CANDIDATES]))
  .digest('hex')
  .slice(0, 16)
const CACHE_FILE = join(tmpdir(), `callup9-py-${CACHE_KEY}.json`)

function works(cmd, pre, timeout) {
  const opts = { stdio: 'ignore', shell: false }
  if (timeout) opts.timeout = timeout
  const probe = run(cmd, [...pre, '-c', 'import playwright, sys; sys.exit(0)'], opts)
  return probe.status === 0
}
function exists(cmd, pre) {
  const probe = run(cmd, [...pre, '-c', 'pass'], { stdio: 'ignore', shell: false })
  return probe.status === 0
}

function readCache() {
  try {
    const c = JSON.parse(readFileSync(CACHE_FILE, 'utf8'))
    const i = c && c.i
    if (!Number.isInteger(i) || i < 0 || i >= CANDIDATES.length) return null
    if (JSON.stringify(c.cand) !== JSON.stringify(CANDIDATES[i])) return null
    const age = Date.now() - Number(c.t)
    if (!(age >= 0 && age < CACHE_TTL_MS)) return null
    return i
  } catch {
    return null // 없음·깨짐 — 탐색으로 간다
  }
}
function writeCache(i) {
  try {
    const tmp = `${CACHE_FILE}.${process.pid}.tmp`
    writeFileSync(tmp, JSON.stringify({ i, cand: CANDIDATES[i], t: Date.now() }))
    renameSync(tmp, CACHE_FILE)
  } catch {
    /* 캐시는 편의일 뿐 — 못 적어도 이번 선택으로 그대로 진행한다 */
  }
}

let pick = null
const cached = readCache()
if (cached !== null) {
  const [cmd, pre] = CANDIDATES[cached]
  // 캐시 시각은 갱신하지 않는다 — 6시간마다 한 번은 전체 탐색으로 우선순위를 다시 본다.
  try { if (works(cmd, pre, VALIDATE_TIMEOUT_MS)) pick = [cmd, pre] } catch { /* 탐색으로 */ }
}
if (!pick) {
  for (let i = 0; i < CANDIDATES.length; i++) {
    const [cmd, pre] = CANDIDATES[i]
    try { if (works(cmd, pre)) { pick = [cmd, pre]; writeCache(i); break } } catch { /* 다음 후보 */ }
  }
}
if (!pick) {
  for (const [cmd, pre] of CANDIDATES) {
    try { if (exists(cmd, pre)) { pick = [cmd, pre]; break } } catch { /* 다음 후보 */ }
  }
}
if (!pick) {
  console.error('python 을 찾지 못했다 — python3 / python / py -3 중 하나가 PATH 에 있어야 한다')
  process.exit(127)
}

const [cmd, pre] = pick
const t0 = process.hrtime.bigint()
const r = run(cmd, [...pre, ...args], { stdio: 'inherit', shell: false })
const code = r.status === null ? 1 : r.status
const sec = (Number(process.hrtime.bigint() - t0) / 1e9).toFixed(1)
const script = args[0] === '-m' && args.length > 1 ? `-m ${args[1]}` : args[0]
const line = `[py.mjs] ${script} ${sec}s exit ${code}\n`
// process.exit 직전이라 비동기 스트림 쓰기는 잘릴 수 있다 — fd 에 동기로 쓴다.
try { writeSync(2, line) } catch { try { process.stderr.write(line) } catch { /* 보고 실패는 무시 */ } }
process.exit(code)

// ESLint flat config (v9+)
// 이 프로젝트는 클래식 스크립트 7개가 전역 스코프를 공유한다(인라인 onclick 60곳 때문).
// 따라서 파일 간 상호 참조는 정상이며 no-undef 는 전역 목록으로 처리한다.
import globals from 'globals';

export default [
  {
    files: ['src/**/*.js', 'api.js'],
    languageOptions: {
      ecmaVersion: 2022,
      sourceType: 'script',
      globals: {
        ...globals.browser,
        // 파일 간 공유 전역 — src/*.js 는 로드 순서대로 한 스코프를 공유한다.
        // 새 전역을 추가하면 여기에도 등록해야 no-undef 가 안 뜬다.
        Api: 'readonly', CallupApi: 'readonly',   // G 는 02-state.js 에 선언돼 있어 등록하지 않는다
        DEMO_USER_FIXTURE: 'readonly',
      },
    },
    linterOptions: { reportUnusedDisableDirectives: true },
    rules: {
      // ── 실제로 문제가 있어 반드시 켜는 규칙 ──
      'no-empty': ['error', { allowEmptyCatch: false }],   // 빈 catch 10곳
      // vars:'local' — 최상위 함수/상수는 다른 파일이나 HTML 인라인 onclick 에서
      // 부르므로 파일 단위로는 '미사용'으로 보인다. 지역 변수만 검사한다.
      'no-unused-vars': ['warn', { vars: 'local', args: 'none', varsIgnorePattern: '^_' }],
      'no-undef': 'off',        // 전역 공유 구조상 파일 단위로는 판정 불가. 통합 후 켤 것.
      'no-redeclare': 'error',  // 분할 파일 간 중복 선언 방지 — 이건 실제 위험이다
      'no-fallthrough': 'error',
      'no-cond-assign': 'error',
      'no-constant-condition': ['error', { checkLoops: false }],
      'no-dupe-keys': 'error',
      'no-unreachable': 'error',
      eqeqeq: ['warn', 'smart'],
      'prefer-const': 'warn',
    },
  },
  { ignores: ['callup-nine-merged.html', 'assets/**', 'node_modules/**', 'shots/**'] },
];

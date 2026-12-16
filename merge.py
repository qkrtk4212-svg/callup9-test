#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
merge.py — game.html + src/*.js + api.js + assets/ 를 단일 callup-nine-merged.html 로 인라인.
- assets/asset_N.ext 참조를 data:<mime>;base64,... 로 치환
- <script src="src/NN-*.js"> 태그 묶음을 인라인 <script>...</script> 하나로 치환
- 폰트 woff2 는 data:font/woff2;base64 로 치환
"""
import base64, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(ROOT, "game.html")
JS   = os.path.join(ROOT, "src")   # v95: 분할 소스 디렉터리
ASSETS = os.path.join(ROOT, "assets")
OUT  = os.path.join(ROOT, "callup-nine-merged.html")

MIME = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".svg": "image/svg+xml",
    ".woff2": "font/woff2", ".woff": "font/woff",
    ".ttf": "font/ttf", ".otf": "font/otf",   # v229: 스포티한 무료 글꼴(TTF/OTF)도 인라인
    ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".wav": "audio/wav",
    ".json": "application/json",
}

def data_uri(path):
    ext = os.path.splitext(path)[1].lower()
    mime = MIME.get(ext, "application/octet-stream")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return "data:{};base64,{}".format(mime, b64)

def main():
    with open(HTML, "r", encoding="utf-8") as f:
        html = f.read()

    # 0) v144: styles/*.css 링크를 각자 자리에 <style> 로 되돌린다.
    #    개발 중에는 파일로 나눠 두고, 배포본에서는 원래 구조와 동일해진다.
    #    ★ 링크 위치가 곧 캐스케이드이므로 '있던 자리에' 그대로 넣는다(합치지 않는다).
    def _inline_styles(html_text):
        pat = re.compile(r'[ \t]*<link rel="stylesheet" href="(styles/[^"]+)">')
        found = [0]
        def sub(m):
            rel = m.group(1)
            with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
                css = f.read()
            # styles/ 기준의 ../assets/ 를 루트 기준으로 되돌린다
            css = css.replace("../assets/", "assets/")
            found[0] += 1
            return "<style>\n" + css + "\n</style>"
        out = pat.sub(sub, html_text)
        if found[0]:
            print("styles 인라인: %d개" % found[0])
        return out

    html = _inline_styles(html)

    # 0-b) 오디오 매니페스트를 배포본에 직접 심는다. 개발본은 fetch로 읽고,
    #      단일 file:// 배포본은 이 전역 객체를 읽으므로 동일 코드가 동작한다.
    audio_manifest = os.path.join(ASSETS, "audio", "manifest.json")
    if os.path.exists(audio_manifest):
        with open(audio_manifest, "r", encoding="utf-8") as f:
            audio_data = json.load(f)
        tag = "<script>window.CALLUP_AUDIO_MANIFEST=" + json.dumps(audio_data, ensure_ascii=False) + ";</script>\n"
        html = html.replace("</head>", tag + "</head>", 1)

    # 1) assets/ 아래 참조 전부 인라인
    #    url(assets/...) / src="assets/..." / src='assets/...'
    asset_files = {}
    for base, _dirs, files in os.walk(ASSETS):
        for fn in files:
            full = os.path.join(base, fn)
            rel = os.path.relpath(full, ASSETS).replace(os.sep, "/")
            asset_files[rel] = full

    # 가장 긴 경로부터 치환(부분일치 방지). audio/ 하위 디렉터리도 포함한다.
    for rel in sorted(asset_files.keys(), key=len, reverse=True):
        ref = "assets/" + rel
        if ref in html:
            uri = data_uri(asset_files[rel])
            html = html.replace(ref, uri)

    # 1-b) v89: api.js + 데모 픽스처 인라인
    #   단일 HTML(file://) 에서는 fetch('data/demo-user.json') 이 막히므로
    #   픽스처를 window.DEMO_USER_FIXTURE 로 미리 심어 둔다(api.js 가 폴백으로 읽는다).
    api_path = os.path.join(ROOT, "api.js")
    fixture_path = os.path.join(ROOT, "data", "demo-user.json")
    inline_head = ""
    if os.path.exists(fixture_path):
        with open(fixture_path, "r", encoding="utf-8") as f:
            fixture = json.load(f)
        inline_head += ("<script>window.DEMO_USER_FIXTURE="
                        + json.dumps(fixture, ensure_ascii=False) + ";</script>\n")
    if os.path.exists(api_path):
        with open(api_path, "r", encoding="utf-8") as f:
            api_js = f.read().replace("</script>", "<\\/script>")
        inline_head += "<script>\n" + api_js + "\n</script>"
        api_tag = re.compile(r'<script\s+src=["\']api\.js["\']\s*>\s*</script>')
        if api_tag.search(html):
            html = api_tag.sub(lambda m: inline_head, html, count=1)
        else:
            html = html.replace("</head>", inline_head + "\n</head>", 1)

    # 2) v95: 분할된 src/*.js 를 파일명 순서대로 이어붙인다.
    #    (클래식 스크립트라 로드 순서 = 의존 순서. 파일명 앞 번호가 그 순서다)
    src_dir = os.path.join(ROOT, "src")
    parts = sorted(f for f in os.listdir(src_dir) if f.endswith(".js"))
    js = "\n;\n".join(
        open(os.path.join(src_dir, f), "r", encoding="utf-8").read() for f in parts)
    print("  src 병합:", ", ".join(parts))
    for rel in sorted(asset_files.keys(), key=len, reverse=True):
        ref = "assets/" + rel
        if ref in js:
            js = js.replace(ref, data_uri(asset_files[rel]))
    # </script> 가 JS 안에 있으면 깨지므로 분리 이스케이프
    js_safe = js.replace("</script>", "<\\/script>")
    # v95: <script src="src/NN-*.js"> 태그 묶음 전체를 인라인 스크립트 하나로 치환
    script_tag = re.compile(
        r'(?:<script\s+src=["\']src/[0-9]{2}-[^"\']+\.js["\']\s*>\s*</script>\s*)+')
    repl = "<script>\n" + js_safe + "\n</script>"
    if script_tag.search(html):
        html = script_tag.sub(lambda m: repl, html, count=1)
    else:
        # fallback: </body> 직전 삽입
        html = html.replace("</body>", "<script>\n" + js_safe + "\n</script>\n</body>", 1)

    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)

    # 잔여 참조 검증
    leftover = len(re.findall(r'assets/[A-Za-z0-9_.\-/]+', html))
    # v173: 이전 버전 디렉터리가 프로젝트 안에 중첩되면 배포 ZIP 이 두 배로 부푼다.
    #   (v169·v172 에서 실제로 발생 — cp -r 대상이 이미 존재하면 안으로 복사된다)
    #   빌드 시점에 잡아 패키징 전에 알린다.
    _nested = [d for d in os.listdir(ROOT)
               if os.path.isdir(os.path.join(ROOT, d)) and re.match(r'^callup-nine-v\d+', d)]
    if _nested:
        print("WARNING: 중첩 디렉터리 발견 →", ", ".join(_nested))
        print("         패키징 전에 제거하십시오: rm -rf " + " ".join(_nested))

    print("merged written:", OUT)
    print("size bytes:", os.path.getsize(OUT))
    print("leftover asset refs:", leftover)

    if leftover:
        # ⚠ v215 [파이프라인 점검]: 예전에는 경고만 찍고 **종료코드 0** 이었다.
        #   `npm test` 는 `npm run build && …` 로 시작하므로, 에셋 하나를 인라인하지 못해도
        #   빌드가 초록으로 지나가고 그 뒤 49단계가 전부 통과한 뒤,
        #   **assets 폴더 없이는 죽는 단일 HTML** 이 사용자에게 나간다.
        #   빌드가 실패를 알릴 수 없으면 게이트의 첫 단계가 아무것도 지키지 못한다.
        print("FAIL: 잔여 asset 참조 %d건 — 납품본이 외부 파일에 의존한다" % leftover,
              file=sys.stderr)
        sys.exit(1)
    if _nested:
        # 중첩 디렉터리도 마찬가지다 — 경고만으로는 패키지가 두 배가 된 채 나간다.
        print("FAIL: 중첩 버전 디렉터리 — 패키징 전에 제거하십시오", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()

# 게임 연결 안내

## v251 단일 파일용

원본 게임은 배포팩에 넣지 않았다. v251 원본이 있으면 압축을 풀고 폴더에서 아래 명령을 실행한다. Python 3.9 이상과 표준 라이브러리만 사용한다. 경로는 로컬 환경에 맞춘다.

```powershell
python -B build_v251.py "C:\CALLUP9\release\callup-nine-v251.html" "callup-nine-v251-hair80.html"
```

출력은 별도의 HTML이다. 입력 파일, 기존 출력 파일, 게임 저장 데이터를 덮어쓰지 않는다. 기준 원본의 SHA-256은 `8a189544baa2bdecfb2447e14ce8489fe073b82bf01128acca1a4081829ba77d`이다. 배포 버전이 다르면 아래 소스 연결 절차로 합친다. 출력에는 원본 게임 전체가 들어가므로 30MB를 넘는다. 다른 개발자에게는 얼굴팩 ZIP만 전달할 수 있다.

## 여러 소스 파일을 사용하는 프로젝트

1. 기존 V8.5 선수 팩과 가림 기준이 동일한지 확인한다. `faces.json`의 actions에는 프레임 접두사, 원본 시트 이름, 키 순서와 각 재생 시간이 있다. 게임에 이미 있는 파랑·빨강 시트를 재사용한다.
2. `runtime.js`, `adapter.js`를 순서대로 불러온다. `build_v251.py`의 inline 함수는 클럽별 머리 시트 8장을 data URL로 묶는다. 별도 웹 서버에서 읽을 때는 JSON의 clubs[].atlas를 JSON 기준 절대 URL로 해석한 배열을 atlasUrls에 넣는다. 자바스크립트 실행 전에 faces.json이 생성돼 있어야 한다.
3. 렌더러 시작 시 한 번만 초기화한다. `c9FaceKit`이 아직 없거나 등록되지 않은 카드이면 공용 셀을 유지한다.

```js
let c9FaceKit = null;
const c9FaceLoad = FieldFaces.load(faceData).then(lib => {
  c9FaceKit = LeagueFaces.bind(lib);
});
```

4. 카드가 바뀔 때마다 `roster_hook.py`의 c9BindRoster를 외형 액터와 카드에 대해 실행한다. 포지션 ID와 카드 ID를 분리한다. 선수 이름 문자열과 카드 능력치는 매칭 키로 쓰지 않는다. 타자 교체, 자동 진행, 번트, 투수 교체, 진루와 도루, 주자 복제 때도 새 개체에 카드 ID를 인계한다. 빈 자리에는 null을 넘겨 이전 카드 ID를 지운다.
5. drawSprite에서 기존 팀 색상 텍스처와 프레임을 확정한 후 표시 직전에 아래처럼 교체한다. 물리, 위치, 카메라, 배율, 공과 충돌 판정에는 원래 프레임 정보를 유지한다.

```js
const cardCell = c9FaceKit?.cell(im, fr, pose.id, c9RosterId(a, role));
c9DrawPlayerCell(ctx, cardCell?.image ?? im, cardCell?.frame ?? fr,
                 dx, dy, g, _lblView?.z || 1);
```

| 경기 대상 | 카드 연결 |
|---|---|
| 투수 | 현재 투수 카드와 교체된 투수 카드 |
| 포수, 유격수, 중견수, 1루수 | 수비 덱 타자 카드 배열의 0, 1, 2, 3번 |
| 타석, 주자와 임시 주자 | 출전 타자 또는 주자의 원래 카드 |
| 2루수, 3루수, 좌익수, 우익수 | 포지션만 있는 자리이므로 공용 얼굴 |
| 사용자 생성 캐릭터와 미등록 ID | 기존 표시 방식 유지 |

## 머리 시트 규격

구단별 PNG는 640×1280이다. 한 줄은 선수 한 명, 각 칸은 128×128이다. 위에서부터 clubs[].playerIds 순이며 왼쪽부터 DOWN, DOWN-RIGHT, RIGHT, UP-RIGHT, UP이다. 나머지 세 방향은 대응하는 머리의 좌표만 반사한다. 표정과 머리카락은 기본 5장의 그림에 들어 있고, 동작별로 플레이어의 외형 이미지를 다시 저장하지 않는다. 머리 전체를 최상단에 복사하면 모자, 마스크, 배트와 손이 가려지므로 가림 좌표를 반드시 사용한다.

실제 얼굴 변경은 해당 프레임에서 노출된 머리에 적용한다. 개정판은 기존 좌표에 더해 두 가지 데이터를 사용한다.

- `cuts`는 각 카드의 옆머리와 뒷머리 유형이다. `edge`는 프레임별로 노출된 머리 끝을 정리하는 공통 좌표다. 선수별 동작 그림을 추가로 저장하지 않는다. 키에 해당하는 값이 없으면 기존 윤곽을 쓴다. Base64로 저장한 16비트 빅엔디언 값에서 하위 14비트는 셀 내 위치, 0x4000 비트는 테두리 표시다. 테두리는 진한 남색으로, 제거 대상은 완전 투명으로 처리한다.
- `aperture`는 UP의 모자 뒤 조절띠 위에 드러나는 머리의 두 가지 명암 위치다. `tones`에서 카드별로 어두운 색과 밝은 색을 가져온다. 검수용 이전 버전 머리 시트는 게임에 넣지 않는다.

 공통 좌표는 기준 방향 648개이며 반대 방향에도 재사용한다. 텍스처와 카드, 프레임이 모두 같을 때만 셀을 재사용하고 최근 72개를 캐시한다. 원본 게임에서 동작, 장비나 가림 순서를 변경하면 해당 동작의 좌표를 다시 확인한다.

## 얼굴 수정

`identity.js`와 `pixels.js`를 차례로 불러오면 `HeadArt.make(originalRGBA, directionIndex, cardId)`로 머리 한 칸을 다시 생성할 수 있다. originalRGBA는 faces.json의 base[directionIndex] PNG를 128×128로 디코딩한 ImageData.data 값이다. 수정된 RGBA를 해당 구단 PNG의 대응 칸에 저장한 뒤 빌드한다. 원본을 유지하면서 보이는 얼굴만 바꾸려면 알파는 그대로 두고 모자, 머리 외곽과 접합하는 자리를 먼저 확인한다.



헤어스타일을 변경하면 identity.js의 HairCards 설정, 구단 PNG 및 faces.json의 cuts와 tones 값을 함께 갱신한다. HeadArt.make를 실행한 뒤 RosterArt[id].cut.family와 RosterArt[id].cut.patch에서 두 값을 읽을 수 있다. 본체 게임 파일은 그대로 두고 별도 이름으로 빌드한다.

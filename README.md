# 라디오 편성표 앱

지역 공동체라디오 SoneFM 96.3에서 실제로 쓰고 있는 **월간 편성표 데스크톱 앱**(Windows)입니다. 엑셀로 손수 만들던 편성표를 대신합니다.

![2027년 6월 편성표](docs/images/schedule.png)

> 이 저장소의 프로그램 이름·편성·회차는 모두 **가상 데이터**입니다. 실제 방송국 데이터는 넣지 않았습니다.

## 어떤 문제를 풀었나

방송국은 매일 06~22시, 하루 17칸을 채웁니다. 한 달이면 500칸이 넘고, 칸마다 "이 방송이 몇 화인지"를 적어야 합니다. 엑셀에서는 결방이 한 번 생기면 그 뒤 회차와 재방 회차를 모두 손으로 고쳐야 합니다. 같은 내용을 방송일지와 월간 보고서에도 다시 옮겨 적습니다.

## 무엇을 하나

- **한 달 편성 만들기**: 프로그램의 요일·시각·주기(매주, 격주, 매월 n째 주 등)를 등록해 두면 한 달을 채웁니다.
- **회차 자동 계산**: 결방·교체·특집을 넣으면 뒤 회차와 재방 회차가 따라 바뀝니다.
- **검증**: 빈칸처럼 확인할 것을 화면 오른쪽에 모아 보여 줍니다.
- **문서 만들기**: 편성표 엑셀, 방송일지(xlsx), 방송실시결과 보고서(hwpx)를 같은 데이터에서 만듭니다.
- **비치용 편성표 이미지**: 버튼 한 번으로 그 달 첫째 주 편성표를 방송국 양식 그림 한 장으로 만듭니다.
- **월 상태**: 작성 중 → 확정 → 마감. 마감한 달은 잠깁니다.

| 칸을 눌러 결방·교체·특집 처리 | 프로그램과 편성 자리 관리 |
|---|---|
| ![칸 메뉴](docs/images/cell.png) | ![프로그램 화면](docs/images/programs.png) |

<img src="docs/images/week-image.png" alt="비치용 주간 편성표 이미지" width="520">

## 만들면서 내린 판단

- **회차는 저장하지 않고 읽을 때 계산합니다.** 저장하면 결방 하나에 뒤의 값이 모두 틀어집니다. 대신 실제로 나간 본방 수를 세면 항상 맞습니다.
- **서버도 계정도 없이 PC 한 대에서 돌아갑니다.** 개발자가 떠나도 계속 쓸 수 있어야 했습니다. 데이터는 SQLite 파일 하나이고, 실행할 때마다 자동으로 백업합니다.
- **기존 엑셀·한글 양식을 그대로 냅니다.** 받는 쪽의 일하는 방식을 바꾸지 않기 위해서입니다.
- **비개발자용 문서를 함께 둡니다.** [사용법](docs/인수인계_사용법.md)과 [문제 해결](docs/인수인계_문제해결.md)이 있습니다.

## 가상 데이터

처음 실행하면 `seed/schedule_seed.db`를 복사해 시작합니다. 2027년 1~12월(과 2026년 12월)이 빈칸 없이 채워져 있고 결방·교체·특집·개편도 들어 있습니다. `python tools/make_demo_data.py`로 다시 만들 수 있습니다.

## 기술

Python 3.12, pywebview, SQLite, Vue 3 + Vite, openpyxl, pytest. Claude Code로 개발했습니다.
요구사항과 결정 기록은 [PLAN.md](PLAN.md), 작업 규칙은 [CLAUDE.md](CLAUDE.md), 시각 디자인은 [DESIGN.md](DESIGN.md), 명령줄 연동은 [PLATFORM.md](PLATFORM.md)에 있습니다.

---

# 개발자용

## 준비 (최초 1회)

먼저 저장소를 내려받고 그 폴더에서 실행합니다. Node.js와 Edge WebView2 런타임이 필요합니다.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd frontend
npm install
npm install-scripts approve esbuild   # npm 11+ 에서 esbuild 설치 스크립트 허용
```

## 실행

```powershell
# 화면 빌드 (결과: frontend/dist/index.html 한 파일)
cd frontend; npm run build; cd ..

# 앱 실행
python app/main.py

# 개발 모드: 터미널 두 개
cd frontend; npm run dev          # 1) Vite 개발 서버 (localhost:5173)
python app/main.py --dev          # 2) 앱이 개발 서버를 로드, 개발자 도구 사용 가능
```

## 설치 파일 만들기 (배포)

```powershell
# 0) 아이콘 (로고가 바뀌었을 때만): design/의 로고 → packaging/icon.ico
python packaging/make_icon.py

# 1) 화면 빌드
cd frontend; npm run build; cd ..

# 2) 실행 파일 (onedir) → dist/SoneFM/SoneFM.exe
pyinstaller packaging/sonefm.spec --noconfirm

# 3) 설치 파일 → packaging/Output/SoneFM편성표_Setup.exe
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" packaging\installer.iss
```

- 버전을 올릴 때는 `app/__init__.py`의 `APP_VERSION`과 `packaging/installer.iss`의 `AppVersion`을 같이 바꾼다. `AppId`는 절대 바꾸지 않는다(바꾸면 업데이트가 아니라 별개 프로그램으로 설치됨).
- `installer.iss`는 UTF-8 **BOM 포함**으로 저장해야 한글이 깨지지 않는다.
- 데이터는 exe 안이 아니라 `문서\SoneFM`에 있으므로 설치·업데이트·제거해도 남는다.
- 실행 확인: 로그 `문서\SoneFM\logs\app.log`에 `화면 열림: {"bridge":true,...}`가 찍히면 화면과 Python 연결이 정상.

## 테스트

```powershell
pytest -q
```

## 구조 요약

| 경로 | 역할 |
|---|---|
| `app/main.py` | pywebview 진입점 |
| `app/api.py` | 화면에 노출하는 함수 (`window.pywebview.api.*`) |
| `app/config.py` | 경로·`config.json` (DB 위치, 백업 폴더, 백업 보관 개수) |
| `app/startup.py` | 시작 순서: 백업 → 마이그레이션 → 오래된 백업 정리 |
| `app/db/` | 연결, 마이그레이션 (`migrations/NNNN_*.sql`, `PRAGMA user_version`) |
| `app/repository/` | SQL은 여기서만 |
| `app/domain/` | 비즈니스 규칙 (순수 함수, pytest) |
| `app/services/` | 요청 흐름: 검증 → 저장 → 변경 기록. 결과는 `{ok, errors}` 형식 |
| `frontend/src/styles/tokens.css` | DESIGN.md 디자인 토큰. 컴포넌트는 이 변수만 쓴다 |
| `frontend/` | Vue 3 + Vite. `vite-plugin-singlefile`로 HTML 한 파일로 빌드해 `file://`로 로드 (로컬 서버 없음) |

## 데이터 위치

- DB: `%USERPROFILE%\Documents\SoneFM\data\schedule.db`
- 백업: `%USERPROFILE%\Documents\SoneFM\backups\`
- 로그: `%USERPROFILE%\Documents\SoneFM\logs\app.log`
- 부트스트랩 설정: `%USERPROFILE%\Documents\SoneFM\config.json`
- 테스트는 `SONEFM_HOME` 환경변수로 임시 폴더를 쓴다.

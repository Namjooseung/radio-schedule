<div align="center">

<img src="app/templates/logo.png" alt="SoneFM 96.3MHz" width="200">

# 라디오 편성표

**엑셀로 하나하나 치던 라디오 편성표를 대신하는 Windows 프로그램**

지역 공동체라디오 SoneFM 96.3에서 실제로 쓰고 있습니다.

### [⬇ 설치 파일 내려받기](https://github.com/Namjooseung/radio-schedule/releases/latest/download/RadioSchedule_Setup.exe)

Windows 10/11 · 약 19MB · 관리자 권한과 회원가입 필요 없음

[설치](#설치) · [3분 체험](#3분-체험) · [주요 기능](#주요-기능) · [자주 묻는 질문](#자주-묻는-질문) · [개발자용](#개발자용)

</div>

![2027년 6월 편성표 화면](docs/images/schedule.png)

> 화면과 설치 파일에 들어 있는 프로그램 이름·편성·회차는 모두 **가상 데이터**입니다.

## 왜 만들었나

방송국은 매일 06시부터 22시까지 17칸, 한 달이면 500칸이 넘는 편성표를 채웁니다. 칸마다 "이 방송이 몇 화인지"도 적어야 합니다.

| 엑셀로 할 때 | 이 프로그램으로 |
|---|---|
| 프로그램 이름과 회차를 한 칸씩 입력 | 요일·시각·주기를 등록해 두면 한 달이 채워짐 |
| 결방이 생기면 뒤 회차와 재방 회차를 손으로 고침 | 결방을 누르면 뒤 회차가 자동으로 다시 계산됨 |
| 편성표를 보며 방송일지와 보고서에 옮겨 적음 | 같은 데이터에서 버튼으로 문서를 만듦 |

## 설치

1. **[RadioSchedule_Setup.exe](https://github.com/Namjooseung/radio-schedule/releases/latest/download/RadioSchedule_Setup.exe)** 를 내려받아 더블클릭합니다.
2. "Windows의 PC 보호" 파란 창이 뜨면 **추가 정보 → 실행**을 누릅니다. 유료 서명을 하지 않은 프로그램에 뜨는 안내입니다.
3. **다음 → 설치**를 누릅니다.
4. 바탕화면이나 시작 메뉴의 **SoneFM 편성표**를 엽니다.

처음 열면 2026년 12월부터 2027년 12월까지 가상 편성이 채워져 있어 바로 눌러 볼 수 있습니다.

| | |
|---|---|
| **필요한 것** | Windows 10/11, Microsoft Edge와 WebView2 런타임(대부분 이미 있음, 없으면 설치할 때 안내) |
| **업데이트** | 새 설치 파일을 그대로 실행합니다. 편성 데이터는 남습니다. |
| **제거** | Windows 설정 → 앱 → **SoneFM 편성표** → 제거. 데이터까지 지우려면 `문서\SoneFM` 폴더도 지웁니다. |

## 3분 체험

1. **편성표**에서 달을 고르고 아무 칸이나 누릅니다.
2. 본방 칸에서 **결방**을 눌러 보세요. 그 뒤 회차가 따라 바뀝니다. **되돌리기**로 원래대로 돌릴 수 있습니다.
3. **편성표 이미지 생성**을 누르면 그 달 첫째 주 편성표가 그림 한 장으로 저장됩니다.
4. 왼쪽 **방송일지**에서 달을 고르고 **방송일지 만들기**를 누르면 하루 한 장씩 정리된 엑셀이 나옵니다.

## 주요 기능

### 칸을 눌러 결방·교체·특집 처리

바뀐 내용에 맞춰 본방과 재방 회차를 다시 계산합니다. 누가 봐도 알 수 있게 원래 편성과 변경 기록을 함께 남깁니다.

<img src="docs/images/cell.png" alt="칸을 눌러 연 메뉴: 교체, 특집, 결방, 송출 파일 상태" width="650">

### 프로그램을 한 번 등록하면 매달 자동 편성

매주, 격주, 매월 n째 주 같은 주기와 본방·재방 자리를 등록합니다. 개편은 적용 날짜로 나눠 지난 편성이 바뀌지 않습니다.

<img src="docs/images/programs.png" alt="프로그램 정보와 편성 자리를 등록하는 화면" width="800">

### 버튼 하나로 편성표 이미지 생성

그 달 첫째 주 편성표를 홈페이지나 게시판에 바로 쓸 수 있는 그림으로 만듭니다.

<img src="docs/images/week-image.png" alt="자동으로 만든 주간 편성표 이미지" width="480">

### 그 밖에

- **문서 만들기**: 편성표(xlsx), 방송일지(xlsx), 방송실시결과 보고서(hwpx)
- **검증**: 빈칸처럼 확인할 것을 한곳에 모아 보여 줌
- **월 상태**: 작성 중 → 확정 → 마감. 마감한 달은 잠김
- **자동 백업**: 실행할 때마다 데이터를 백업
- **여러 PC에서 쓰기**: 구글 드라이브 데스크톱 폴더로 편성 파일을 보내고 가져옴

## 만들면서 내린 판단

- **회차는 저장하지 않고 계산합니다.** 저장해 두면 결방 하나에 뒤의 값이 모두 틀어집니다. 실제로 나간 본방 수를 세어 구합니다.
- **서버를 두지 않았습니다.** 직원이 모두 비개발자라, 만든 사람이 떠난 뒤에도 PC만으로 돌아가야 했습니다.
- **빈 편성표는 드라이브로 보내지 못하게 막았습니다.** 새 PC의 빈 데이터가 정상 편성을 덮어쓴 사고를 겪은 뒤 넣었습니다. 덮어쓰기 전에는 기존 파일도 백업합니다.
- **쓰던 엑셀·한글 양식을 그대로 냅니다.** 문서를 받는 쪽은 일하는 방식을 바꾸지 않아도 됩니다.

## 자주 묻는 질문

**데이터는 어디에 저장되나요?**
내 PC의 `문서\SoneFM\data\schedule.db` 파일 하나에 저장됩니다. 직접 드라이브 폴더를 지정하지 않으면 밖으로 보내지 않습니다.

**인터넷이 없어도 되나요?**
네. 편성, 문서, 이미지 만들기 모두 인터넷 없이 됩니다.

**문제가 생기면 어떻게 하나요?**
비개발자용 [사용법](docs/인수인계_사용법.md)과 [문제 해결](docs/인수인계_문제해결.md) 문서를 보세요.

## 개발자용

Python 3.12 · pywebview · SQLite · Vue 3 + Vite · openpyxl · pytest

요구사항과 결정 기록은 [PLAN.md](PLAN.md), 시각 디자인은 [DESIGN.md](DESIGN.md), 명령줄 사용은 [PLATFORM.md](PLATFORM.md)에 있습니다.

### 소스에서 실행

Git, Python 3.12, Node.js가 필요합니다. PowerShell에서 실행합니다.

```powershell
git clone https://github.com/Namjooseung/radio-schedule.git
cd radio-schedule
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

cd frontend
npm install
npm run build
cd ..

.venv\Scripts\python app/main.py      # 앱 실행
.venv\Scripts\python -m pytest -q     # 테스트
```

npm 11 이상에서 esbuild 설치 스크립트가 막히면 `frontend` 폴더에서 `npm install-scripts approve esbuild`를 실행합니다.

<details>
<summary><b>개발 모드 (화면 자동 새로고침)</b></summary>

```powershell
# 개발 모드: 터미널 두 개
cd frontend; npm run dev          # 1) Vite 개발 서버 (localhost:5173)
.venv\Scripts\python app/main.py --dev          # 2) 앱이 개발 서버를 로드, 개발자 도구 사용 가능
```

</details>

<details>
<summary><b>설치 파일 만들기</b></summary>

```powershell
# 0) 아이콘 (로고가 바뀌었을 때만): design/의 로고 → packaging/icon.ico
.venv\Scripts\python packaging/make_icon.py

# 1) 화면 빌드
cd frontend; npm run build; cd ..

# 2) 실행 파일 (onedir) → dist/SoneFM/SoneFM.exe
.venv\Scripts\pyinstaller packaging/sonefm.spec --noconfirm

# 3) 설치 파일 → packaging/Output/SoneFM편성표_Setup.exe
& "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe" packaging\installer.iss
```

- 버전을 올릴 때는 `app/__init__.py`의 `APP_VERSION`, `packaging/installer.iss`의 `AppVersion`, `sonefm-app.json`의 `version`을 같이 바꾼다. `AppId`는 절대 바꾸지 않는다(바꾸면 업데이트가 아니라 별개 프로그램으로 설치됨).
- `installer.iss`는 UTF-8 **BOM 포함**으로 저장해야 한글이 깨지지 않는다.
- 데이터는 exe 안이 아니라 `문서\SoneFM`에 있으므로 설치·업데이트·제거해도 남는다.
- 실행 확인: 로그 `문서\SoneFM\logs\app.log`에 `화면 열림: {"bridge":true,...}`가 찍히면 화면과 Python 연결이 정상.

</details>

<details>
<summary><b>폴더 구조</b></summary>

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

</details>

<details>
<summary><b>데이터 위치</b></summary>

- DB: `%USERPROFILE%\Documents\SoneFM\data\schedule.db`
- 백업: `%USERPROFILE%\Documents\SoneFM\backups\`
- 로그: `%USERPROFILE%\Documents\SoneFM\logs\app.log`
- 부트스트랩 설정: `%USERPROFILE%\Documents\SoneFM\config.json`
- 테스트는 `SONEFM_HOME` 환경변수로 임시 폴더를 쓴다.

</details>

<details>
<summary><b>가상 데이터</b></summary>

데이터 파일이 없는 PC에서 처음 실행하면 `seed/schedule_seed.db`를 복사해 시작합니다. `.venv\Scripts\python tools/make_demo_data.py`로 다시 만들 수 있습니다.

</details>

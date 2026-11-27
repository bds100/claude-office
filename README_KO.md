# 단골병원 홍보팀 사무실 (Claude Office Visualizer 수정본)

[paulrobello/claude-office](https://github.com/paulrobello/claude-office)(MIT)를 바탕으로 조금 고친 버전입니다.
Claude Code 메인 에이전트가 사장 자리에, 서브에이전트가 직원 책상에 앉아 일하는 모습을 실시간으로 보여줍니다.

## 가장 쉬운 방법: 포터블 버전 (설치 없음)

1. [Releases](https://github.com/bds100/claude-office/releases)에서 `DanggolOffice-windows.zip`을 내려받아 원하는 곳에 압축을 풉니다.
2. 폴더 안의 `DanggolOffice.exe`를 더블클릭합니다.
   - 처음 실행하면 Claude Code 설정에 훅을 자동으로 등록하고(기존 설정은 `settings.json.before-danggol-office`로 백업), 브라우저에 사무실 화면을 엽니다.
   - 까만 창이 서버입니다. 이 창을 닫으면 사무실이 꺼집니다.
3. 그다음부터 그 PC에서 하는 Claude Code 작업이 사무실에 나타납니다. 데이터는 폴더 안 `data/`에만 저장됩니다.

- 필요한 것: Claude Code만 있으면 됩니다. Python·Node.js 설치는 필요 없습니다.
- 폴더를 다른 곳으로 옮기면 exe를 한 번 다시 실행하세요. 훅 경로를 새 위치로 고칩니다.
- 훅을 빼려면 명령 창에서 `DanggolOffice.exe uninstall` 을 실행합니다.
- 서명되지 않은 exe라 Windows가 "알 수 없는 게시자" 경고를 띄울 수 있습니다. "추가 정보 → 실행"을 누르면 됩니다.
- 포터블 버전을 직접 만들려면: `cd frontend && npm run build` 후 `cd portable && ..\backend\.venv\Scripts\pyinstaller DanggolOffice.spec --noconfirm` (backend 환경에 `pyinstaller`와 `../hooks` 설치 필요)

## 원본과 다른 점

- 포터블 실행기(`portable/`): 서버와 화면을 exe 하나로 띄우고, 창 없이 도는 `office-hook.exe`가 Claude Code 신호를 받습니다.
- 한글 경로(예: `D:\AI프로젝트`)가 들어간 작업에서 실시간 화면이 멈추던 문제를 고쳤습니다. (`backend/app/core/connection_manager.py`, `portable/hook_entry.py`)
- 화면 파일(HTML/JS/그림)은 키 없이 열리고, 데이터(`/api/`)는 계속 접속 키로 보호합니다. (`backend/app/api/middleware.py`)

- 홍보팀 서브에이전트(`youtube-planner`, `script-writer`, `medical-ad-reviewer` 등 9종)가 들어오면 영어 별명 대신 한글 이름(영상기획, 대본작가, 광고검수 …)으로 표시합니다. (`backend/app/core/summary_service.py`)
- 브라우저 탭 제목을 "단골병원 홍보팀 사무실"로 바꿨습니다.
- Windows에서 `localhost`가 IPv6로 먼저 잡혀 연결이 안 되는 문제 때문에, 화면을 `127.0.0.1`로 열 수 있게 했습니다. (`frontend/next.config.ts`)

## Windows에서 실행하기 (make 없이)

필요한 것: Git, Node.js 20+, Python(아무 버전) — 나머지는 아래 명령으로 설치합니다.

```powershell
python -m pip install --user uv
python -m uv python install 3.13
git clone https://github.com/bds100/claude-office.git
cd claude-office
cd backend;  python -m uv sync --python 3.13; cd ..
cd hooks;    python -m uv sync --python 3.13; python -m uv tool install --force -p 3.13 .; cd ..
cd frontend; npm install; cd ..
```

접속 키를 하나 정해 두 곳에 넣습니다.

- `backend/.env` → `CLAUDE_OFFICE_API_KEY=<키>`
- `%USERPROFILE%\.claude\claude-office-config.env` →
  ```
  CLAUDE_OFFICE_API_KEY="<키>"
  CLAUDE_OFFICE_API_URL="http://127.0.0.1:8000/api/v1/events"
  ```

Claude Code에 훅 연결 (기존 `settings.json`은 `settings.json.bak`으로 백업됩니다):

```powershell
cd hooks
python -m uv run -p 3.13 manage_hooks.py install --hook-cmd "$env:USERPROFILE/.local/bin/claude-office-hook.exe"
```

서버 두 개를 각각 켭니다.

```powershell
cd backend;  python -m uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend; npx next dev -H 127.0.0.1 -p 3000
```

브라우저에서 `http://127.0.0.1:3000/?token=<키>` 를 엽니다.

## 주의

- 화면에는 Claude가 읽고 쓰는 파일 경로와 작업 내용이 그대로 나옵니다. 서버를 인터넷에 열지 마세요.
- 훅을 빼려면 `hooks` 폴더에서 `python -m uv run -p 3.13 manage_hooks.py uninstall` 을 실행합니다.

# 단골병원 홍보팀 사무실 (Claude Office Visualizer 수정본)

[paulrobello/claude-office](https://github.com/paulrobello/claude-office)(MIT)를 바탕으로 조금 고친 버전입니다.
Claude Code 메인 에이전트가 사장 자리에, 서브에이전트가 직원 책상에 앉아 일하는 모습을 실시간으로 보여줍니다.

## 원본과 다른 점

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

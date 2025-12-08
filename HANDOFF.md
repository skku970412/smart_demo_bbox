# Handoff Notes

## 현재 상태
- 백엔드: FastAPI 스켈레톤 (REST: 영상/세션/모델, WS: 랜덤 모의 스트림). 경로 `backend/main.py`, 패키지 루트 `backend`.
- 프론트: React+Vite+TS 멀티 페이지. 데모 모드 기본 활성화(`VITE_DEMO=true`), `/live/demo`에서 동영상/백엔드 없이 랜덤 박스 표시.
- 실행 스크립트:
  - `run_front.ps1`: 프론트만 데모 모드로 실행. 같은 콘솔에서 Ctrl+C로 중단.
  - `run_all.ps1`: 백엔드/프론트 Job 실행. `Get-Job`, `Receive-Job -Id`, `Stop-Job`으로 제어.
- Vite 5.4.11로 내렸음 (Node 20.11 호환). `npm run build` 통과 확인.

## 남은 작업 / 개선 아이템
1) 실제 AI 서버 연동
   - `/ws/inference/{session_id}`에서 AI 서버 WebSocket 혹은 gRPC 스트림 받아 프록시.
   - 세션 생성 시 AI 서버 `/ai/start` 호출 로직 추가.
   - 세션/모델 메타데이터 DB나 캐시로 관리 검토.
2) 비디오 메타데이터
   - `data/videos` 파일에 대해 duration/resolution 추출(OpenCV/ffprobe).
3) 에러/상태 표시
   - 프론트에서 WS 연결/끊김 상태, 백엔드 오류 메시지 UI 추가.
4) 배포 스크립트
   - Dockerfile 분리(backend, frontend), Nginx 리버스 프록시 설정.
5) 테스트
   - 백엔드: FastAPI 테스트 클라이언트로 REST/WS 단위 테스트 추가.
   - 프론트: 기본 컴포넌트/라우팅 테스트(Vitest/RTL) 추가.

## 환경 변수
- 프론트: `VITE_API_BASE`, `VITE_WS_BASE`, `VITE_DEMO`(기본 true).
- 백엔드: `APP_DATA_DIR`, `APP_VIDEO_DIR`, `APP_AI_SERVER_URL` (pydantic-settings).

## 참고
- 클래스 팔레트: `src/pages/Live.tsx` 내 `fallbackClasses`/`palette`.
- 인코딩: 스크립트는 ASCII로 작성, PowerShell 한글 출력은 콘솔 코드페이지에 따라 깨질 수 있음.

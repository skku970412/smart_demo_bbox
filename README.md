# Small Object Demo (Frontend/Backend)

프론트/백엔드/데모 실행 방법 요약입니다.

## 빠른 실행

- 프론트 전용 데모: `powershell -ExecutionPolicy Bypass -File .\run_front.ps1`
  - `VITE_DEMO=true` 상태로 실행되며 백엔드/동영상 없이도 UI와 오버레이를 볼 수 있습니다.
  - 같은 콘솔에 로그가 흐르고 `Ctrl+C`로 종료.

- 백엔드+프론트 동시 실행(필요 시): `powershell -ExecutionPolicy Bypass -File .\run_all.ps1`
  - 별도 PowerShell Job으로 백엔드/프론트를 띄웁니다. 자동으로 `VITE_DEMO=false`로 실행해 실제 백엔드/비디오를 조회합니다.
  - `Get-Job`, `Receive-Job -Id <ID> -Keep`, `Stop-Job -Id <ID>`로 관리.
- 리눅스/맥 bash: `./run_all.sh`
  - 실행 전에 `backend/scripts/downscale_videos.py`로 mp4를 최대 640px(긴 변 기준)로 자동 리사이즈하고, 이어서 `backend/scripts/prepare_videos.py`로 메타데이터/사전 추론 캐시를 생성합니다.
  - `BACKEND_PORT`/`FRONTEND_PORT` 환경변수로 포트 변경 가능. `VITE_DEMO=false`로 실행해 백엔드/비디오 목록을 사용하며, Ctrl+C로 두 프로세스를 함께 종료합니다.

## 프로젝트 구조

```
backend/      FastAPI 앱 (REST: 영상/세션/모델, WS: 모의 스트림)
frontend/     React+Vite+TS 멀티 페이지 (Dashboard, Live, Settings)
data/videos/  비디오 파일 위치 (없어도 데모 가능)
run_front.ps1 프론트만 실행 (데모 모드)
run_all.ps1   백엔드+프론트 실행 (WS/비디오 포함)
```

### VisDrone 데이터 준비

- 사용할 영상: VisDrone VID 검증 세트(val)에서 몇 개만 선택해 `/data/videos/`에 mp4로 넣어 주세요. 예) `uav0000071_00458_v.mp4`, `uav0000268_05773_v.mp4`
- 전체 세트는 크기가 커서 부분만 받는 것을 권장합니다. 공식 저장소: https://github.com/VisDrone/VisDrone-Dataset (README의 Task 2: VID 링크 참고)
- 클래스는 VisDrone 태그에 맞춰 10개로 고정됩니다: `pedestrian, people, bicycle, car, van, truck, tricycle, awning-tricycle, bus, motor`

### 영상 해상도 전처리 & 사전 추론 캐시

- 목적: mp4의 긴 변을 640px 이하로 줄여 브라우저 재생 부담을 낮추고, 해상도/길이/FPS 정보를 `_metadata.json`에 기록한 뒤 LEAF-YOLO 추론을 한 번만 수행해 `*.detections.json`을 생성합니다. 이렇게 생성된 캐시를 WS가 그대로 재생하므로 프런트는 곧바로 박스를 렌더링할 수 있습니다.
- 자동 실행: `./run_all.sh` / `run_all.ps1` 실행 시 `backend/scripts/downscale_videos.py --max-dim 640` → `backend/scripts/prepare_videos.py` 순으로 자동 호출되어 새 영상만 전처리/갱신합니다.
- 수동 실행:
  1. 해상도 리사이즈: `./venv/bin/python -m backend.scripts.downscale_videos --max-dim 640 --video-id uav0000268_05773_v`
  2. 메타데이터/사전 추론: `APP_MODEL_DEVICE=0 ./venv/bin/python -m backend.scripts.prepare_videos --max-frames 300 --video-id uav0000268_05773_v`
  3. 필요한 경우 `--skip-detections`로 검출만 건너뛰거나, `--video-id`로 특정 파일만 다룰 수 있습니다.
- 결과는 `data/videos/_metadata.json`과 `data/videos/<video_id>.detections.json`으로 저장되며, Dashboard 카드에서 해상도/길이/사전 추론 준비 여부를 바로 확인할 수 있습니다.
- 재생 루프: `APP_MAX_REPLAY_LOOPS` 환경변수로 WS가 사전 추론 결과를 몇 번 반복할지 제어합니다(기본 0 = 무한 반복). 필요하면 `APP_MAX_REPLAY_LOOPS=1 ./run_all.sh`처럼 지정해 1회만 재생하도록 제한할 수 있습니다.

### 현재 적용된 변경 요약
- VisDrone 클래스 10종으로 백엔드 `/api/models/classes`와 프론트 데모(fallback) 동기화.
- 데모/실서버 안내 한글 문구 복구, 실행 스크립트 메시지 정리.
- Live 화면에 추론 FPS·프레임 인덱스 칩 추가, 클래스 필터/단일 선택/Threshold UI 정돈.
- 개선 아이템을 `whattodo.md`에 정리해 추적.

## 백엔드

- 진입점: `backend/main.py`
- venv 기반 실행 예시: `.\venv\Scripts\python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000`
- REST:
  - `GET /api/videos` (비디오 목록, data/videos 스캔)
  - `POST /api/sessions` (세션 생성, in-memory)
  - `GET /api/models/classes` (정적 클래스 리스트)
  - `GET /videos/{video_id}` (비디오 스트리밍)
- WS:
  - `/ws/inference/{session_id}` (사전 추론 결과가 있으면 해당 JSON을 재생, 없으면 LEAF-YOLO 실시간 추론)

## 프론트

- 주요 페이지:
  - `/` Dashboard: 비디오 목록, 세션 생성. 데모 카드로 `/live/demo` 이동.
  - `/live/:sessionId` Live: 비디오+오버레이 또는 데모 박스. 클래스 토글/threshold 지원.
  - `/settings` Placeholder.
- 환경변수:
  - `VITE_API_BASE` (기본 `http://localhost:8000`)
  - `VITE_WS_BASE` (기본 API_BASE를 ws로 치환)
  - `VITE_DEMO` (`true` 기본, 데모 박스 활성화)
- Dev 서버: `cd frontend; npm run dev -- --host --port 5173`
- 빌드: `cd frontend; npm run build`
- Live 화면: 추론 FPS·프레임 인덱스 칩, 클래스 필터/단일 선택, Threshold 슬라이더 제공.

## 향후 개선 제안
- 데이터: VisDrone val 일부 자동 다운로드 스크립트(선택 목록만) 추가.
- 메타데이터: ffprobe 등으로 영상 해상도/길이 추출해 `/api/videos` 응답에 포함 후 카드에 표시.
- WS/AI 연동: 실시간 추론 성능 개선(프레임 스킵, TensorRT 등)과 세션 상태/에러 처리 보강.
- UI: 클래스 토글 색상 대비, Threshold 표시를 명확히 하고 Settings 페이지에 기본값/테마 설정 추가.
- 테스트: 데모 모드/실서버 모드 각각 수동 체크리스트와 `npm run lint`를 기본 검증 단계로 추가.

## 버전/유의사항

- Vite 5.4.11로 고정 (Node 20.11에서도 dev 서버 동작 확인).
- Node 20.11 사용 시 경고는 무시 가능.
- 한글 출력은 PowerShell 인코딩에 따라 일부 깨질 수 있으나 스크립트는 ASCII로 작성됨.
# smartfact_demo_small_fullstack
# smart_demo_bbox
# smart_demo_bbox
# smart_demo_bbox
# smart_demo_bbox

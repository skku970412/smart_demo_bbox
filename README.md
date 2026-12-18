# 드론 영상의 미소 객체 검출 · LEAF-YOLO

드론 영상에서 작은 차량과 보행자가 어느 프레임에 나타나는지 확인하는 웹 데모입니다. React 화면이 FastAPI 서버에서 프레임별 검출 결과를 받아 영상 위에 경계 상자를 그립니다.

[샘플 영상 6개](data/videos/) · [LEAF-YOLO 구현](model/LEAF-YOLO/) · [실시간 화면](frontend/src/pages/Live.tsx) · [WebSocket 처리](backend/app/routes/ws.py)

## 화면만 먼저 보기

Node.js와 npm이 있는 환경에서 다음 명령으로 프런트엔드를 실행합니다. Dashboard의 데모 카드에서 Live 화면으로 이동한 뒤 클래스 필터와 신뢰도 임곗값을 조절해 보세요.

```sh
cd frontend
npm ci
VITE_DEMO=true npm run dev
```

Windows에서는 루트의 `run_front.ps1`을 사용할 수 있습니다. 데모 모드의 상자는 화면 확인용 모의 데이터입니다.

## 영상과 모델 연결하기

저장소 루트에서 실행합니다. [통합 스크립트](run_all.sh)는 영상 해상도를 조정하고 메타데이터와 검출 결과를 생성합니다. 새 영상을 넣을 때는 작업용 복사본을 `data/videos/`에 두세요.

```sh
python3 -m venv venv
venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
bash run_all.sh
```

기본 포트는 서버 `8000`, 프런트엔드 `5173`입니다. GPU 환경과 모델 경로는 [서버 설정](backend/app/config.py)과 [모델 로더](backend/app/services/model_service.py)에서 확인하세요.

## 결과가 어디서 오는지 확인하기

| 단계 | 확인할 내용 |
| --- | --- |
| 영상 준비 | [전처리 코드](backend/scripts/prepare_videos.py)가 해상도와 프레임 정보를 수집하고 검출 결과를 준비합니다. |
| 세션 생성 | `GET /api/videos`로 영상 목록을 확인하고 `POST /api/sessions`로 세션을 생성합니다. |
| 재생 | `/ws/inference/{session_id}`에서 프레임별 결과를 전송합니다. [저장된 검출 결과](backend/app/services/precomputed_service.py)가 있으면 먼저 재생합니다. |

스트림에는 임의 상자를 생성하는 대체 경로도 있습니다. 모델 성능을 평가할 때는 사용한 가중치와 캐시 생성 여부를 먼저 확인하세요. `GET /health`는 서버 기동 상태만 확인합니다.

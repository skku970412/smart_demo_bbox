# 드론 영상의 미소 객체 검출 · LEAF-YOLO

드론 영상에서 작은 차량과 보행자가 어느 프레임에 나타나는지 확인하는 웹 데모입니다. React 화면이 FastAPI 서버에서 프레임별 검출 결과를 받아 영상 위에 경계 상자를 그립니다.

[샘플 영상 6개](data/videos/) · [LEAF-YOLO 구현](model/LEAF-YOLO/) · [실시간 화면](frontend/src/pages/Live.tsx) · [WebSocket 처리](backend/app/routes/ws.py)

## 1. 화면에 보이는 상자의 출처

[스트림 처리 코드](backend/app/routes/ws.py)는 캐시 유무와 모델 로딩 상태에 따라 다른 데이터를 보냅니다. 화면에 상자가 보일 때 어떤 경로가 선택됐는지 먼저 확인합니다.

| 실행 조건 | 화면에 표시되는 결과 | 확인 가능한 것 |
| --- | --- | --- |
| `VITE_DEMO=true` | 브라우저 데모 상자 | 레이아웃과 필터 |
| 검출 캐시가 있는 서버 세션 | 저장해 둔 프레임별 검출 결과 | 위치와 영상의 동기화 |
| 캐시가 없고 모델을 사용할 수 있음 | 영상 프레임에서 실행한 추론 결과 | 실제 모델 출력 |
| 캐시가 없고 모델도 사용할 수 없음 | 임의의 상자를 전송하는 대체 스트림 | 통신과 렌더링 |

## 2. 목적에 맞게 실행하기

### 화면과 필터만 확인할 때

Node.js와 npm이 있는 환경에서 다음 명령으로 프런트엔드를 실행합니다. Dashboard의 데모 카드에서 Live 화면으로 이동한 뒤 클래스 필터와 신뢰도 임곗값을 조절해 보세요.

```sh
cd frontend
npm ci
VITE_DEMO=true npm run dev
```

Windows에서는 루트의 `run_front.ps1`을 사용할 수 있습니다. 데모 모드의 상자는 화면 확인용 모의 데이터입니다.

### 샘플 영상과 검출기를 연결할 때

저장소 루트에서 실행합니다. [통합 스크립트](run_all.sh)는 영상 해상도를 조정하고 메타데이터와 검출 결과를 생성합니다. 새 영상을 넣을 때는 작업용 복사본을 `data/videos/`에 두세요.

```sh
python3 -m venv venv
venv/bin/python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
bash run_all.sh
```

기본 포트는 서버 `8000`, 프런트엔드 `5173`입니다. GPU 환경과 모델 경로는 [서버 설정](backend/app/config.py)과 [모델 로더](backend/app/services/model_service.py)에서 확인하세요.

## 3. 세션 생성과 검증

1. `GET /health`로 서버 상태를 확인하고 `GET /api/videos`에서 테스트 영상 ID를 선택합니다.
2. [세션 API](backend/app/routes/sessions.py)의 `POST /api/sessions`에 영상 ID와 신뢰도 기준을 전달합니다. 응답의 `session_id`로 `GET /api/sessions/{session_id}`를 조회할 수 있습니다.
3. `/ws/inference/{session_id}`에서 수신한 프레임 번호와 재생 시간을 대조합니다.

아래 예시의 `video_id`는 목록에서 받은 값으로 교체합니다.

```json
{"video_id": "VIDEO_ID", "model_name": "small_obj_det_v1", "confidence_threshold": 0.3}
```

가중치 변경 후에도 같은 결과가 반복된다면 [전처리 코드](backend/scripts/prepare_videos.py)가 생성한 결과를 [캐시 로더](backend/app/services/precomputed_service.py)가 먼저 재생하는지 확인하세요. 캐시 재생 속도와 실제 추론 속도는 구분해서 기록해야 합니다.

# LEAF-YOLO 연동 계획 (Small Object Demo)

이 문서는 https://github.com/highquanglity/LEAF-YOLO 모델을 현재 데모(Backend: FastAPI, Frontend: React)와 결합하기 위한 단계별 계획입니다. 실제 코드 작업 전 TODO/아키텍처/검증 흐름을 명확히 합니다.

## 목표
- VisDrone 계열 소형 객체 검출을 LEAF-YOLO 가중치로 수행하고, 기존 `/api/sessions` → `/ws/inference/{session_id}` 흐름에서 실시간 박스 스트림을 제공.
- 프론트는 데모 모드(false)에서 백엔드가 전달하는 박스를 표시하며, 클래스/메타데이터는 기존 정의(VisDrone 10종)와 일치.

## 사전 준비
- Python 3.10+ venv (이미 `./venv` 사용 중).
- PyTorch/torchvision 설치 및 CUDA 사용 여부 결정(GPU 환경 시 torch==2.x+cu*).
- LEAF-YOLO 가중치 파일 다운로드(예: `leaf_yolo_visdrone.pt`), `model/checkpoints/`에 보관.
- 옵션: ONNX/TensorRT 변환 시 별도 러너 스크립트 추가.

## 통합 단계
1) **모델 러너 추가 (backend/app/services/model_service.py 가칭)**
   - torch 기반 로더/전처리/후처리 구현.
   - 입력: 비디오 프레임(numpy/torch tensor), 출력: `Detection` 리스트(class_id/name/score/bbox).
   - 클래스 매핑은 기존 10종 배열을 소스로 사용.
2) **비디오 프레임 공급**
   - 현재는 WS에서 랜덤 박스를 생성. 대체: `cv2.VideoCapture`로 `/data/videos/{video_id}.mp4`를 읽어 프레임 단위로 처리.
   - FPS 제어: 실제 영상 fps를 유지하거나 `target_fps`로 throttle.
3) **WS 스트림 교체 (`backend/app/routes/ws.py`)**
   - 세션 조회 후, 프레임 루프에서 `model_service.infer(frame)` 호출.
   - `InferenceFrame` payload에 `fps_infer`, `frame_index`, `video_time_sec` 갱신.
   - 예외/중단 시 세션 상태를 `error`로 마크.
4) **세션 생성 시 옵션 추가 (선택)**
   - `SessionCreate`에 `confidence_threshold`, `target_fps`, `device`(cpu/cuda) 옵션 노출.
5) **프론트 정합**
   - 클래스 목록은 이미 VisDrone 10종으로 맞춰져 있음(fallback 포함).
   - WS 메시지 포맷은 그대로 사용하되, `fps_infer`/`video_time_sec`가 실제 값으로 전달되는지 확인.
6) **성능/배포**
   - GPU 환경이면 `torch.cuda.is_available()` 체크 후 디바이스 선택.
   - CPU-only 환경이면 `torch.set_num_threads` 등으로 자원 제한.
   - 별도 AI 서버 분리 시: 백엔드는 프록시 역할만 담당하도록 gRPC/HTTP 호출로 전환.

## 테스트/검증 체크리스트
- 단위: `model_service` 입력(단일 이미지) → 박스 결과에 대한 shape/type 검사.
- 통합: `/api/sessions` 생성 후 `/ws/inference/{session_id}` 접속 시 실제 박스가 흐르는지 수동 확인.
- 리소스: 동일 세션에서 메모리 누수/핸들 누락 없이 종료되는지 확인.
- 성능: CPU/GPU 각각에서 1초당 프레임 처리량(FPS) 측정, `fps_infer` 값 노출 검증.

## 후속 작업 항목
- [ ] `model_service.py` 구현 및 의존성(torch/opencv-python) 추가.
- [ ] `ws.py`에서 랜덤 박스 → 모델 추론으로 교체.
- [ ] `video_service`에 fps/해상도 메타데이터 추가(프론트 카드 표시와 함께 진행).
- [ ] 실행 스크립트/README에 LEAF-YOLO 가중치 배치/설정 방법 추가.
- [ ] 간단한 e2e 스모크 테스트 스크립트(세션 생성→WS 수신) 작성.

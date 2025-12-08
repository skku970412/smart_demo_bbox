# 개선 TODO (Small Object Demo)

- [x] VisDrone VID 검증 영상 샘플 준비  
  - val set 시퀀스 7종을 mp4로 인코딩해 `data/videos/`에 배치 완료(`uav0000086_00000_v` 등).  
  - 선택 다운로드/자동화 스크립트는 미작성(추가 개선 여지).
- [x] 클래스 정의를 VisDrone 태그와 일치하게 확장  
  - `pedestrian`, `people`, `bicycle`, `car`, `van`, `truck`, `tricycle`, `awning-tricycle`, `bus`, `motor`(총 10개) 순서/ID 고정.  
  - 백엔드 `/api/models/classes`와 프론트 데모 클래스(fallback) 동일하게 맞춤.
- [x] 한글 텍스트/인코딩 정리  
  - Dashboard/Live/Settings 페이지 및 PowerShell 스크립트 안내 문구를 한글로 정비.
- [x] 영상 전처리/사전 추론 파이프라인  
  - `backend/scripts/downscale_videos.py`로 mp4 긴 변을 640px 이하로 축소 후, `backend/scripts/prepare_videos.py`가 메타데이터/사전 추론 캐시를 자동 생성.  
  - WS는 JSON이 존재하면 이를 재생하고, 없으면 실시간 LEAF-YOLO로 폴백.
- [ ] Live 화면 정보 개선  
  - [x] 추론 FPS/프레임 인덱스 칩, 클래스 토글/단일 선택, Threshold UI 정돈.  
  - [ ] 비디오 재생 fps/세션 상태칩 추가 등 상태 정보 보강.
- [x] 비디오 메타데이터 노출  
  - `backend/scripts/prepare_videos.py`가 메타데이터/사전 추론 캐시를 생성, `VideoService`가 `_metadata.json`을 읽어 `/api/videos`에 width/height/fps/길이/캐시 여부 노출.
- [ ] 테스트/검증 플로우  
  - 데모 모드와 실제 WS 모드 각각 수동 체크리스트 작성, `npm run lint`/간단 e2e 시나리오 문서화.

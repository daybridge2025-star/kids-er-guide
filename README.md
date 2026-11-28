# kids-er-guide

우리 아이 응급실 가이드(세종 기준) — 공공데이터 API 기반 자동 갱신 페이지.

## 동작
- **매시간**: 국립중앙의료원 응급실 실시간 가용병상·진료 제한 메시지 조회 → 페이지 빌드 → GitHub Pages 배포
- **매일 01:03 KST**: 기관 기본정보(공식 좌표·전화·진료시간) 갱신, `data/basic.json` 커밋
  - 2일 연속 조회되지 않는 기관은 페이지에서 숨기고 이슈를 자동 생성(다시 조회되면 자동 복원)
- 사람이 확인하는 정보(장중첩 수용·정복술·증상 안내)는 `src/index.html`에 있음

## 파일
- `src/index.html` 페이지 원본(`/*LIVE_JSON*/null` 자리에 빌드 때 데이터 주입)
- `data/facilities.json` 페이지 기관 id ↔ hpid 매핑
- `data/basic.json` 일일 기본정보(자동 생성)
- `scripts/update.py` 수집·빌드 스크립트 (Python 표준 라이브러리만 사용)

## 비밀값
- `DATA_GO_KR_KEY`: 공공데이터포털 인증키(Decoding). Actions Secrets에만 저장, 로그에서 가려짐.

출처: 국립중앙의료원 전국 응급의료기관 정보 조회 서비스, 전국 병·의원 찾기 서비스 (공공데이터포털)

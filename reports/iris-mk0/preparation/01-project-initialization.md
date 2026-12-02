# 01 · 프로젝트 초기화

IRIS-Model 기존 Git 저장소에 B-1 경로를 추가했다. 기존 README, 환경, 모델, dataset_review, voice-labs 및 관련 커밋을 보존했다. 기존 사용자 기반 데이터는 B-1 수집·변환 입력에서 제외했다. 원본 Project-IRIS-Light 및 Track A 작업 트리에는 쓰지 않았다.

소스/설정/안전한 합성 데이터/계약/검사/보고서는 Git 대상이다. 가중치·캐시·checkpoint·adapter·키는 제외한다. 기존 ignore를 보존하고 B-1 weight/output 패턴을 추가했다. 커밋·push·배포는 실행하지 않았다.

WSL 별도 저장소: `/home/kwakmw12/.iris-light/training`; 가상환경: `iris-mk0-b1-venv`; HF 및 uv 캐시도 이 경로 아래다. `IRIS_TRAINING_HOME`으로 변경 가능하다. Windows IRIS 환경 및 기존 `.venv-train`은 수정하지 않았다.

완료 기준: 프로젝트 경로·재현 스크립트·README·ignore·보고서가 존재하고 원본 파일을 덮어쓰지 않음. 원본 코드 해시는 격리 검사에서 모두 확인했다.

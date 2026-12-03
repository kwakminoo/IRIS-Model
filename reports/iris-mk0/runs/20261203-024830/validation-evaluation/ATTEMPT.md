# 사전 검사 중단 기록

모델 평가 시작 전 중단되었습니다. 현재 src/training/data.py와 학습 당시 data-source.py의 전체 파일 해시가 달랐습니다.
차이는 validate_sources의 ID 집합 확인문 한 줄이었으며, 실제 재사용하는 read_rows/preserved_batch 함수는 동일했습니다.
후속 실행은 두 함수의 AST 일치를 검사합니다. 이 폴더에는 Validation Loss 측정 결과가 없습니다.
최종 결과 폴더: ../validation-evaluation-20261203-02/

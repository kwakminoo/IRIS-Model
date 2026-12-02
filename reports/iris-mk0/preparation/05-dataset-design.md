# 05 · 데이터 설계

총 300개, 60 family × 5변형. Native/MCP 60, 다단계 60, 오류복구 45, 승인권한 45, Wiki/메모리 30, Todo/Routine/Delegate 30, 일반대화 30. 한국어 210/영어 60/혼합 30.

테스트 130/계약 140/일반 30. MODEL 실패 교정 0. 독립 검증되지 않은 실패 교정 45개 및 부족한 테스트 5개를 검증한 계약 근거로 재배분했다. 이는 원래 목표 비율과 다르며 사용자 결정에 따른 변경이다.

각 샘플에 source_commit/refs, tool schema, available/deferred tools, system/developer 지시, 전체 message, 기대 calls/results/final/effects, forbidden/assertions, verification, token_count, provenance를 기록했다. 실제 승인이나 proof는 학습 target으로 발급하지 않고 합성 Host result 뒤의 인자로만 참조한다.

Train/Validation/Test 240/30/30은 family 단위다. 작은 corpus이므로 split별 모든 카테고리가 균등하지 않다. shared tool primitives와 제한된 언어 변형 때문에 일반화 성능 측정은 보수적으로 해석해야 한다. 상세는 data_card.md 참조.

# 03 · IRIS 소스 분석

기준은 계획 시 합의한 마지막 commit `1ef693859ad9ab3f2c124ea03bc56102953b68fa`다. 작업 시 관측 HEAD `c75b75cdeb497429224457488ec5044b5eaa5832`로 자동 전환하지 않았다. 관측 당시 원본 working tree는 clean이었다. `contracts/source_manifest.json`에 각각 기록했다.

Speak schemas/bindings, absorbed aliases, agent registry, tool_surface, runtime/sidecar, execution_policy/context/approval, Todo/Delegate/Clarify/Memory/Skill/Routine 구현과 지정 테스트를 분석했다. 소스는 읽기 전용 snapshot으로 분리했고 개인정보를 담는 런타임 저장소나 실행 로그를 복사하지 않았다.

테스트는 의도·원본 함수 위치 104개를 인덱싱했다. 그중 데이터에 사용한 테스트 근거는 family별 source_refs로 역추적한다. 원본 테스트 내 실패 유도 호출은 정답으로 복사하지 않는다. e01의 잘못된 선행 인자는 오류를 복구할 문맥으로만 남기고 loss=False 처리했다.

Hotfix2 stage-01/02 attribution 및 Hotfix3 phase-03 readiness 보고서의 안전한 요약을 사용했다. 코드 결함은 SYSTEM, exact proof-count/fixture routing 오류는 TEST HARNESS, cloud 모델 가용성·설치/드라이버/실행 상태 문제는 ENVIRONMENT, 원시 응답과 동일 조건 재현이 없는 Delegate 오류는 UNKNOWN으로 분류한다. PROVIDER/CONTEXT/MODEL로 승격할 근거가 부족한 경우 UNKNOWN에 남긴다. 원시 개인 실행 기록이나 공식 평가 문제는 읽거나 데이터에 편입하지 않았다.

`contracts/failure_attribution.json`에 분류별 사용 여부와 보고서 해시를 기록했다. 독립적으로 입증한 MODEL 교정 사례는 0개이므로 목표 45개를 계약 기반으로 재배분했다. 과거 보고서 PASS나 모델 성공률을 현재 검증 결과로 재사용하지 않았다.

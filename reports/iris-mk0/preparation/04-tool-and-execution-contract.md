# 04 · 도구 및 실행 계약

`contracts/contract_snapshot_report.md`와 JSON 스냅샷이 계약 기준이다. 137개 도구 schema, 268개 surface별 binding을 추출했다. 데이터셋에는 해당 시나리오에 필요한 도구 subset을 전달한다. 지연 도구는 search/describe 이후만 호출한다.

Host가 실제 승인, session/workspace 범위, 증거 발급·단일 사용, delegate child 결과, clarify 사용자 응답을 소유한다. Assistant는 이에 필요한 유효 인자와 관측 결과만 사용한다. 승인 거부 후 다른 경로로 실행하거나 실패를 완료라고 보고하지 않는다. 메모리 변경은 먼저 읽은 id/revision을 사용한다.

반환 계약을 원본과 대조하면서 memory의 kind/빈 삭제 content, 부분 파일 읽기 메타, shell 결과 필드, Todo token/item_id, delegate 상태, clarify 상태를 보완했다. 모든 동적 값은 명시적인 합성 fixture다. 별도 검토 결과는 `independent-review.md`에 기록했다.

격리 테스트는 원본 순수 함수의 workspace traversal/symlink 차단, 승인 거부·인자 변경, Host 증거 위조·scope·action·재사용 방지, 임시 파일 부분 읽기를 실행했다. 고정된 무해한 subprocess 출력 확인도 임시 폴더에서 수행했다. 전체 IRIS app·live MCP·각 300개 trajectory E2E는 실행하지 않았다.

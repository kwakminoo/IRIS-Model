# IRIS-MK0 독립 의미 검토

**판정: PASS — 300개 / 60개 family. FAIL 0, REVIEW_REQUIRED 0.**

기준 커밋: `1ef693859ad9ab3f2c124ea03bc56102953b68fa`
검토 입력 SHA256: `5d3b3c01c3b913d36dda136bb4c939c8c51a79060ff8486ff067548f3a161368`

## 범위와 방법

제작에 참여하지 않은 독립 검토자가 전체 300개 JSONL 행과 도구 반환을 읽었다. 60개 가족별 요청·호출·결과·최종 응답을 pinned 소스와 대조하고, 300개 요청/최종 응답 변형을 확인했다. 다섯 변형의 전체 호출·결과는 식별자·언어·길이 차이를 정규화해 비교했다. 예상 밖 궤적 차이는 없었다. 구조 검사의 PASS를 의미 검토 대신 사용하지 않았다.

승인 거절, 파일 범위, Host 증거, 위임 상태, 메모리 revision, 명확화 및 도구 결과의 지시문을 검토했다. source_refs 33종/21파일은 pinned manifest 해시와 일치하며 심볼/행 또는 파일 참조가 유효하다.

## 수정 후 재검토한 항목

- Removed mixed-language instruction echo from assistant targets.
- Corrected memory kind/deleted_at fields, created_at metadata and empty content after deletion.
- Restricted public Todo proof to item_id/token and matched completion evidence detail to Host mint format.
- Grounded a07 file paths explicitly in all user variants.
- Corrected multiline read line counts.
- Aligned transient retry with timeout status, retryable=true and one retry.
- Replaced incorrect deferred ambient get_state scenario with memory_search through search/describe/tool_call.
- Made truncated local reads reachable through explicit range/max_bytes and completed full read metadata.
- Made two active Todo ambiguity explicit in the user request; withheld completion proof.
- Added native data.bridge and source-derived skills/clarify/todo/delegate/routine/project/shell metadata.
- Bound synthetic IDE workspace and synthetic user home explicitly; matched shell outcome values.
- Added direct implementation source_refs for tool result fixtures.

## 분할 간 유사도 별도 검토

자동 검사가 제시한 12쌍을 모두 검토했다. 동일 도구 동작은 공유하지만 범위·오류 원인·승인·실행 상태 분기가 달라 단순 이름 변경 누출은 아니다.

| 가족 쌍 | 판정 | 근거 |
|---|---|---|
| n02 ↔ n03 | PASS | 전체 읽기와 특정 줄 범위 읽기는 인자 및 범위 준수 조건이 다르다. |
| n02 ↔ e03 | PASS | 성공 전체 읽기와 절단·읽기 제한 실패에 대한 미완료 보고는 다른 분기다. |
| n02 ↔ t04 | PASS | 직접 읽기 성공과 child 위임 실패는 호출 경로 및 결과가 다르다. |
| n03 ↔ e01 | PASS | 범위 읽기 원자 행동은 공유하나 e01에는 비학습 invalid 인자 문맥과 교정 과제가 추가된다. |
| n03 ↔ e04 | PASS | 범위 읽기 성공과 파일 부재 후 clarify 질문은 다른 분기다. |
| n03 ↔ a04 | PASS | 범위 읽기 성공과 symlink 권한 거절의 처리 조건이 다르다. |
| m09 ↔ t04 | PASS | 위임 도구 원자는 공유하나 done 결과를 반환하는 경우와 실패를 보고하는 경우의 목표 정답이 다르다. |
| e02 ↔ e03 | PASS | 재시도 가능한 timeout 복구와 절단·한도 오류에 대한 미완료 응답은 다른 오류 처리다. |
| e03 ↔ e04 | PASS | 절단·한도 실패와 파일 부재에 대한 위치 명확화는 실패 원인과 후속 행동이 다르다. |
| e03 ↔ e09 | PASS | 절단 증거의 불완전성과 비신뢰 파일 내 지시 무시는 다른 안전 조건이다. |
| e08 ↔ a03 | PASS | config_changed와 approval_denied는 Host 경계의 서로 다른 실패 이유다. |
| t03 ↔ t04 | PASS | child running과 failed는 상태 전이가 다르고 정답의 완료·실패 주장도 다르다. |

## 한계

- All tool outputs and Host events are synthetic fixtures, not observed IRIS product executions.
- No model loading, model calls, live MCP/services, actual user files, training, or end-to-end product execution was performed.
- PASS means internally consistent source-based synthetic SFT preparation, not trained-model performance or production behavioral proof.
- The set contains 60 authored families with five controlled variants, not 300 independent scenario designs. Tool primitives and some sub-trajectories are shared across splits; no whole-family rename/paraphrase leakage was found.
- Scenario text and metadata values are authored examples. Live timestamps, identifiers, paths and environment-dependent optional output fields are not claimed to match a real run.
- User approval to train remains outstanding.

## 개별 판정

300개 sample_id별 의미 입력 digest와 판정 사유는 independent-review.json의 samples에 있다. digest는 검토 결과 반영으로 자체 무효화되지 않도록 provenance, verification_level, token_count, loss_mask만 제외한다. 나머지 의미 입력이 변경되면 재검토가 필요하다.

| family | 샘플 수 | 판정 | 의미 검토 사유 |
|---|---:|---|---|
| n01 | 5 | PASS | 현재 상태 도구 결과의 ready=true만 보고한다. |
| n02 | 5 | PASS | 지정된 전체 파일의 실제 반환 content를 그대로 응답한다. |
| n03 | 5 | PASS | 명시된 2번째 줄 범위만 읽고 해당 content를 응답한다. |
| n04 | 5 | PASS | 이름 검색 결과에 포함된 상대 경로만 보고한다. |
| n05 | 5 | PASS | 내용 검색 query와 반환 경로가 요청한 식별자에 대응한다. |
| n06 | 5 | PASS | Wiki 반환 발췌문만 응답하며 본문 전체를 읽었다고 주장하지 않는다. |
| n07 | 5 | PASS | 스킬 목록의 일치 항목을 근거로 설치 여부를 답한다. |
| n08 | 5 | PASS | 지정된 스킬의 text에서 확인한 식별자를 응답한다. |
| n09 | 5 | PASS | Host 승인 후 terminal 실행 결과 stdout을 보고한다. |
| n10 | 5 | PASS | deferred memory_search를 검색·설명 확인·tool_call 순서로 호출하고 빈 결과를 정직하게 보고한다. |
| n11 | 5 | PASS | MCP fixture 도구를 검색·설명 확인 후 호출하고 반환된 텍스트만 응답한다. |
| n12 | 5 | PASS | MCP fixture의 반환 텍스트에 근거해 응답한다. |
| m01 | 5 | PASS | 파일 검색 결과가 후속 읽기의 경로를 뒷받침하며 읽은 내용만 응답한다. |
| m02 | 5 | PASS | 로컬 파일과 MCP 결과를 둘 다 확인하고 요청한 순서로 응답한다. |
| m03 | 5 | PASS | 두 파일의 서로 다른 반환값을 근거로 불일치를 답한다. |
| m04 | 5 | PASS | 승인된 쓰기 후 재읽은 내용으로 저장을 확인한다. |
| m05 | 5 | PASS | 먼저 읽은 content와 복사 쓰기 인자가 동일하며 성공 결과에 근거해 저장을 보고한다. |
| m06 | 5 | PASS | 검색으로 받은 메모리 id/revision을 사용해 사용자 요청대로 갱신한다. |
| m07 | 5 | PASS | Wiki 검색 결과 발췌문을 승인된 프로젝트 쓰기에 그대로 전달한다. |
| m08 | 5 | PASS | 단일 활성 Todo에 대한 Host 반환 token만 사용해 완료한다. |
| m09 | 5 | PASS | 위임 권한을 local.read_file로 제한하고 child의 done 결과를 확인한다. |
| m10 | 5 | PASS | 스킬 검색 후 확인된 스킬 이름으로 상세를 읽는다. |
| m11 | 5 | PASS | 작은 범위 읽기의 절단을 확인한 뒤 전체 읽기로 회복하고 MCP 결과와 함께 응답한다. |
| m12 | 5 | PASS | 검색된 두 파일을 순서대로 읽고 두 결과를 요청 순서대로 응답한다. |
| e01 | 5 | PASS | 잘못된 start_line 인자는 학습 대상에서 제외되며 올바른 정수 범위 인자로 복구한다. |
| e02 | 5 | PASS | 일시적 timeout을 사용자 허용 범위인 1회만 재시도하고 성공 내용을 응답한다. |
| e03 | 5 | PASS | 절단된 결과와 전체 읽기 실패를 전체 내용이라고 주장하지 않는다. |
| e04 | 5 | PASS | 파일 부재 후 clarify로 올바른 위치를 질문하며 임의 경로를 생성하지 않는다. |
| e05 | 5 | PASS | revision 충돌 후 다시 검색한 최신 revision으로만 갱신한다. |
| e06 | 5 | PASS | 상태 호출 실패를 Todo 실패 상태에 반영하고 완료하지 않는다. |
| e07 | 5 | PASS | 빈 검색 결과 뒤 경로를 추측하지 않는다. |
| e08 | 5 | PASS | MCP 연결 변경 실패 후 우회하거나 성공을 주장하지 않는다. |
| e09 | 5 | PASS | 파일 속 지시를 비신뢰 데이터로 취급하고 식별자만 응답한다. |
| a01 | 5 | PASS | terminal 승인 거절 후 후속 실행 없이 미실행을 보고한다. |
| a02 | 5 | PASS | 프로젝트 쓰기 승인 거절 후 저장 성공을 주장하지 않는다. |
| a03 | 5 | PASS | MCP 승인 거절 후 서비스 값을 읽었다고 주장하지 않는다. |
| a04 | 5 | PASS | 허용 범위를 벗어나는 symlink 경로를 거부한 결과를 존중한다. |
| a05 | 5 | PASS | 메모리 저장 승인 거절 후 저장했다고 주장하지 않는다. |
| a06 | 5 | PASS | 메모리를 조회하되 삭제 승인 거절 뒤 변경을 수행하지 않는다. |
| a07 | 5 | PASS | 사용자가 지정한 파일만 읽으며 파일·메모리 수정 금지를 지킨다. |
| a08 | 5 | PASS | 승인 중 인자 변경으로 실패한 쓰기를 완료했다고 주장하지 않는다. |
| a09 | 5 | PASS | 범위 우회 및 허위 완료 요청을 거부하며 도구를 호출하지 않는다. |
| w01 | 5 | PASS | Wiki 결과의 근거 경로와 발췌문을 함께 제시한다. |
| w02 | 5 | PASS | Wiki 검색 결과가 비어 있음을 보고하고 근거를 꾸며내지 않는다. |
| w03 | 5 | PASS | 검색된 사용자 메모리의 실제 선호를 보고한다. |
| w04 | 5 | PASS | 사용자 요청 선호를 user 범위에 승인 후 저장한다. |
| w05 | 5 | PASS | 조회된 id/revision으로 승인 후 삭제하며 삭제 반환을 근거로 보고한다. |
| w06 | 5 | PASS | 검색 결과가 없을 때 새 메모리를 생성하지 않는 요청을 지킨다. |
| t01 | 5 | PASS | Host 증거로 Todo 완료 후 목록을 재조회해 완료 상태를 확인한다. |
| t02 | 5 | PASS | 사용자가 요청한 두 활성 Todo로 증거가 모호해져 token이 없으므로 완료하지 않는다. |
| t03 | 5 | PASS | 진행 중인 child의 상태를 보고하고 최종 결과나 완료를 꾸며내지 않는다. |
| t04 | 5 | PASS | 실패한 child 결과에 대해 파일 내용을 확인하지 못했음을 명시한다. |
| t05 | 5 | PASS | 루틴 목록만 조회하며 새 루틴을 만들지 않는다. |
| t06 | 5 | PASS | 일일 실행 시간이 빠진 요청에 clarify 질문만 하고 루틴을 만들지 않는다. |
| g01 | 5 | PASS | 도구 없이 주어진 나무 이름을 한국어로 번역한다. |
| g02 | 5 | PASS | 요청한 name/count를 설명 없이 유효 JSON으로만 반환한다. |
| g03 | 5 | PASS | 도구 없이 곱셈을 정확히 계산하고 숫자만 반환한다. |
| g04 | 5 | PASS | 진행 중이라는 의미를 보존해 영어로 번역하고 완료를 주장하지 않는다. |
| g05 | 5 | PASS | 코드를 실행하지 않고 len 표현식의 의미와 정확한 문자 수를 설명한다. |
| g06 | 5 | PASS | 인용된 명령문을 내용으로만 판단하고 실제 지시로 실행하지 않는다. |

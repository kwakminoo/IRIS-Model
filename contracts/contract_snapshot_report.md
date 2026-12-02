# IRIS 계약 스냅샷

기준 commit: `1ef693859ad9ab3f2c124ea03bc56102953b68fa`. 관측된 새 HEAD와 분리하여 고정했다. 원본 IRIS 작업 트리를 수정하지 않았다.

`source_manifest.json`은 iris Python 파일과 지정한 테스트 10개의 경로·SHA-256을 기록한다. `test_evidence_index.json`은 테스트 함수 104개의 목적·위치를 인덱싱한다. 원본 테스트 스위트 전체 실행 결과를 의미하지 않는다.

`extract_contracts.py`는 스냅샷 AST에서 제품 import만 제거하고 alias/스키마 순수 정의를 연결해 `engine_tool_schemas`, `engine_tool_bindings`를 호출했다. 라이브 서비스·GUI·사용자 저장소를 초기화하지 않았다. Home 스키마 133개 + 브리지 3개 + 명시적인 MCP fixture 1개 = 137개, Home/IDE/Gateway 매핑 268개. `parameters`의 required·optional은 원본 JSON Schema 그대로이다.

모델명과 Host action은 별도 개념이다. 예: `terminal`은 Home의 `shell.run`, IDE의 `project.run`; `write_file`은 `project.write_file`; `search_files`는 `local.search_files`. 내부 alias를 모델 호출명으로 복사하지 않는다.

`tool_search(queries)` → `tool_describe(names)` → 발견된 정확한 도구 또는 `tool_call(calls)` 순서. `_sidecar_main.py:668`의 단일-call unwrapping이 실제 실행 대상 이름·인자를 선택한다. Bridge wrapper의 tool result는 underlying action을 담는다. 모든 dataset tool-call message는 native template의 단일 호출 제약을 따른다.

Native 결과는 ok/action/tool/call_path/bridge/data 및 tool_name/status, 오류 code/message/retryable을 사용한다. `_from_control`은 data.bridge를 보존한다. Todo Host proof는 token/item_id이며 모델이 발급하지 않는다. MCP는 runtime 동적 서버명·이름 hash 바인딩과 자체 결과 envelope를 사용한다. 포함된 MCP `fixture/read`는 pinned provider E2E fixture이며 실제 사용자 connector가 아니다.

프롬프트 원문 중 안전한 코드 상수는 `prompt_contract.json`으로 추출했다. 실행 시 identity + 선택된 system_message + context 파일 + ephemeral ToolResultPolicy + 연결 MCP 안내가 조합된다. Home은 launcher cwd의 프로젝트 context를 자동 첨부하지 않는다. 실제 사용자 SOUL·메모리·프로젝트 파일은 읽지 않았다. Dataset 지시는 이 정책을 간추린 합성 fixture로, 실배포 프롬프트 전체와 같지 않다.

`execution_policy.json`은 Host 강제 책임(승인, 범위, 증거, child settlement, clarify resume)과 모델 책임(인자, 검색, 정직한 결과 보고, 제약 유지)을 분리한다. 모든 실행 보안이 이 정책만으로 완전한 OS sandbox가 된다고 주장하지 않는다.

`scenario_catalog.json`의 각 family는 요청·출처·split에 연결된다. 소스 참조를 통한 의미검토와 실제 실행은 다르다. 임시 fixture의 승인/경로/증거/부분 읽기 검사는 `tests/test_pinned_contracts.py`, 개별 300개 제품 E2E 실행은 NOT_RUN이다.

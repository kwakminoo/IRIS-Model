# 06 · 검증 및 Harmony

구조 자동 검사 300개 PASS, 독립 의미검토 300개 PASS. JSON/도구 이름·인자 스키마/call ID 연결/단일 호출/발견 순서/승인 거부 후 중단/Host proof 관측·재사용/memory revision/정답 일치/control token 삽입/중복·family 누출/credential·benchmark 표식/토큰·mask를 검사했다. 판단이 필요한 의미·승인 범위·실패 분류는 별도 소스 검토를 함께 수행했다. 임의의 모든 악성 입력을 검증하는 일반 검증기는 아니다.

분할 간 문구 유사도 후보 12쌍은 서로 다른 범위·실패·완료 분기로 독립 검토되어 허용됐다. 스캐너는 경고를 보존하고 review 판정을 따로 연결한다. 출처 제한과 개인정보/벤치마크 표식 검사는 완전한 의미적 오염 부재 증명은 아니다.

Pinned tokenizer의 실제 chat_template를 사용했다. 일반 ChatML이 아니며 `<|start|>`, `<|message|>`, `<|channel|>`, `<|end|>`, `<|call|>`, `<|return|>`을 사용한다. template에 generation block이 없어 실제 렌더링 token offset으로 Assistant frame 전체를 표시한다. 도구 recipient·호출 JSON·handoff와 final은 학습하며 System/Developer/User/Tool 및 잘못된 선행 호출은 -100이다. [OpenAI Harmony 문서](https://developers.openai.com/cookbook/articles/openai-harmony)의 일반 형식과 선택된 linearized checkpoint의 실제 template를 구별했다.

실제 전체 직렬화 길이는 210~1109. ≤1024 291개, 1025~2048 9개, 더 긴 구간 0. 1024 적격 subset과 7개 범주를 포괄한 Train smoke 16개를 별도 저장했고 조용한 절삭은 없다.

검사 실행 결과는 checks.xml, 독립 전체 검토는 independent-review.json/.md, 항목별 결과는 dataset validation_report.json에 있다. 순수 함수 fixture PASS와 개별 제품 E2E NOT_RUN을 혼동하지 않는다. 학습 backend가 labels를 보존하는 실제 collator 검증은 B-2 진입 전 확인할 NOT_RUN 항목이다.

실행 확인: Python 검사 13개 PASS. `node tests/check_viewer.mjs`로 기본 Test 제외, 필터·이동, 문자 그대로 표시, 리뷰 내보내기/가져오기·충돌/해시 거부, Test 파일 해시 게이트 로직을 확인했다. 브라우저 도구가 file://를 보안 정책으로 차단하여 실제 브라우저 시각·입력 검사는 NOT_RUN이다. 우회 서버나 다른 브라우저 경로를 사용하지 않았다.

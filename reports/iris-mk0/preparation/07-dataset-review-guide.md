# 07 · 사용자 검토 안내

`tools/dataset-viewer/index.html`을 더블클릭한다. 외부 서버·클라우드·네트워크 요청·프레임워크 설치는 필요 없다. 기본 화면에는 Train/Validation 270개만 로드하며 전체 300개의 집계 통계를 함께 표시한다.

“대표 Train 30개”를 선택하여 Native 5/다단계 5/오류 5/승인 5/Wiki 3/Todo 4/일반 3개를 검토한다. “카테고리별 예시 21개”는 사용자 요청에 맞춘 범주별 3개다. “유사도 경고 관련 추가 검토”도 확인할 수 있다. 승인·권한·증거·Todo·Delegate를 특히 살펴본다.

요청, 도구 인자·합성 결과, 최종 답변, 정책·금지 행동, source_refs, 검증·mask를 확인하고 미검토/승인/수정 요청/제외 및 의견을 기록한다. 화면을 닫기 전 **검토 결과 내보내기**로 review_results.json을 저장한다. 브라우저 다운로드 파일을 확인한다. 버전·dataset fingerprint가 같은 기록만 가져올 수 있고 충돌하는 판정은 덮어쓰지 않는다. 어떤 판정도 자동 승인하거나 학습 실행으로 연결하지 않는다.

Test는 별도 `test.html`에서 dataset의 test.jsonl을 직접 선택한다. manifest SHA-256 일치 여부를 확인하고 30개를 읽기 전용으로 표시한다. 기본 화면의 data.js에 Test 상세를 넣지 않았다. 모든 데이터는 textContent로 표시하여 HTML/스크립트가 실행되지 않는다.

수정 요청을 받으면 같은 family의 5개 변형을 함께 재검토하고 전체 validate → 독립 리뷰 → package → tests를 다시 수행한다. 의미가 바뀐 이전 review digest는 패키징을 통과하지 못한다. 현재 인간 검토 상태는 PENDING이다.

실행 확인: Python 검사 13개 PASS. `node tests/check_viewer.mjs`로 기본 Test 제외, 필터·이동, 문자 그대로 표시, 리뷰 내보내기/가져오기·충돌/해시 거부, Test 파일 해시 게이트 로직을 확인했다. 브라우저 도구가 file://를 보안 정책으로 차단하여 실제 브라우저 시각·입력 검사는 NOT_RUN이다. 우회 서버나 다른 브라우저 경로를 사용하지 않았다.

# 08 · 학습 준비 상태

**WAITING_FOR_DATASET_APPROVAL**

B-1 환경 설치·토크나이저/형식 검증·300개 합성 데이터·전체 구조/독립 의미검토·오프라인 Viewer·검토 자료를 준비했다. 사용자 데이터셋 승인은 아직 없다. 모델 로드, 학습 목적 Forward/Backward, optimizer, LoRA 학습, 병합·배포는 모두 NOT_RUN.

예상 B-2 시작점은 WSL Ubuntu의 Unsloth GPT-OSS 전용 bnb 4bit QLoRA, batch 1, 길이 1024, packing off, r=8/alpha=16, accumulation=8, lr=1e-4다. 이 값은 실행 설정 확정이나 VRAM 적합성 검증 결과가 아니며 configs/training-proposal.json에 제안으로만 기록했다.

B-2에서는 사용자가 검토 결과를 승인하고 별도 학습 프롬프트를 제출한 뒤, GPU 가용량/호스트 디스크와 Blackwell kernel 호환성, 실제 backend collator의 labels 보존을 확인한다. 이어 16개 smoke에 대해서만 먼저 메모리·학습 경로를 검증한다. 1024보다 긴 9개는 2048 설정을 별도 검증하거나 적격 subset에서 명시적으로 제외하며 조용히 자르지 않는다.

현재 제한: 60개 가족의 통제 변형, 합성 도구 출력, MCP 단일 fixture, 실제 제품 E2E 미실행, 모델 품질·학습 수렴·GPU 학습 호환성 미입증. 데이터셋 준비 PASS를 제품 모델 품질 PASS나 학습 실행 허가로 해석하지 않는다.

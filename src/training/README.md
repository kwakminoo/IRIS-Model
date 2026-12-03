# B-2 경계

B-1에는 학습 entry point를 만들지 않는다. 사용자 승인 후 별도 B-2에서 pinned GPT-OSS backend, label 보존 collator, GPU kernel 및 VRAM을 확인한다. 제안은 configs/training-proposal.json이다.

## B-2 로컬 실험

2026-12-03 사용자가 준비된 합성 Train으로 로컬 1 epoch 실험을 승인했다. 이는 개인 데이터 사용, 모델 품질 인증, 병합 또는 제품 배포 승인이 아니다. B-1 문서의 이전 대기 상태는 역사적 기록으로 보존한다.

`python -m src.training.data RUN/data-validation.json`은 Train/Validation/Smoke만 읽고 기존 `check_sample` 및 `encode`로 입력과 labels를 재검증한다. Test는 읽지 않는다. `python -m pytest tests/test_training.py -q`는 마스킹·패딩·길이 초과 거부를 검사한다.

`python -m src.training.run --run RUN --phase smoke|maximum|train`은 날짜별 하위 디렉터리를 새로 생성한다. 실행 전 RUN에는 고정 revision의 `download-result.json`, `data-validation.json`, 8시간 이내의 Unix 시각 `deadline.json`, 동작 중인 Windows 모니터의 `host-latest.json`이 필요하다. `scripts/measure-training.ps1 -Run RUN`은 3초 간격으로 호스트/GPU/WSL을 측정한다. 종료 파일은 `monitor-current.json`에 기록된다.

Smoke는 1024 길이 16개/2 optimizer step, maximum은 1152 길이의 최장 8개/1 step이다. 각각 새 base+adapter로 시작하고 Validation 1개와 저장까지 실행한다. 본학습은 전체 Train 240개/30 step과 Validation 30개를 사용한다. 본학습 전 실제 최대 길이 단계의 평가·저장 통과와 자원 안정성을 검토한 `full-training-gate.json` (`status: PASS`, 고정 `revision`)이 필요하다. 패딩은 오른쪽에만 추가하며 기존 labels와 -100을 보존한다. 손실은 accumulation 그룹의 감독 대상 토큰 수로 가중한다.

LoRA r=8/alpha=16, lr=1e-4, batch=1, accumulation=8, packing off, worker=0, checkpointing, AdamW8bit를 사용한다. dtype은 설치된 Unsloth의 선택을 기록하며 base는 4bit를 유지한다. PyTorch 메모리 값은 bytes, GPU 샘플은 MiB다. 처리량은 실제 입력 토큰/감독 토큰/패딩 토큰을 분리한다.

매 40개 샘플 및 종료 시 adapter·optimizer·RNG·진행 위치를 새 체크포인트에 저장한다. `--resume CHECKPOINT`는 **직접 생성한 신뢰 가능한** `COMPLETE.json`이 있는 같은 단계의 체크포인트에만 사용한다. 현재 프로세스가 시간을 초과할 것으로 예상하면 완료된 optimizer step까지만 저장한다. 재개도 새 날짜별 하위 디렉터리에 저장한다. 자세한 실제 명령, 사용자 영역 컴파일러 경로, 실패/측정 결과는 `reports/iris-mk0/runs/20261203-024830/`에 남긴다.

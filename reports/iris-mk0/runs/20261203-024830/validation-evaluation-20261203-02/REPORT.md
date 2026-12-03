# IRIS MK0 체크포인트 검증 손실 평가

## 평가 요약

- 실행 상태: PASS; 어댑터 6개와 순정 기준 모델 1개 평가.
- 기존 본학습: `train-20261203-030042`. Resume, Smoke, Maximum 실험 제외. 중복 Step 30의 가중치 SHA-256 동일 확인 후 최종 저장본 사용.
- 전체 평가 시간(로드·무결성 검사 포함): 249.75초. 순수 forward 평가 합계: 59.39초.
- 최초 2.182888724, 최저 0.326651755 (Step 25), 최종 0.356873853. 최초 대비 최종 감소율 83.6513%.

## 실제 측정값

| Step | Train Loss | Validation Loss | Samples | Tokens | Seconds | Peak allocated GiB | Status |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | — | 2.182888724 | 30 | 1819 | 13.47 | 12.872 | PASS |
| 5 | 0.690064 | 0.757072772 | 30 | 1819 | 8.59 | 12.123 | PASS |
| 10 | 0.387655 | 0.436116297 | 30 | 1819 | 7.39 | 12.123 | PASS |
| 15 | 0.182039 | 0.359175815 | 30 | 1819 | 7.42 | 12.123 | PASS |
| 20 | 0.145019 | 0.335901708 | 30 | 1819 | 7.56 | 12.123 | PASS |
| 25 | 0.101163 | 0.326651755 | 30 | 1819 | 7.46 | 12.123 | PASS |
| 30 | 0.096782 | 0.356873853 | 30 | 1819 | 7.50 | 12.123 | PASS |

모든 Train Loss는 기존 step-metrics.csv와 원본 optimizer_step 로그의 일치를 확인한 값이다. Step 0 Train Loss는 존재하지 않는다. 평가하지 않은 Step은 채우지 않았다. Peak VRAM은 PyTorch allocated 최대값이며 GPU 전체 메모리 사용량은 아니다. reserved 값과 어댑터 로드 시간은 CSV/JSON에 별도로 보존했다.

## 조건 및 재현성

- 기반 모델: `unsloth/gpt-oss-20b-unsloth-bnb-4bit`, revision `4e0b9dea13d69ffbe5b848cd5c9b01a32e85dd74`. 학습과 같은 사전 양자화 4bit 기반 모델을 사용했다. 순정은 이 revision에 학습 어댑터가 없는 상태를 뜻하며 원본 BF16 모델과의 비교가 아니다.
- 기존 WSL 환경 및 패키지 버전 일치 확인. BF16 모델/4bit 연산 dtype, max sequence 1152, batch 1, 오른쪽 패딩, use_cache=False, model.eval(), torch.no_grad(). Optimizer 생성·backward·학습·병합 없음.
- 같은 토크나이저로 기존 Validation 소스를 다시 인코딩하여 input_ids/attention_mask/labels가 정확히 일치하는지 확인했다. Harmony template, System/Developer 지시, Tool schema, 마스킹과 순서를 유지했다.
- 감독 대상은 원래 학습과 같은 assistant 프레임(헤더·종료 토큰 포함)이며 System/User/Tool 결과 및 패딩 labels=-100. shifted labels[1:]의 감독 토큰 수로 샘플 평균 loss를 가중 집계했다.
- 평가마다 Validation 30개, 감독 토큰 1,819개. 체크포인트 로딩 후 모든 어댑터 텐서가 저장본과 정확히 같은지 확인했다.
- 원본 파일 전후 SHA-256 일치: True. 체크포인트별 선택·제외 사유는 checkpoint-inventory.json 참조. Test 데이터 접근 없음.
- 기존 최종 Loss 0.356873852802, 재평가 0.356873852802, 차이 +0. 샘플별 최대 절대 차이 0.

## 분석

1. 순정 대비 검증 손실은 83.65% 감소했다. 이는 감독 토큰 예측 손실의 감소이며 작업 성공률이나 정확도 향상률이 아니다.
2. 측정된 검증 손실 상승 구간: [(25, 30)]. 저장된 시점 사이의 변동은 알 수 없다.
3. Step 25→30: Train 0.101163→0.096782, Validation 0.326652→0.356874 (9.25% 상승) Step별 Train Loss는 매번 다른 샘플 묶음에서 나온 값이므로 직접 비교에 한계가 있다.
4. 학습 후반의 Train 감소·Validation 상승은 과적합 시작을 의심할 수 있는 신호다. 그러나 단일 실행, 작은 검증셋과 한 번의 반등만으로 확정할 수 없다. 측정점 사이의 추세와 실행 간 변동은 알 수 없다.
5. 최저 체크포인트: `/mnt/c/Users/kwakm/Desktop/Cusor-Project/IRIS-Model/reports/iris-mk0/runs/20261203-024830/train-20261203-030042/checkpoint-0200-periodic`.
6. Step 25와 최종 Step 30을 후속 실행 평가에서 비교할 수 있다. 실제 실행 평가는 이번 작업에서 수행하지 않았다.
7. Validation 30개는 6개의 합성 시나리오 family(a03, e03, m03, n03, n07, w03)로 구성된다. 같은 family의 변형들이므로 30개의 독립적인 실제 업무를 대표하지 않는다. 범주: Native 및 MCP 도구 사용, Wiki 및 메모리, 다단계 작업 수행, 사용자 승인 및 권한 관리, 오류 처리 및 복구. 실제 사용자 입력·장기 작업·도구 실행 성공의 일반화 근거는 제한적이다.
8. MK0의 제한된 학습 가능성 검증 목표는 학습 및 미학습 family의 감독 토큰 손실 감소라는 범위에서 뒷받침된다. 제품 품질, 안전성, 실제 도구 실행 능력 검증을 대체하지 않는다.

## 그래프 및 코드

세 그래프는 실제 측정점만 사용한 16:9, 4800×2700, 300 DPI PNG와 SVG이다. 주황색 연결선은 시각적 보조선이며 중간 측정값을 뜻하지 않는다. train-step-metrics.csv는 원본 복사본이다.

- `01-train-validation-loss.png` / `.svg`: 학습 손실과 검증 손실, 최근 최대 5 Step 이동평균.
- `02-validation-loss-trend.png` / `.svg`: 실제 체크포인트 검증 손실과 값.
- `03-validation-before-after.png` / `.svg`: 순정과 최저/최종 모델 비교.
- `validation-metrics.csv`, `validation-metrics.json`, `validation-sample-metrics.csv`.
- `evaluate-checkpoints.py`: 실행한 평가 코드 보존본. 프로젝트 루트에서 `python -m src.evaluation.checkpoints <phase> --output <새 폴더>`로 실행.
- `plot-validation.py`: `python scripts/plot-validation.py <평가 폴더>`로 실행. 기존 이미지는 덮어쓰지 않는다.

불필요한 전체 회귀 테스트, 재학습, Test/벤치마크 실행, 모델 병합/QAT, GitHub push는 수행하지 않았다.

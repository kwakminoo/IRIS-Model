# IRIS-Model

## IRIS-MK0 B-1 데이터셋·환경 준비

상태: **WAITING_FOR_DATASET_APPROVAL**. 합성 데이터 300개 준비와 검증을 완료했으며 학습은 실행하지 않았습니다.

- `tools/dataset-viewer/index.html`을 더블클릭하면 오프라인 검토 화면이 열립니다. 설치나 서버 실행은 필요 없습니다.
- `reports/iris-mk0/preparation/sample-showcase.md`: 요청하신 카테고리별 3개, 총 21개 예시의 요청·호출·합성 결과·최종 응답.
- `datasets/iris-mk0-v0.1/data_card.md`: 구성·출처·사용 범위·한계. 60개 family × 5개 변형이며 Train 240 / Validation 30 / Test 30입니다.
- Viewer의 “대표 Train 30개”부터 확인하고 승인·수정 요청·제외 의견을 `review_results.json`으로 내보내세요. Test는 별도 읽기 화면에서 파일을 직접 선택해야 열립니다.
- `reports/iris-mk0/preparation/01-...08-*.md`: 초기화부터 학습 진입 조건까지 단계별 보고서.

| 경로 | B-1 역할 |
|---|---|
| configs / contracts | 고정 모델·제안 설정 / IRIS 소스·도구·실행 계약 |
| datasets / src/dataset | 버전별 합성 데이터·해시 / 생성·검증 |
| scripts / tests | WSL 재현·스냅샷·패키징 / 결정론적 검사 |
| src/training / src/evaluation / experiments | B-2 경계와 미실행 상태 문서 |
| reports / docs / tools | 단계별 근거 / 재현 안내 / 오프라인 Viewer |

WSL Ubuntu에서 별도 가상환경을 재현하고 데이터만 검증합니다:

```bash
bash scripts/setup-wsl.sh
VENV="${IRIS_TRAINING_HOME:-$HOME/.iris-light/training}/iris-mk0-b1-venv"
"$VENV/bin/python" scripts/prepare_tokenizer.py
"$VENV/bin/python" -m src.dataset.validate
"$VENV/bin/python" scripts/package_dataset.py
"$VENV/bin/python" -m pytest -q
```

`prepare_tokenizer.py`는 고정 revision의 tokenizer/config 6개만 다운로드합니다. 모델 가중치를 로드하지 않습니다. 기본 외부 저장소는 `~/.iris-light/training`, 변경은 `IRIS_TRAINING_HOME`으로 지정합니다. 데이터 의미를 수정하면 독립 리뷰의 digest가 달라져 패키징이 중단되며 재검토가 필요합니다. 자세한 재현 절차는 `docs/b1-reproduction.md`를 참고하세요.

기존 환경·사용자 데이터·음성 실험은 B-1 데이터 제작에 사용하지 않았으며 아래 기존 안내를 보존합니다.

IRIS 모델 개발 기획, 학습 환경 확인 스크립트, 데이터셋 검토 및 음성 모델 실험을 보관합니다.

- `1차_아이리스_모델_개발_기획서.pdf`: 개발 기획서
- `train-env.ps1`, `verify-training-env.py`: 로컬 학습 환경 활성화 및 확인
- `dataset_review/`: 수집·검토 절차와 학습 시드 10건
- `voice-labs/`: Haru 및 Sophon 실행 안내와 스크립트

Haru 코드는 원본 저장소의 특정 커밋을 서브모듈로 고정합니다. 함께 내려받으려면:

```bash
git clone --recurse-submodules https://github.com/kwakminoo/IRIS-Model.git
```

이미 복제했다면 `git submodule update --init --recursive`를 실행하세요.

개인 대화 원본·검토 목록, 모델 가중치, 가상환경, 캐시·임시 파일은 로컬에만 보관하며 GitHub에 포함하지 않습니다. 실행에는 별도 모델과 환경 설정이 필요합니다. Sophon 실행 코드는 WSL의 별도 디렉터리에 있으며 이 저장소에는 시작 스크립트만 포함됩니다.

학습 시드 형식 확인:

```bash
python dataset_review/train_v1/validate.py
```

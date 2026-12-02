# IRIS-Model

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

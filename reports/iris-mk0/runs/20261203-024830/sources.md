# 확인한 근거

조회일: 2026-12-03 KST.

- [Unsloth 공식 GPT-OSS fine-tuning](https://unsloth.ai/docs/models/gpt-oss-how-to-run-and-fine-tune/tutorial-how-to-fine-tune-gpt-oss): linearized bnb 4bit 모델, 초기 길이 1024, LoRA 경로.
- [Unsloth 공식 Flex Attention 설명](https://unsloth.ai/docs/models/gpt-oss-how-to-run-and-fine-tune/long-context-gpt-oss-training): GPT-OSS attention sink와 backward 지원 경로. 문서상의 VRAM 주장은 이 PC 실측으로 대체했다.
- [공식 예제 노트북](https://github.com/unslothai/notebooks/blob/main/nb/gpt-oss-(20B)-Fine-tuning.ipynb): 현재 온라인 설치 예제를 무작정 적용하지 않고 설치된 backend를 먼저 확인했다.
- [고정 모델 revision](https://huggingface.co/unsloth/gpt-oss-20b-unsloth-bnb-4bit/tree/4e0b9dea13d69ffbe5b848cd5c9b01a32e85dd74): `model-manifest.json`에 revision, LFS hash와 크기 보존. 네 safetensors shard의 SHA-256을 다운로드 후 대조했다.
- 실제 로컬 `unsloth/models/loader.py`: `backend-dtype-policy.txt`에 관련 코드를 보존. float16 기기에서의 float32 강제 정책과 BF16 지원 기기 경로를 구별했다. 이 실행에서 `dtype=None`의 실선택은 BF16이고 base weight는 NF4 4bit다.
- 실제 attention closure: maximum/train 하위 디렉터리 `attention-forward.txt`. config의 `eager` 문자열이나 xformers import 경고만으로 실행 backend를 판정하지 않았다. 학습 분기의 실제 `flex_attention_with_sink`와 평가 분기를 코드와 full-model 실행으로 확인했다.
- 기존 `src/dataset/validate.py`의 `check_sample`/`encode`, `configs/model.json`, `configs/training-proposal.json`, B-1 재현/준비 문서. 원래 label 정책 및 validation을 재사용했다.

# 02 · 하드웨어 및 환경

Windows 11 Home build 26200, Ryzen 7 9700X, RAM 약 47.06 GiB. RTX 5070 Ti 16,303 MiB, Compute Capability 12.0, driver 610.88. C: 조사 당시 약 205.9 GiB 여유. WSL의 논리 파일시스템 여유는 호스트 실제 여유와 같지 않으므로 대용량 다운로드 전 호스트 여유를 다시 확인한다.

WSL2 Ubuntu 24.04.4 LTS, kernel 6.6.87.2, Python 3.12.16. 독립 환경 설치와 `uv pip check` 통과. 실제 버전·GPU 점유 측정은 `environment.json`, 의존성 전체 pin은 루트 `requirements-wsl.lock.txt` 참조. 설치 버전: torch 2.14.1, transformers 5.17.0, trl 1.15.0, peft 0.22.0, bitsandbytes 0.50.2, triton 3.8.0, unsloth 및 zoo 2026.11.13.

GPU 사용량은 계속 변하는 값이며 보고 JSON은 측정 시점 snapshot이다. 기존 프로세스를 종료하지 않았고 모델 가중치 다운로드·GPU Forward·Backward·kernel compilation을 실행하지 않았다. torch/Unsloth runtime import를 통한 GPU 호환성 확인도 NOT_RUN이다. 따라서 dependency resolution PASS를 실제 학습 가능 PASS로 해석하지 않는다.

선택 경로는 `unsloth/gpt-oss-20b-unsloth-bnb-4bit`의 고정 revision을 사용하는 GPT-OSS 전용 4bit QLoRA다. 원본 MoE MXFP4 경로에 일반 QLoRA 예제를 그대로 적용하거나 Ollama GGUF를 직접 학습하지 않는다. [Unsloth GPT-OSS 가이드](https://unsloth.ai/docs/models/gpt-oss-how-to-run-and-fine-tune/tutorial-how-to-fine-tune-gpt-oss)는 20B QLoRA에 약 14 GB, 16 GB 가용 VRAM을 권장한다. 이 PC의 16 GB는 여유가 작으므로 B-2 smoke로 실제 사용량을 확인해야 한다.

참고: [Unsloth Windows/WSL](https://unsloth.ai/docs/get-started/install/windows-installation), [NVIDIA CUDA on WSL](https://docs.nvidia.com/cuda/wsl-user-guide/index.html), [OpenAI GPT-OSS fine-tuning](https://developers.openai.com/cookbook/articles/gpt-oss/fine-tune-transfomers), [Hugging Face recipes](https://github.com/huggingface/gpt-oss-recipes). OpenAI의 고메모리 예제는 이 PC에서의 적합성 증거로 사용하지 않았다. 신규 Windows 기능 활성화·재부팅·관리자 작업은 필요하지 않았다.

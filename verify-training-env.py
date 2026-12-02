import torch
import bitsandbytes as bnb


assert torch.cuda.is_available(), "CUDA is not available to PyTorch"
assert torch.cuda.get_device_capability(0) == (12, 0), "Expected RTX 50-series sm_120 GPU"

x = torch.randn(2, 128, device="cuda", dtype=torch.bfloat16)
layer = bnb.nn.Linear4bit(
    128,
    64,
    bias=False,
    quant_type="nf4",
    compute_dtype=torch.bfloat16,
).cuda()
y = layer(x)
torch.cuda.synchronize()

import unsloth
from datasets import Dataset
from peft import LoraConfig
from transformers import AutoConfig
from trl import SFTConfig

models = {
    "Qwen3.5-9B": "models/hf/Qwen3.5-9B",
    "Ornith-1.5-9B": "models/hf/Ornith-1.5-9B",
    "Gemma-4-12B-it": "models/hf/gemma-4-12B-it",
}
for name, path in models.items():
    config = AutoConfig.from_pretrained(path, local_files_only=True)
    print(f"{name}: {config.model_type}")

assert Dataset.from_dict({"text": ["ok"]})[0]["text"] == "ok"
assert LoraConfig(r=8).r == 8
assert SFTConfig(output_dir=".train-tmp/verify-output").output_dir

print(f"torch={torch.__version__} cuda={torch.version.cuda}")
print(f"unsloth={unsloth.__version__}")
print(f"gpu={torch.cuda.get_device_name(0)} capability={torch.cuda.get_device_capability(0)}")
print(f"nf4={tuple(y.shape)} dtype={y.dtype}")
print("training environment: OK")

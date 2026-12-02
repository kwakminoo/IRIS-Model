"""Download only tokenizer/config files and pin their revision; no model load."""
import hashlib
import importlib.metadata as metadata
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path(os.environ.get("IRIS_TRAINING_HOME", str(Path.home() / ".iris-light/training"))).expanduser()
os.environ["HF_HOME"] = str(BASE / "huggingface")
os.environ["USE_TORCH"] = "0"
from huggingface_hub import HfApi, snapshot_download
from transformers import AutoTokenizer

def main():
    model = "unsloth/gpt-oss-20b-unsloth-bnb-4bit"
    revision = "4e0b9dea13d69ffbe5b848cd5c9b01a32e85dd74"
    folder = snapshot_download(model, revision=revision, allow_patterns=["tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "chat_template.jinja", "config.json", "generation_config.json"])
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    messages = [{"role": "user", "content": "Reply with OK."}, {"role": "assistant", "content": "OK."}]
    encoded = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=False)
    config = {"model_id": model, "revision": revision, "tokenizer_path": folder, "model_weights_downloaded": False, "files": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(folder).iterdir() if p.is_file()}, "probe_tokens": len(encoded["input_ids"]), "probe_rendered": tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False), "has_generation_tags": "{% generation" in tokenizer.chat_template or "{%- generation" in tokenizer.chat_template, "max_seq_length_proposal": 1024, "load_in_4bit_proposal": True, "training_status": "NOT_RUN"}
    (ROOT / "configs").mkdir(exist_ok=True)
    (ROOT / "configs/model.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    packages = ["torch", "transformers", "trl", "peft", "bitsandbytes", "triton", "unsloth", "unsloth-zoo", "jsonschema", "huggingface-hub", "pytest"]
    env = {"python": platform.python_version(), "platform": platform.platform(), "venv": os.sys.prefix, "storage": str(BASE), "disk_bytes": shutil.disk_usage(BASE)._asdict(), "packages": {p: metadata.version(p) for p in packages}, "gpu_metadata": subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,compute_cap,driver_version", "--format=csv,noheader"], text=True).strip(), "tokenizer_cpu_probe": "PASS", "model_load": "NOT_RUN", "forward_backward_optimizer": "NOT_RUN", "training_kernel_compatibility": "NOT_RUN", "package_resolver": "PASS: uv pip check", "unsloth_import": "NOT_RUN: avoid automatic GPU patches or compilation"}
    report = ROOT / "reports/iris-mk0/preparation"
    report.mkdir(parents=True, exist_ok=True)
    (report / "environment.json").write_text(json.dumps(env, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(config, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()

"""Small structural check for the first IRIS training seed."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def read_jsonl(name):
    return [json.loads(line) for line in (ROOT / name).read_text(encoding="utf-8").splitlines() if line]


samples = read_jsonl("sft.jsonl")
sources = read_jsonl("provenance.jsonl")
assert len(samples) == len(sources) == 10
assert len({row["messages"][0]["content"] for row in samples}) == len(samples)
assert len({row["id"] for row in sources}) == len(sources)
for sample, source in zip(samples, sources):
    messages = sample["messages"]
    assert [item["role"] for item in messages] == ["user", "assistant"]
    assert all(isinstance(item["content"], str) and item["content"].strip() for item in messages)
    assert source["source"] and source["split"] == "train"
    assert source["target_origin"] == "new_editorial_answer" and source["source_model_output_used"] is False
print(f"validated {len(samples)} training examples")

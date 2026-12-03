"""Preserve the reviewed token labels; never truncate or open the Test split."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'datasets/iris-mk0-v0.1'


def read_rows(name):
    if name not in {'train', 'validation', 'smoke_train'}:
        raise ValueError('Only Train, Validation and Smoke are allowed')
    return [json.loads(line) for line in (DATA / f'{name}.tokens.jsonl').read_text().splitlines()]


def preserved_batch(row, length, pad_id):
    n = len(row['input_ids'])
    if n > length:
        raise ValueError(f"{row['sample_id']}: {n} tokens exceed {length}; truncation forbidden")
    if not n or len(row['attention_mask']) != n or len(row['labels']) != n:
        raise ValueError('Mismatched token arrays')
    if any(m != 1 for m in row['attention_mask']):
        raise ValueError('Expected unpadded source data')
    if not any(v != -100 for v in row['labels'][1:]) or -100 not in row['labels']:
        raise ValueError('Expected supervised and masked tokens')
    if any(label != -100 and label != token for token, label in zip(row['input_ids'], row['labels'])):
        raise ValueError('Labels differ from source tokens')
    return {key: [row[key] + [pad] * (length - n)] for key, pad in
            [('input_ids', pad_id), ('attention_mask', 0), ('labels', -100)]}


def validate_sources(output):
    # Existing validator imports Transformers without Torch; run this in its own process.
    from src.dataset.validate import check_sample, encode
    from transformers import AutoTokenizer
    config = json.loads((ROOT / 'configs/model.json').read_text())
    tokenizer = AutoTokenizer.from_pretrained(config['tokenizer_path'], local_files_only=True)
    schemas = {s['function']['name']: s for s in json.loads((ROOT / 'contracts/tool_schemas.json').read_text())['tools']}
    result = {'status': 'PASS', 'test_opened': False, 'files': {}, 'splits': {}}
    train_ids = set()
    for name, expected in [('train', 240), ('validation', 30), ('smoke_train', 16)]:
        sources = [json.loads(line) for line in (DATA / f'{name}.jsonl').read_text().splitlines()]
        tokens = read_rows(name)
        assert len(tokens) == len(sources) == expected
        by_id = {r['sample_id']: r for r in sources}
        assert len(by_id) == expected
        for row in tokens:
            source = by_id[row['sample_id']]
            assert source['split'] == ('validation' if name == 'validation' else 'train')
            assert source['provenance']['real_user_data'] is False
            assert source['provenance']['generation'] == 'authored deterministic synthetic family with five variants'
            assert not check_sample(source, schemas), source['sample_id']
            encoded, _ = encode(source, tokenizer)
            assert all(encoded[k] == row[k] for k in ['input_ids', 'attention_mask', 'labels'])
            preserved_batch(row, 2048, tokenizer.pad_token_id)
        ids = {r['sample_id'] for r in tokens}
        assert ids == set(by_id) and len(ids) == expected
        if name == 'train': train_ids = ids
        elif name == 'smoke_train': assert ids <= train_ids
        else: assert not ids & train_ids
        result['splits'][name] = {'count': expected, 'max_tokens': max(len(r['input_ids']) for r in tokens),
                                 'tokens': sum(len(r['input_ids']) for r in tokens),
                                 'over_1024': sum(len(r['input_ids']) > 1024 for r in tokens)}
        for suffix in ['.jsonl', '.tokens.jsonl']:
            p = DATA / (name + suffix)
            result['files'][str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    Path(output).write_text(json.dumps(result, indent=2))
    print(json.dumps(result['splits']))


if __name__ == '__main__':
    import sys
    validate_sources(sys.argv[1])

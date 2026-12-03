"""Evaluate an existing non-resumed training run without updating or saving weights."""
import argparse
import ast
import csv
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import shutil
import time
import traceback

from src.training.data import ROOT, read_rows, preserved_batch


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def weighted_loss(rows):
    if not rows or any(r['supervised_tokens'] <= 0 or not math.isfinite(r['loss']) for r in rows):
        raise ValueError('Expected finite losses and positive supervised token counts')
    return sum(r['loss'] * r['supervised_tokens'] for r in rows) / sum(r['supervised_tokens'] for r in rows)


def inventory(phase):
    settings = read(phase / 'settings.json')
    assert settings['phase'] == 'train' and settings['resume'] is None
    events = [json.loads(line) for line in (phase/'events.jsonl').read_text().splitlines()]
    by_samples = {e['samples']: e['step'] for e in events if e['event'] == 'optimizer_step'}
    found, selected = [], {}
    for checkpoint in sorted(phase.parent.glob('*/checkpoint-*')):
        if not checkpoint.is_dir():
            continue
        owner = read(checkpoint.parent/'settings.json')
        item = {'checkpoint': str(checkpoint), 'run_id': checkpoint.parent.name,
                'step': None, 'status': 'SKIP', 'reason': '', 'load_verified': False,
                'adapter_exists': (checkpoint/'adapter_model.safetensors').is_file()}
        found.append(item)
        if checkpoint.parent != phase:
            item['reason'] = 'resume verification' if owner.get('resume') else owner['phase'] + ' experiment'
            complete = read(checkpoint/'COMPLETE.json') if (checkpoint/'COMPLETE.json').exists() else {}
            item['step'] = complete.get('completed_samples', 0) // owner['gradient_accumulation']
            continue
        try:
            complete = read(checkpoint/'COMPLETE.json')
            step = by_samples[complete['completed_samples']]
            assert complete['phase'] == 'train'
            assert complete['completed_samples'] == step * settings['gradient_accumulation']
            config = read(checkpoint/'adapter_config.json')
            assert config['r'] == settings['r'] and config['lora_alpha'] == settings['alpha']
            assert settings['revision'] in config['base_model_name_or_path']
            assert item['adapter_exists']
            item.update(step=step, adapter_sha256=sha(checkpoint/'adapter_model.safetensors'))
            if step in selected:
                assert item['adapter_sha256'] == selected[step]['adapter_sha256'], 'Conflicting duplicate step'
                item['reason'] = 'identical duplicate optimizer step'
            else:
                item.update(status='PENDING', reason='original full training')
                selected[step] = item
        except Exception as error:
            item.update(status='FAIL', reason=repr(error))
    return found, [selected[k] for k in sorted(selected)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    phase, out = args.phase.resolve(), args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    shutil.copy2(__file__, out/'evaluate-checkpoints.py')
    settings, original = read(phase/'settings.json'), read(phase/'result.json')
    assert original['status'] == 'PASS'
    found, checkpoints = inventory(phase)
    write(out/'checkpoint-inventory.json', found)
    assert checkpoints
    protected = [p for p in phase.parent.glob('*/checkpoint-*/*') if p.is_file()]
    protected += [phase/name for name in ('events.jsonl', 'settings.json', 'result.json', 'runner-source.py', 'data-source.py')]
    protected += [ROOT/'datasets/iris-mk0-v0.1'/name for name in ('validation.jsonl', 'validation.tokens.jsonl')]
    before = {str(p): sha(p) for p in protected}
    write(out/'source-hashes-before.json', before)
    for name in ('validation.jsonl', 'validation.tokens.jsonl'):
        key = 'datasets/iris-mk0-v0.1/' + name
        assert sha(ROOT/key) == settings['data_hashes'][key]
    current = ast.parse((ROOT/'src/training/data.py').read_text())
    archived = ast.parse((phase/'data-source.py').read_text())
    for name in ('read_rows', 'preserved_batch'):
        assert ast.dump(next(n for n in current.body if isinstance(n, ast.FunctionDef) and n.name == name)) == ast.dump(
            next(n for n in archived.body if isinstance(n, ast.FunctionDef) and n.name == name)), name
    rows = read_rows('validation')
    assert len(rows) == original['validation_samples'] == 30
    snapshot = read(phase.parent/'download-result.json')
    config = read(ROOT/'configs/model.json')
    assert snapshot['status'] == 'PASS' and snapshot['revision'] == settings['revision'] == config['revision']
    for name, digest in config['files'].items():
        assert sha(Path(snapshot['path'])/name) == digest, name
    sources = [json.loads(line) for line in (ROOT/'datasets/iris-mk0-v0.1/validation.jsonl').read_text().splitlines()]
    packages = {key: importlib.metadata.version(key) for key in
                ('torch', 'unsloth', 'unsloth-zoo', 'transformers', 'peft', 'bitsandbytes', 'triton')}
    old_packages = dict(line.split('==') for line in (phase.parent/'packages-after.txt').read_text().splitlines() if '==' in line)
    assert all(old_packages[k] == v for k, v in packages.items())
    metadata = {'source_phase': str(phase), 'revision': settings['revision'], 'packages': packages,
                'max_seq_length': settings['max_seq_length'], 'validation_order': [r['sample_id'] for r in rows],
                'families': sorted({s['scenario_family_id'] for s in sources}),
                'categories': sorted({s['category'] for s in sources}),
                'original_validation_loss': original['validation_loss'], 'test_opened': False,
                'loss_weighting': 'sum(sample mean loss * supervised shifted tokens) / total supervised shifted tokens',
                'original_settings': settings, 'baseline': 'pinned 4bit base before adding any LoRA adapter'}
    write(out/'evaluation-metadata.json', metadata)
    for key, value in {'HF_HOME': '/home/kwakmw12/.iris-light/training/huggingface',
                       'CC': '/home/kwakmw12/.iris-light/training/build-tools/bin/cc',
                       'CXX': '/home/kwakmw12/.iris-light/training/build-tools/bin/c++',
                       'TOKENIZERS_PARALLELISM': 'false', 'UNSLOTH_ENABLE_FLEX_ATTENTION': '1',
                       'UNSLOTH_RETURN_LOGITS': '0', 'TORCHINDUCTOR_COMPILE_THREADS': '2'}.items():
        os.environ[key] = value
    from unsloth import FastLanguageModel
    import torch
    import bitsandbytes as bnb
    from peft import get_peft_model_state_dict, set_peft_model_state_dict
    from safetensors.torch import load_file
    torch.manual_seed(settings['seed'])
    torch.set_grad_enabled(False)
    print('Loading pinned base for evaluation only', flush=True)
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=snapshot['path'], max_seq_length=settings['max_seq_length'], dtype=None,
        load_in_4bit=True, full_finetuning=False, local_files_only=True, device_map={'': 0},
        use_gradient_checkpointing='unsloth')
    model.config.use_cache = False
    from src.dataset.validate import encode
    by_id = {s['sample_id']: s for s in sources}
    for row in rows:
        encoded, _ = encode(by_id[row['sample_id']], tokenizer)
        assert all(encoded[k] == row[k] for k in ('input_ids', 'attention_mask', 'labels'))
        preserved_batch(row, settings['max_seq_length'], tokenizer.pad_token_id)
    metadata['template_and_labels_reencoded_exactly'] = True
    metadata['pad_token_id'] = tokenizer.pad_token_id
    metrics, all_samples = [], []
    fields = ['step', 'checkpoint', 'validation_samples', 'supervised_tokens', 'validation_loss',
              'evaluation_seconds', 'load_seconds', 'peak_allocated_bytes', 'peak_reserved_bytes', 'status', 'error']

    def save_results():
        write(out/'validation-metrics.json', metrics)
        with (out/'validation-metrics.csv').open('w', encoding='utf-8-sig', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader(); writer.writerows(metrics)
        if all_samples:
            with (out/'validation-sample-metrics.csv').open('w', encoding='utf-8-sig', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=list(all_samples[0]))
                writer.writeheader(); writer.writerows(all_samples)
        write(out/'checkpoint-inventory.json', found)
        write(out/'evaluation-metadata.json', metadata)

    targets = [{'step': 0, 'checkpoint': snapshot['path']}] + checkpoints
    adapter_ready = False
    for target in targets:
        tick = time.perf_counter()
        record = dict.fromkeys(fields)
        record.update(step=target['step'], checkpoint=target['checkpoint'], status='FAIL', error='',
                      validation_samples=0, supervised_tokens=0)
        samples = []
        try:
            if target['step']:
                if not adapter_ready:
                    model = FastLanguageModel.get_peft_model(model, r=settings['r'], lora_alpha=settings['alpha'],
                        target_modules='all-linear', lora_dropout=0, bias='none',
                        use_gradient_checkpointing='unsloth', random_state=settings['seed'])
                    adapter_ready = True
                saved = load_file(str(Path(target['checkpoint'])/'adapter_model.safetensors'))
                set_peft_model_state_dict(model, saved)
                restored = get_peft_model_state_dict(model)
                assert restored.keys() == saved.keys()
                assert all(torch.equal(t.detach().cpu(), saved[n]) for n, t in restored.items())
                del saved, restored
                target['load_verified'] = True
            model.eval()
            model.requires_grad_(False)
            model.config.use_cache = False
            assert not model.training and not any(p.requires_grad for p in model.parameters())
            backend = {'model_dtype': str(model.dtype), 'bnb_compute_dtypes': sorted({str(m.compute_dtype)
                for m in model.modules() if isinstance(m, bnb.nn.Linear4bit)}),
                'attention_config': model.config._attn_implementation}
            assert backend['model_dtype'] == 'torch.bfloat16' and backend['bnb_compute_dtypes'] == ['torch.bfloat16']
            metadata.setdefault('backends', {})[str(target['step'])] = backend
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
            record['load_seconds'] = time.perf_counter() - tick
            torch.cuda.reset_peak_memory_stats()
            eval_start = time.perf_counter()
            with torch.no_grad():
                for row in rows:
                    batch = {k: torch.tensor(v, dtype=torch.long, device='cuda') for k, v in
                             preserved_batch(row, settings['max_seq_length'], tokenizer.pad_token_id).items()}
                    outputs = model(**batch, use_cache=False)
                    value = float(outputs.loss)
                    assert math.isfinite(value) and not outputs.loss.requires_grad
                    sample = {'step': target['step'], 'sample_id': row['sample_id'], 'loss': value,
                              'supervised_tokens': sum(v != -100 for v in row['labels'][1:]),
                              'input_tokens': len(row['input_ids'])}
                    samples.append(sample)
                    del outputs, batch
            torch.cuda.synchronize()
            record.update(validation_loss=weighted_loss(samples), status='PASS',
                          evaluation_seconds=time.perf_counter()-eval_start)
            target['status'] = 'PASS'
        except Exception as error:
            record['error'] = repr(error)
            target.update(status='FAIL', reason=repr(error))
            (out/f'step-{target["step"]}-error.txt').write_text(traceback.format_exc())
            record['evaluation_seconds'] = time.perf_counter()-tick
            torch.cuda.empty_cache()
        record.update(validation_samples=len(samples), supervised_tokens=sum(s['supervised_tokens'] for s in samples),
                      peak_allocated_bytes=torch.cuda.max_memory_allocated(), peak_reserved_bytes=torch.cuda.max_memory_reserved())
        all_samples.extend(samples)
        metrics.append(record)
        save_results()
        print(json.dumps(record), flush=True)
    after = {str(p): sha(p) for p in protected}
    write(out/'source-hashes-after.json', after)
    metadata.update(source_files_unchanged=before == after, total_seconds=time.perf_counter()-started)
    final = next((m for m in metrics if m['step'] == original['optimizer_steps'] and m['status'] == 'PASS'), None)
    if final:
        metadata['final_loss_difference'] = final['validation_loss']-original['validation_loss']
        previous = {e['sample_id']: e['loss'] for e in
                    (json.loads(line) for line in (phase/'events.jsonl').read_text().splitlines()) if e['event'] == 'validation_sample'}
        metadata['final_max_sample_difference'] = max(abs(s['loss']-previous[s['sample_id']])
                                                     for s in all_samples if s['step'] == final['step'])
    metadata['status'] = 'PASS' if before == after and all(m['status'] == 'PASS' for m in metrics) and not any(i['status'] == 'FAIL' for i in found) else 'FAIL'
    save_results()
    assert before == after, 'Source files changed during evaluation'
    print(json.dumps({'status': metadata['status'], 'output': str(out), 'seconds': metadata['total_seconds']}), flush=True)


if __name__ == '__main__':
    main()

"""One GPU QLoRA experiment with explicit gates, original labels and resumable saves."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import signal
import sys
import threading
import time
import traceback
from src.training.data import ROOT, read_rows, preserved_batch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', required=True, type=Path)
    parser.add_argument('--phase', required=True, choices=['smoke', 'maximum', 'train'])
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    out = run / (args.phase + '-' + time.strftime('%Y%m%d-%H%M%S'))
    out.mkdir(parents=True, exist_ok=False)
    (out/'runner-source.py').write_bytes(Path(__file__).read_bytes())
    (out/'data-source.py').write_bytes((ROOT/'src/training/data.py').read_bytes())
    deadline = json.loads((run / 'deadline.json').read_text())['unix_seconds']
    config = json.loads((ROOT / 'configs/model.json').read_text())
    verified = json.loads((run / 'data-validation.json').read_text())
    assert verified['status'] == 'PASS'
    for filename, sha in verified['files'].items():
        assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == sha, filename
    if args.phase == 'train':
        gate = json.loads((run / 'full-training-gate.json').read_text())
        assert gate['status'] == 'PASS' and gate['revision'] == config['revision']
    length = 1024 if args.phase == 'smoke' else 1152
    rows = read_rows('smoke_train' if args.phase == 'smoke' else 'train')
    if args.phase == 'maximum':
        rows = sorted(rows, key=lambda r: len(r['input_ids']), reverse=True)[:8]
    elif args.phase == 'train':
        random.Random(3407).shuffle(rows)
    validation = read_rows('validation')
    if args.phase == 'smoke':
        validation = [max((r for r in validation if len(r['input_ids']) <= length), key=lambda r: len(r['input_ids']))]
    elif args.phase == 'maximum':
        validation = [max(validation, key=lambda r: len(r['input_ids']))]
    settings = {'phase': args.phase, 'model': config['model_id'], 'revision': config['revision'],
                'max_seq_length': length, 'micro_batch': 1, 'gradient_accumulation': 8,
                'r': 8, 'alpha': 16, 'lr': 1e-4, 'epochs': 1, 'packing': False,
                'optimizer': 'bitsandbytes.AdamW8bit', 'weight_decay': 0.0, 'seed': 3407,
                'gradient_clip': 1.0, 'workers': 0, 'padding': 'right to configured length; labels=-100',
                'loss_weighting': 'mean over supervised shifted tokens in each accumulation group',
                'data_hashes': verified['files'], 'sample_order': [r['sample_id'] for r in rows],
                'resume': str(args.resume) if args.resume else None, 'command': sys.argv,
                'deadline_unix': deadline, 'dtype_request': 'None (installed backend selects dtype)'}
    (out / 'settings.json').write_text(json.dumps(settings, indent=2))
    os.environ['HF_HOME'] = '/home/kwakmw12/.iris-light/training/huggingface'
    os.environ['CC'] = '/home/kwakmw12/.iris-light/training/build-tools/bin/cc'
    os.environ['CXX'] = '/home/kwakmw12/.iris-light/training/build-tools/bin/c++'
    os.environ['TOKENIZERS_PARALLELISM'] = 'false'
    os.environ['UNSLOTH_ENABLE_FLEX_ATTENTION'] = '1'
    os.environ['UNSLOTH_RETURN_LOGITS'] = '0'
    os.environ['TORCHINDUCTOR_COMPILE_THREADS'] = '2'
    stage = 'import'
    started = time.time()
    stop = threading.Event()
    interrupted = []
    signal.signal(signal.SIGTERM, lambda *_: interrupted.append('SIGTERM'))
    signal.signal(signal.SIGINT, lambda *_: interrupted.append('SIGINT'))

    def emit(event, **values):
        record = {'utc': time.time(), 'elapsed': time.time()-started, 'stage': stage, 'event': event, **values}
        with (out / 'events.jsonl').open('a') as f:
            f.write(json.dumps(record) + '\n')
        print(json.dumps(record), flush=True)

    def set_stage(value):
        nonlocal stage
        stage = value
        (run / 'stage.txt').write_text(args.phase + ':' + stage)
        emit('stage_start')

    def monitor():
        with (out / 'wsl-resources.jsonl').open('a', buffering=1) as f:
            while not stop.is_set():
                mem = {k: int(v.strip().split()[0])*1024 for k,v in
                       (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
                vm = dict(line.split() for line in Path('/proc/vmstat').read_text().splitlines())
                f.write(json.dumps({'utc': time.time(), 'stage': stage, 'available_bytes': mem['MemAvailable'],
                                    'swap_used_bytes': mem['SwapTotal']-mem['SwapFree'],
                                    **{k: int(vm[k]) for k in ['pswpin','pswpout','pgmajfault','oom_kill']}})+'\n')
                stop.wait(3)

    threading.Thread(target=monitor, daemon=True).start()
    def guard():
        if interrupted: raise InterruptedError(interrupted[-1])
        if (run/'STOP_REQUESTED').exists(): raise InterruptedError((run/'STOP_REQUESTED').read_text())
        if time.time() > deadline-600: raise InterruptedError('Time budget: reserve 10 minutes for checkpoint/cleanup')
        host_path = run/'host-latest.json'
        if time.time()-host_path.stat().st_mtime > 30: raise InterruptedError('Host monitor stale')
        # Retry an in-progress small host snapshot write; never proceed with missing monitoring.
        for attempt in range(3):
            try: host = json.loads(host_path.read_text(encoding='utf-8-sig')); break
            except json.JSONDecodeError:
                if attempt == 2: raise
                time.sleep(.1)
        if host['committed_bytes']/host['commit_limit_bytes'] >= .88: raise InterruptedError('Host commit >=88%')
        mem = {k:int(v.strip().split()[0])*1024 for k,v in (line.split(':',1) for line in Path('/proc/meminfo').read_text().splitlines())}
        if mem['MemAvailable'] < 1024**3: raise InterruptedError('WSL MemAvailable below 1 GiB')
        if mem['SwapTotal']-mem['SwapFree'] > 512*1024**2: raise InterruptedError('WSL swap exceeds 512 MiB')

    model = optimizer = None
    completed = 0
    last_save = None
    try:
        guard()
        from unsloth import FastLanguageModel
        import torch
        import bitsandbytes as bnb
        from peft import get_peft_model_state_dict, set_peft_model_state_dict
        torch.manual_seed(3407)
        torch.cuda.reset_peak_memory_stats()

        def memory(event):
            torch.cuda.synchronize()
            emit(event, allocated=torch.cuda.memory_allocated(), reserved=torch.cuda.memory_reserved(),
                 peak_allocated=torch.cuda.max_memory_allocated(), peak_reserved=torch.cuda.max_memory_reserved())

        set_stage('model_load')
        snapshot = json.loads((run/'download-result.json').read_text())
        assert snapshot['revision'] == config['revision'] and snapshot['status'] == 'PASS'
        model, tokenizer = FastLanguageModel.from_pretrained(
            model_name=snapshot['path'], max_seq_length=length, dtype=None, load_in_4bit=True,
            full_finetuning=False, local_files_only=True, device_map={'': 0},
            use_gradient_checkpointing='unsloth')
        model.config.use_cache = False
        memory('model_loaded')
        assert any(isinstance(m, bnb.nn.Linear4bit) for m in model.modules())
        assert len(model.model.layers) == 24
        set_stage('lora')
        model = FastLanguageModel.get_peft_model(model, r=8, lora_alpha=16, target_modules='all-linear',
                    lora_dropout=0, bias='none', use_gradient_checkpointing='unsloth', random_state=3407)
        model.config.use_cache = False
        params = [p for p in model.parameters() if p.requires_grad]
        assert params and all('lora_' in n for n,p in model.named_parameters() if p.requires_grad)
        optimizer = bnb.optim.AdamW8bit(params, lr=1e-4, weight_decay=0)
        initial = get_peft_model_state_dict(model)
        initial_sha = hashlib.sha256()
        for name, tensor in sorted(initial.items()):
            initial_sha.update(name.encode()); initial_sha.update(tensor.detach().cpu().float().numpy().tobytes())
        emit('adapter_initial', sha256=initial_sha.hexdigest(), trainable_parameters=sum(p.numel() for p in params))
        del initial
        if args.resume:
            assert (args.resume/'COMPLETE.json').is_file(), 'Incomplete checkpoint cannot be resumed'
            old = json.loads((args.resume.parent/'settings.json').read_text())
            for key in ['model','revision','phase','max_seq_length','data_hashes','sample_order']:
                assert old[key] == settings[key], key
            from safetensors.torch import load_file
            saved_adapter = load_file(str(args.resume/'adapter_model.safetensors'))
            set_peft_model_state_dict(model, saved_adapter)
            restored_adapter = get_peft_model_state_dict(model)
            assert restored_adapter.keys() == saved_adapter.keys(), 'Adapter keys changed on resume'
            assert all(torch.equal(t.detach().cpu(), saved_adapter[n]) for n,t in restored_adapter.items()), 'Adapter restore differs'
            del saved_adapter, restored_adapter
            state = torch.load(args.resume/'training-state.pt', map_location='cpu', weights_only=False)
            optimizer.load_state_dict(state['optimizer'])
            completed = state['completed_samples']
            torch.set_rng_state(state['torch_rng']); torch.cuda.set_rng_state_all(state['cuda_rng'])
            emit('resumed', completed_samples=completed, checkpoint=str(args.resume), adapter_load_exact=True,
                 optimizer_state_entries=len(optimizer.state))
        attention = model.base_model.model.model.layers[0].self_attn
        import inspect
        forward = type(attention).forward
        closure = inspect.getclosurevars(forward)
        actual_forward = closure.nonlocals.get('forward_function', closure.globals.get('forward_function', forward))
        source = inspect.getsource(actual_forward)
        (out/'attention-forward.txt').write_text(source)
        emit('backend', attention_class=type(attention).__name__, forward_file=inspect.getfile(actual_forward),
             flex_in_source='flex_attention_with_sink' in source, model_dtype=str(model.dtype),
             bnb_compute_dtypes=sorted({str(m.compute_dtype) for m in model.modules() if isinstance(m,bnb.nn.Linear4bit)}),
             attention_config=model.config._attn_implementation)
        memory('lora_applied')

        def save(label):
            nonlocal last_save
            set_stage('save')
            torch.cuda.empty_cache()
            destination = out/f'checkpoint-{completed:04d}-{label}'
            destination.mkdir(exist_ok=False)
            model.save_pretrained(destination, safe_serialization=True)
            tokenizer.save_pretrained(destination)
            torch.save({'optimizer': optimizer.state_dict(), 'completed_samples': completed,
                        'torch_rng': torch.get_rng_state(), 'cuda_rng': torch.cuda.get_rng_state_all()}, destination/'training-state.pt')
            (destination/'COMPLETE.json').write_text(json.dumps({'completed_samples':completed,'phase':args.phase}))
            last_save = str(destination)
            memory('checkpoint_saved')

        def batch(row):
            return {k: torch.tensor(v, dtype=torch.long, device='cuda') for k,v in
                    preserved_batch(row,length,tokenizer.pad_token_id).items()}

        resumed_samples = completed
        train_start = time.time()
        for offset in range(completed,len(rows),8):
            guard()
            FastLanguageModel.for_training(model)
            group = rows[offset:offset+8]
            supervised = sum(sum(v != -100 for v in r['labels'][1:]) for r in group)
            optimizer.zero_grad(set_to_none=True)
            group_start = time.time()
            group_loss = 0.0
            before = next(p for n,p in model.named_parameters() if 'lora_B' in n).detach().clone()
            for row in group:
                guard()
                set_stage('forward')
                micro_start = time.time()
                outputs = model(**batch(row), use_cache=False)
                loss = outputs.loss
                if not torch.isfinite(loss): raise FloatingPointError('Nonfinite loss')
                raw_loss = float(loss.detach())
                weight = sum(v != -100 for v in row['labels'][1:])/supervised
                if offset == 0: memory('forward_completed')
                set_stage('backward')
                (loss*weight).backward()
                del outputs, loss
                torch.cuda.synchronize()
                group_loss += raw_loss*weight
                emit('microstep', sample_id=row['sample_id'], tokens=len(row['input_ids']),
                     supervised_tokens=sum(v != -100 for v in row['labels'][1:]), loss=raw_loss,
                     seconds=time.time()-micro_start)
                if offset == 0: memory('backward_completed')
            set_stage('optimizer')
            norm = torch.nn.utils.clip_grad_norm_(params,1.0,error_if_nonfinite=True)
            if float(norm) == 0: raise FloatingPointError('Zero gradient norm')
            optimizer.step()
            torch.cuda.synchronize()
            after = next(p for n,p in model.named_parameters() if 'lora_B' in n).detach()
            delta = float((after-before).abs().max())
            if not delta > 0: raise FloatingPointError('Adapter did not update')
            if not all(bool(torch.isfinite(p).all()) for p in params): raise FloatingPointError('Nonfinite adapter')
            completed = offset+len(group)
            seconds = time.time()-group_start
            emit('optimizer_step', step=completed//8, samples=completed, loss=group_loss, gradient_norm=float(norm),
                 adapter_max_delta=delta, seconds=seconds, input_tokens=sum(len(r['input_ids']) for r in group),
                 padded_tokens=length*len(group), supervised_tokens=supervised,
                 estimated_remaining_seconds=(len(rows)-completed)*seconds/len(group))
            memory('optimizer_completed')
            optimizer.zero_grad(set_to_none=True)
            guard()
            if args.phase == 'train' and completed%40 == 0: save('periodic')
            if time.time()+(len(rows)-completed)*seconds/len(group) > deadline-600:
                raise InterruptedError('Estimated completion exceeds remaining time')
        training_seconds = time.time()-train_start
        set_stage('validation')
        model.eval()
        total_loss = total_targets = 0
        with torch.no_grad():
            for row in validation:
                guard()
                outputs = model(**batch(row),use_cache=False)
                value = float(outputs.loss)
                if not __import__('math').isfinite(value): raise FloatingPointError('Nonfinite validation loss')
                count = sum(v != -100 for v in row['labels'][1:])
                total_loss += value*count; total_targets += count
                del outputs
                emit('validation_sample',sample_id=row['sample_id'],tokens=len(row['input_ids']),loss=value)
        memory('validation_completed')
        save('final')
        result = {'status':'PASS','phase':args.phase,'samples':completed,'optimizer_steps':completed//8,
                  'resumed_samples':resumed_samples,'new_samples':completed-resumed_samples,
                  'validation_samples':len(validation),'validation_loss':total_loss/total_targets,
                  'training_seconds':training_seconds,'elapsed_seconds':time.time()-started,'checkpoint':last_save,
                  'max_allocated_bytes':torch.cuda.max_memory_allocated(),'max_reserved_bytes':torch.cuda.max_memory_reserved(),
                  'initial_adapter_sha256':initial_sha.hexdigest(),'revision':config['revision']}
        (out/'result.json').write_text(json.dumps(result,indent=2))
        emit('PASS',**result)
    except BaseException as error:
        failure_stage = stage
        (out/'traceback.txt').write_text(traceback.format_exc())
        if isinstance(error,InterruptedError) and model is not None and optimizer is not None and completed:
            optimizer.zero_grad(set_to_none=True)
            try: save('interrupted')
            except Exception: (out/'save-failure.txt').write_text(traceback.format_exc())
        result = {'status':'STOPPED' if isinstance(error,InterruptedError) else 'FAIL', 'stage':failure_stage,
                  'error':repr(error),'completed_samples':completed,'checkpoint':last_save,'elapsed_seconds':time.time()-started}
        (out/'result.json').write_text(json.dumps(result,indent=2))
        emit('failed',**result)
        raise
    finally:
        stop.set()


if __name__ == '__main__':
    main()

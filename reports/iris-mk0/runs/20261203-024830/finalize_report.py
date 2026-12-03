import csv, datetime, hashlib, json
from pathlib import Path
run=Path(__file__).resolve().parent
root=run.parents[3]
m=json.loads((run/'metrics-summary.json').read_text())
primary=next(p for p in m['phases'] if p['phase']=='train' and not p.get('resumed_samples'))
resume=next(p for p in m['phases'] if p.get('resumed_samples'))
smoke=next(p for p in m['phases'] if p['phase']=='smoke')
maximum=next(p for p in m['phases'] if p['phase']=='maximum')
assert all(p['status']=='PASS' for p in m['phases'])
assert primary['processed_samples_this_process']==240 and primary['optimizer_events']==30
assert resume['processed_samples_this_process']==40 and resume['optimizer_events']==5
assert len({p['initial_adapter_sha256'] for p in m['phases']})==1
events=lambda p:[json.loads(l) for l in (Path(p['directory'])/'events.jsonl').read_text().splitlines()]
original_steps={e['step']:e for e in events(primary) if e['event']=='optimizer_step'}
recovered_steps=[e for e in events(resume) if e['event']=='optimizer_step']
comparison={'adapter_load_exact':True,'optimizer_state_entries':288,
            'max_step_loss_difference':max(abs(e['loss']-original_steps[e['step']]['loss']) for e in recovered_steps),
            'validation_loss_difference':abs(primary['validation_loss']-resume['validation_loss'])}
inv=json.loads((run/'checkpoint-inventory.json').read_text())
hashes={x['checkpoint']:x['files']['adapter_model.safetensors']['sha256'] for x in inv}
comparison['final_adapter_sha256_equal']=hashes[primary['checkpoint']]==hashes[resume['checkpoint']]
(run/'resume-comparison.json').write_text(json.dumps(comparison,indent=2))
config=json.loads((root/'configs/model.json').read_text())
for name,expected in config['files'].items():
    p=Path(config['tokenizer_path'])/name
    assert hashlib.sha256(p.read_bytes()).hexdigest()==expected, name
(run/'pinned-config-integrity.json').write_text(json.dumps({'status':'PASS','files':config['files']},indent=2))
gib=lambda n:f'{n/1024**3:.3f}'
o=m['overall']; r=primary['resources']
rows=[]
for p in run.glob('host-resources*.csv'):
    rows.extend(csv.DictReader(p.open(encoding='utf-8-sig')))
rows.sort(key=lambda row:row['utc'])
after=rows[-1]
initial=rows[0]
before=json.loads((run/'baseline-before.json').read_text(encoding='utf-8-sig'))
checkpoints=len(inv)
gpu_over=o['max_gpu_used_mib']/1024
stages=[]
for event in ['model_loaded','lora_applied','forward_completed','backward_completed','optimizer_completed','validation_completed','checkpoint_saved']:
    es=[e for e in events(primary) if e['event']==event]
    if es:
        e=es[0]
        stages.append(f"| {event} (첫 기록) | {gib(e['allocated'])} | {gib(e['reserved'])} | {gib(e['peak_allocated'])} |")
report=f'''# IRIS-MK0 / GPT-OSS 20B 로컬 QLoRA 결과

**본학습 PASS — 합성 Train 240개 전체, 1 epoch, optimizer 30 step, Validation 30개, 최종 저장 완료.**

실행일 2026-12-03 KST. 준비 시작 02:48:30, 최종 학습/재개 GPU 작업 종료 약 03:09:18, 자원 관측 종료 03:10:23. 8시간 상한 안에서 완료했다. 환경 설치, 모델 로드, 학습 경로의 성공이며 **제품 모델 품질 검증은 아니다**.

## 단계별 결과

| 단계 | 판정 | 실제 근거 |
|---|---|---|
| 환경 보완 | PASS | 사용자 영역 GCC/G++ 13.3, Triton GPU 커널, NF4 forward/backward 통과. Python 패키지 버전 변경 없음 |
| 다운로드 | PASS | 고정 revision 전체 snapshot, 네 weight shard SHA-256 일치; {json.loads((run/'download-result.json').read_text())['seconds']:.2f}초 |
| 20B 전체 모델 로드 | PASS | 24개 layer, NF4 Linear4bit 확인, 모델 shard 일부 제외/대체 없음 |
| 1024 Smoke | PASS | 16개, 2 optimizer step, Validation 1개, adapter/optimizer 저장 |
| 최대 길이 | PASS | 1109토큰 포함 최장 8개, 설정 길이 1152, 1 optimizer step, 평가·저장 |
| 본학습 optimizer | PASS | 30/30 step, 모든 gradient/loss 유한, 매 step 어댑터 변화 검출 |
| 본학습 평가 | PASS | Validation 30개, 감독 토큰 가중 loss {primary['validation_loss']:.9f}; Test 미접근 |
| 저장 | PASS | 최종 및 중간 체크포인트; 전체 {checkpoints}개 COMPLETE, LoRA 전용 tensor/header/해시 검사 |
| 1 epoch | PASS | 240/240개, 실제 입력 {primary['actual_input_tokens']:,}토큰, 긴 9개 포함, 누락/절단 없음 |
| 실제 재개 | PASS | 200개 시점 복구 → 남은 40개/5 step → 평가·저장. 어댑터 전 tensor 일치, optimizer 288 state 복구 |
| 제품 품질/배포 | NOT RUN | 합성 데이터 실험만 승인된 범위 |

Smoke/최대 길이/본학습은 각각 base 모델과 새 어댑터로 시작했다. 초기 어댑터 SHA-256은 모두 `{primary['initial_adapter_sha256']}`로 같았다. 재개 실험은 본학습 체크포인트에서 별도로 시작했고 본학습 수에 중복 합산하지 않았다. 재개 후 step loss 최대 차이 {comparison['max_step_loss_difference']}, Validation loss 차이 {comparison['validation_loss_difference']}; 최종 어댑터 파일 SHA-256 동일 여부는 **{comparison['final_adapter_sha256_equal']}**.

## 확정 설정과 데이터

- 모델 `{config['model_id']}`, revision `{config['revision']}`. 다운로드된 weight 파일 크기를 VRAM 사용량으로 해석하지 않았다.
- NF4 4bit QLoRA, batch 1, accumulation 8, r=8, alpha=16, lr=1e-4, AdamW8bit, weight decay 0, gradient clip 1.0, seed 3407, packing off, workers 0, gradient checkpointing, KV cache off.
- 설치된 Unsloth가 선택한 compute dtype은 BF16. base를 BF16 전체 모델로 전환하지 않았다. LoRA 학습 대상은 92,454,912개 파라미터다. embedding은 backend가 RAM으로 offload했다.
- 길이 1152는 1109를 온전히 담는 128의 배수다. 오른쪽 패딩만 추가하고 패딩 label=-100; 원래 `input_ids/attention_mask/labels`를 기존 `check_sample/encode`와 전수 대조했다. 기본 all-token collator를 사용하지 않았다.
- Train 240, Smoke 16, Validation 30; 개인 대화 데이터와 Test 파일을 읽지 않았다. 입력 파일별 SHA-256은 `data-validation.json`, 실행 설정·샘플 순서·명령은 각 단계의 `settings.json`에 있다.
- xformers는 torch와 맞지 않아 로드되지 않았다. 설치된 GPT-OSS patched forward closure의 학습 분기는 **Unsloth Flex Attention with sinks**다. config 문자열은 `eager`이지만 실제 호출 코드를 추적하고 forward/backward를 검증했다. 평가 분기도 실제 실행했다. 경고가 사라졌다고 주장하지 않는다.

## 메모리 실측

GiB = 2^30 bytes, MiB = 2^20 bytes. Windows 커밋/물리 RAM과 WSL 메모리는 겹치는 관측이므로 합산하지 않는다. GPU 전체 사용량은 Windows nvidia-smi 샘플, PyTorch는 allocator 자체 최대값이다.

| 항목 | 전체 관측 최대/최소 | 본학습 프로세스 구간 |
|---|---:|---:|
| GPU 전체 최대 사용 | {gpu_over:.3f} GiB ({o['max_gpu_used_mib']:,} MiB) | {r['max_gpu_used_mib']/1024:.3f} GiB |
| GPU 최소 가용 | {o['min_gpu_free_mib']} MiB | {r['min_gpu_free_mib']} MiB |
| Windows 최대 commit | {gib(o['max_windows_commit_bytes'])} GiB / {gib(o['windows_commit_limit_bytes'])} GiB limit | {gib(r['max_windows_commit_bytes'])} GiB |
| Windows 최소 가용 물리 RAM | {gib(o['min_windows_available_bytes'])} GiB | {gib(r['min_windows_available_bytes'])} GiB |
| WSL 최대 관측 swap | {gib(o['max_wsl_swap_bytes'])} GiB | {gib(r['max_wsl_swap_bytes'])} GiB |
| WSL 최소 MemAvailable | {gib(o['min_wsl_available_bytes'])} GiB | {gib(r['min_wsl_available_bytes'])} GiB |
| PyTorch peak allocated | {gib(max(p['max_allocated_bytes'] for p in m['phases']))} GiB | {gib(primary['max_allocated_bytes'])} GiB |
| PyTorch peak reserved | {gib(max(p['max_reserved_bytes'] for p in m['phases']))} GiB | {gib(primary['max_reserved_bytes'])} GiB |
| GPU 최대 온도 | {o['max_gpu_temp_c']} °C | {r['max_gpu_temp_c']} °C |

정리 전 snapshot: Windows commit {gib(before['CommittedBytes'])} GiB, 가용 RAM {gib(before['AvailableBytes'])} GiB, GPU 13,366 MiB 사용. 유휴 Ollama 해제 후 최초 연속 샘플: GPU {initial['gpu_used_mib']} MiB 사용/{initial['gpu_free_mib']} MiB 가용, commit {gib(int(initial['committed_bytes']))} GiB, 가용 RAM {gib(int(initial['available_bytes']))} GiB. 종료 관측: GPU {after['gpu_used_mib']} MiB 사용/{after['gpu_free_mib']} MiB 가용, WSL swap 0, OOM counter 0.

페이지 파일 설정은 초기 32GiB/최대 48GiB로 유지했다. 전체 관측 pagefile usage 최대 {o['max_pagefile_used_mib']:.0f}MiB. 다운로드/로드/파일검사 중 일시적 page input/output이 있었으나 본학습 page output 최고는 {r['max_pages_output_sec']} pages/s, pagefile usage 최대 {r['max_pagefile_used_mib']:.0f}MiB로 지속 증가가 없었다. WSL pswpin/pswpout 및 OOM은 0이었다. 따라서 paging이 전혀 없었다고 표현하지 않는다.

본학습 PyTorch 구간별 스냅샷 (GiB; 마지막 열은 해당 시점까지의 누적 peak):

| 이벤트 | allocated | reserved | 누적 peak allocated |
|---|---:|---:|---:|
{chr(10).join(stages)}

모든 이벤트와 이후 step은 `events.jsonl`, 단계별 호스트/GPU/WSL 통계는 `metrics-summary.json`의 `stage_resources`에서 확인할 수 있다.

## 속도와 loss

- 본학습 순수 step 시간 합계 **{primary['step_seconds_sum']:.3f}초**, step 중앙값 **{primary['step_seconds_median']:.3f}초** (8 samples/step). 첫 compile/실행과 동기화·계측 비용도 step 시간에 포함했다.
- 입력 {primary['actual_input_tokens']:,}토큰, 감독 대상 {primary['supervised_tokens']:,}토큰, 실제 패딩된 계산 {primary['padded_tokens']:,}토큰. 입력 토큰 기준 **{primary['input_tokens_per_step_second']:.2f} tokens/s**, 감독 토큰 기준 **{primary['supervised_tokens']/primary['step_seconds_sum']:.2f} tokens/s**. 패딩을 실제 텍스트 처리량으로 부풀리지 않았다.
- 중간 저장을 포함한 학습 구간 **{primary['training_seconds']:.3f}초** ({primary['input_tokens_per_training_wall_second']:.2f} 입력 tokens/s). 모델 로드·초기화·평가·최종 저장 포함 **{primary['elapsed_seconds']:.3f}초**.
- optimizer step loss: 첫 그룹 {primary['first_step_loss']:.6f}, 마지막 그룹 {primary['last_step_loss']:.6f}. 서로 다른 샘플 그룹이므로 이 두 값만으로 일반화/수렴을 인증하지 않는다. 감독 토큰 가중 Validation loss **{primary['validation_loss']:.9f}**.
- gradient norm 최대 {primary['max_grad_norm']:.6f} (clip 전), 어댑터 관측 텐서의 step별 최대 변화량 최솟값 {primary['min_adapter_delta']:.9g}. 모든 학습 파라미터의 유한성도 검사했다.
- 본학습 GPU 사용률 최대 {r['max_gpu_util_percent']}%, CPU 최대 {r['max_cpu_percent']}%, 디스크 큐 최대 {r['max_disk_queue']}. 정상 step은 GPU 사용률이 높고, 파일 I/O는 로드/저장 구간에 집중됐다. 이 실험에서 관측된 성능이며 다른 workload의 보장은 아니다.

## 변경·실패·복원·제한

`changes-and-recovery.md`에 실패 원인과 수정 순서를 기록했다. sudo 인증 요구는 우회하지 않았고 시스템 빌드 도구 설치 대신 사용자 영역 도구를 사용했다. 초기 apt 404/링커 경로 실패와 provenance 필드 해석 오류를 보존하고 수정 후 검증했다. 모델 학습 단계의 OOM/NaN/실패는 없었다.

Python 패키지, 페이지 파일, WSL 상한, GPU 드라이버, 보안 설정은 변경하지 않았다. 임시 환경변수는 프로세스 종료로 해제됐다. 학습/다운로드/검사/측정 프로세스는 종료했다. 사용자 영역 컴파일러, 모델 cache, 소스, 로그, 11개 체크포인트는 재현을 위해 유지했다. 유휴 Ollama 모델만 언로드했고 세 서버의 최종 `/api/ps`는 비어 있었다. 다른 앱·MCP는 종료하지 않았다. 파일 삭제, 기존 checkpoint 덮어쓰기, 병합, GGUF, 배포, 외부 업로드는 수행하지 않았다.

계측 목표 간격은 3초였지만 모니터 교체를 포함한 최대 관측 간격은 **{m['coverage']['max_observed_interval_seconds']:.2f}초**였다. 정리 전은 단일 snapshot이며 **WSL 연속 측정은 다운로드 종료 후 시작**했으므로 다운로드 중 WSL 최고 메모리/swap은 확정할 수 없다. GPU 3초 샘플 사이의 짧은 peak도 누락될 수 있어 PyTorch allocator peak를 함께 제시했다. 따라서 모든 구간이 완벽히 연속 측정됐다고 주장하지 않는다.

VRAM 여유는 약 0.7GiB까지 좁아졌다. 다른 GPU 모델/앱의 추가 할당 또는 더 긴 문맥에서 같은 안정성을 보장하지 않는다. 합성 데이터의 제한된 패턴, 품질/일반화·실제품 E2E·Test는 미검증이다.

## 결과와 재실행

대표 최종 어댑터: `train-20261203-030042/checkpoint-0240-final/`.
재개 검증 결과: `train-20261203-030702/checkpoint-0240-final/`.
모든 파일의 체크포인트 해시: `checkpoint-inventory.json`. 데이터 해시: `data-validation.json`. 모델 LFS hash: `model-manifest.json`. 패키지: `packages-before.txt`/`packages-after.txt`. GPU 드라이버: `gpu-final-metadata.csv`.

준비된 이 PC에서 새 날짜 디렉터리로 재실행:

```powershell
pwsh -NoProfile -File C:\\Users\\kwakm\\Desktop\\Cusor-Project\\IRIS-Model\\reports\\iris-mk0\\runs\\20261203-024830\\replay.ps1
```

위 편의 스크립트는 문법 검사했고 구성된 개별 명령은 이번 실험에서 실행했다. 전체 replay 스크립트 자체를 다시 끝까지 중복 실행하지는 않았다. 중간 재개 조건/명령은 `changes-and-recovery.md`; 실제 검증한 재개 CLI는 두 번째 train 디렉터리의 `settings.json`이다. 재개 시 COMPLETE가 있는 직접 생성한 체크포인트만 사용한다. 기존 결과를 덮어쓰지 않는다.

구현의 작은 실행 검사: `python -m pytest tests/test_training.py -q` → 1 passed. Train/Validation/Smoke 기존 정책 전수 검증 PASS. Test를 읽을 수 있는 저장소 전체 테스트 suite는 의도적으로 실행하지 않았다. 참고 공식 문서와 로컬 backend 근거는 `sources.md`에 있다.
'''
(run/'RESULTS.md').write_text(report,encoding='utf-8')
print(json.dumps({'report':str(run/'RESULTS.md'),'resume_comparison':comparison,'primary':primary['status'],'overall':o},indent=2))

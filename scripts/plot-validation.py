"""Create exactly three presentation figures and a report from measured validation losses."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil
import statistics

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evaluation', type=Path)
    args = parser.parse_args()
    out = args.evaluation.resolve()
    metadata = json.loads((out/'evaluation-metadata.json').read_text(encoding='utf-8'))
    metrics = json.loads((out/'validation-metrics.json').read_text(encoding='utf-8'))
    phase = out.parent/Path(metadata['source_phase']).name
    train_path = out.parent/'plots-20261203-192527-164663/step-metrics.csv'
    train = list(csv.DictReader(train_path.open(encoding='utf-8-sig', newline='')))
    events = [json.loads(line) for line in (phase/'events.jsonl').read_text().splitlines()]
    original = [e for e in events if e['event'] == 'optimizer_step']
    assert len(train) == len(original) == 30
    assert all(int(t['step']) == e['step'] and float(t['loss']) == e['loss'] for t, e in zip(train, original))
    valid = sorted((m for m in metrics if m['status'] == 'PASS'), key=lambda m: m['step'])
    assert valid and all(m['validation_samples'] == 30 for m in valid)
    assert len({m['supervised_tokens'] for m in valid}) == 1
    assert len({m['step'] for m in valid}) == len(valid)
    base = next(m for m in valid if m['step'] == 0)
    final = next(m for m in valid if m['step'] == 30)
    best = min(valid, key=lambda m: m['validation_loss'])
    reduction = (base['validation_loss']-final['validation_loss'])/base['validation_loss']*100
    x, losses = [int(t['step']) for t in train], [float(t['loss']) for t in train]
    vx, vy = [m['step'] for m in valid], [m['validation_loss'] for m in valid]
    available = {f.name for f in font_manager.fontManager.ttflist}
    font = next(n for n in ('Malgun Gothic', 'Noto Sans CJK KR', 'NanumGothic') if n in available)
    plt.rcParams.update({'font.family': font, 'axes.unicode_minus': False, 'font.size': 13,
                         'axes.spines.top': False, 'axes.spines.right': False,
                         'figure.facecolor': '#f6f8fc', 'axes.facecolor': 'white',
                         'axes.edgecolor': '#c5cdd8', 'grid.color': '#e6eaf0',
                         'legend.frameon': False, 'svg.fonttype': 'path'})
    blue, orange, gray = '#2459bf', '#d27014', '#65748b'
    subtitle = 'GPT-OSS 20B QLoRA | Train 240개 · Validation 30개 · 30 Step · 1 Epoch'
    summary = (f"최초 {base['validation_loss']:.4f}     최종 {final['validation_loss']:.4f}     "
               f"최저 {best['validation_loss']:.4f} (Step {best['step']})     최초 대비 감소율 {reduction:.2f}%")
    images = ['01-train-validation-loss', '02-validation-loss-trend', '03-validation-before-after']
    for name in images:
        assert not any((out/(name+ext)).exists() for ext in ('.png', '.svg')), 'Refusing to overwrite a figure'

    def finish(fig, ax, name, title, note):
        fig.suptitle(title, x=.07, y=.96, ha='left', fontsize=23, fontweight='bold', color='#17243c')
        fig.text(.07, .897, subtitle, color=gray, fontsize=12)
        fig.text(.07, .836, summary, color='#17243c', fontsize=12,
                 bbox={'facecolor': '#e7edf9', 'edgecolor': 'none', 'pad': 9})
        fig.text(.07, .035, note, fontsize=11, color=gray, linespacing=1.6)
        fig.subplots_adjust(left=.085, right=.955, top=.77, bottom=.18)
        ax.grid(axis='y', alpha=.85); ax.set_axisbelow(True)
        fig.savefig(out/(name+'.png'), dpi=300)
        fig.savefig(out/(name+'.svg'))
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(x, losses, color='#91b5ec', lw=1.8, marker='o', ms=4, label='실제 Step별 Train Loss')
    moving = [statistics.mean(losses[max(0, i-4):i+1]) for i in range(len(losses))]
    ax.plot(x, moving, color=blue, lw=2.7, label='Train Loss · 최근 최대 5 Step 이동평균')
    ax.plot(vx, vy, color=orange, marker='o', lw=2, ms=8, label='실측 Validation Loss · 체크포인트')
    for m, offset in ((base, (12, 12)), (final, (-100, 24))):
        ax.annotate(f"Step {m['step']} · {m['validation_loss']:.4f}", (m['step'], m['validation_loss']),
                    xytext=offset, textcoords='offset points', color=orange, fontsize=12)
    ax.set(xlabel='Optimizer Step', ylabel='Loss', xlim=(-.6, 31.3), ylim=(0, max(losses+vy)*1.17), xticks=range(0, 31, 5))
    ax.legend(loc='upper right')
    finish(fig, ax, images[0], 'IRIS MK0 · 학습 및 검증 손실 변화',
           '주황색 연결선은 실제 측정점을 잇는 시각적 보조선입니다. 미저장 Step의 검증 손실은 측정·추정하지 않았습니다.\nTrain과 Validation은 서로 다른 데이터입니다. 검증 손실 감소율은 작업 성공률·정확도 향상률이 아닙니다.')

    fig, ax = plt.subplots(figsize=(16, 9))
    ax.plot(vx, vy, color=orange, lw=2.3, marker='o', ms=9, label='실측 Validation Loss')
    ax.scatter([best['step']], [best['validation_loss']], color=blue, marker='*', s=260, zorder=5, label=f"최저 · Step {best['step']}")
    for m in valid:
        label = f"{m['validation_loss']:.4f}"
        if m['step'] == 0: label = '학습 전\n' + label
        if m['step'] == 30: label = '최종' + (' · 최저' if best['step'] == 30 else '') + '\n' + label
        ax.annotate(label, (m['step'], m['validation_loss']), xytext=(0, 14),
                    textcoords='offset points', ha='center', fontsize=12, color=orange)
    ax.set(xlabel='Optimizer Step', ylabel='Validation Loss', xlim=(-1.4, 31.4), ylim=(0, max(vy)*1.26), xticks=vx)
    ax.legend(loc='upper right')
    finish(fig, ax, images[1], 'IRIS MK0 · 체크포인트별 검증 손실',
           f"각 측정점은 동일한 Validation 30개 · 감독 대상 {base['supervised_tokens']:,}개 토큰의 가중 평균입니다.\n연결선은 측정점 사이의 시각적 보조선이며, 중간 Step의 실제 값을 의미하지 않습니다.")

    selected = [base]
    if best['step'] not in (0, 30): selected.append(best)
    selected.append(final)
    labels = [('순정 GPT-OSS 20B\nStep 0' if m['step'] == 0 else
               '최종 IRIS MK0' + (' · 최저' if best['step'] == 30 else '') + '\nStep 30' if m['step'] == 30 else
               f"최저 손실 체크포인트\nStep {m['step']}") for m in selected]
    fig, ax = plt.subplots(figsize=(16, 9))
    bars = ax.bar(labels, [m['validation_loss'] for m in selected], width=.46,
                  color=[gray]+[orange]*(len(selected)-1))
    for bar, m in zip(bars, selected):
        pct = (base['validation_loss']-m['validation_loss'])/base['validation_loss']*100
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()+max(vy)*.035,
                f"{m['validation_loss']:.4f}" + (f'\n순정 대비 {pct:.2f}% 감소' if m['step'] else '\n학습 전 기준'),
                ha='center', va='bottom', fontsize=15, color='#17243c')
    ax.set(ylabel='Validation Loss', ylim=(0, max(vy)*1.3))
    finish(fig, ax, images[2], 'IRIS MK0 · 학습 전후 검증 손실 비교',
           ('최저 손실과 최종 체크포인트가 동일하여 막대를 하나로 합쳤습니다.' if best['step'] == 30 else
            f"최저 손실 Step {best['step']}와 최종 Step 30을 각각 비교했습니다.") +
           '\n감소율 = (학습 전 Loss - 학습 후 Loss) / 학습 전 Loss × 100 · 실행 성공률을 측정한 결과는 아닙니다.')
    shutil.copy2(train_path, out/'train-step-metrics.csv')
    shutil.copy2(__file__, out/'plot-validation.py')
    train_by_step = {int(t['step']): float(t['loss']) for t in train}
    rises = [(a['step'], b['step']) for a, b in zip(valid, valid[1:]) if b['validation_loss'] > a['validation_loss']]
    divergence = [(a, b) for a, b in zip(valid, valid[1:]) if a['step'] > 0
                  and b['validation_loss'] > a['validation_loss']
                  and train_by_step[b['step']] < train_by_step[a['step']]]
    divergence_text = '; '.join(
        f"Step {a['step']}→{b['step']}: Train {train_by_step[a['step']]:.6f}→{train_by_step[b['step']]:.6f}, "
        f"Validation {a['validation_loss']:.6f}→{b['validation_loss']:.6f} "
        f"({(b['validation_loss']/a['validation_loss']-1)*100:.2f}% 상승)" for a, b in divergence)
    table = ['| Step | Train Loss | Validation Loss | Samples | Tokens | Seconds | Peak allocated GiB | Status |',
             '|---:|---:|---:|---:|---:|---:|---:|---|']
    for m in metrics:
        training = f"{train_by_step[m['step']]:.6f}" if m['step'] else '—'
        validation = f"{m['validation_loss']:.9f}" if m['validation_loss'] is not None else '—'
        table.append(f"| {m['step']} | {training} | {validation} | {m['validation_samples']} | {m['supervised_tokens']} | {m['evaluation_seconds']:.2f} | {m['peak_allocated_bytes']/1024**3:.3f} | {m['status']} |")
    diff = metadata['final_loss_difference']
    report = f'''# IRIS MK0 체크포인트 검증 손실 평가

## 평가 요약

- 실행 상태: {metadata['status']}; 어댑터 {len(valid)-1}개와 순정 기준 모델 1개 평가.
- 기존 본학습: `{phase.name}`. Resume, Smoke, Maximum 실험 제외. 중복 Step 30의 가중치 SHA-256 동일 확인 후 최종 저장본 사용.
- 전체 평가 시간(로드·무결성 검사 포함): {metadata['total_seconds']:.2f}초. 순수 forward 평가 합계: {sum(m['evaluation_seconds'] for m in metrics):.2f}초.
- 최초 {base['validation_loss']:.9f}, 최저 {best['validation_loss']:.9f} (Step {best['step']}), 최종 {final['validation_loss']:.9f}. 최초 대비 최종 감소율 {reduction:.4f}%.

## 실제 측정값

{chr(10).join(table)}

모든 Train Loss는 기존 step-metrics.csv와 원본 optimizer_step 로그의 일치를 확인한 값이다. Step 0 Train Loss는 존재하지 않는다. 평가하지 않은 Step은 채우지 않았다. Peak VRAM은 PyTorch allocated 최대값이며 GPU 전체 메모리 사용량은 아니다. reserved 값과 어댑터 로드 시간은 CSV/JSON에 별도로 보존했다.

## 조건 및 재현성

- 기반 모델: `{metadata['original_settings']['model']}`, revision `{metadata['revision']}`. 학습과 같은 사전 양자화 4bit 기반 모델을 사용했다. 순정은 이 revision에 학습 어댑터가 없는 상태를 뜻하며 원본 BF16 모델과의 비교가 아니다.
- 기존 WSL 환경 및 패키지 버전 일치 확인. BF16 모델/4bit 연산 dtype, max sequence 1152, batch 1, 오른쪽 패딩, use_cache=False, model.eval(), torch.no_grad(). Optimizer 생성·backward·학습·병합 없음.
- 같은 토크나이저로 기존 Validation 소스를 다시 인코딩하여 input_ids/attention_mask/labels가 정확히 일치하는지 확인했다. Harmony template, System/Developer 지시, Tool schema, 마스킹과 순서를 유지했다.
- 감독 대상은 원래 학습과 같은 assistant 프레임(헤더·종료 토큰 포함)이며 System/User/Tool 결과 및 패딩 labels=-100. shifted labels[1:]의 감독 토큰 수로 샘플 평균 loss를 가중 집계했다.
- 평가마다 Validation 30개, 감독 토큰 {base['supervised_tokens']:,}개. 체크포인트 로딩 후 모든 어댑터 텐서가 저장본과 정확히 같은지 확인했다.
- 원본 파일 전후 SHA-256 일치: {metadata['source_files_unchanged']}. 체크포인트별 선택·제외 사유는 checkpoint-inventory.json 참조. Test 데이터 접근 없음.
- 기존 최종 Loss {metadata['original_validation_loss']:.12f}, 재평가 {final['validation_loss']:.12f}, 차이 {diff:+.12g}. 샘플별 최대 절대 차이 {metadata['final_max_sample_difference']:.12g}.

## 분석

1. 순정 대비 검증 손실은 {reduction:.2f}% 감소했다. 이는 감독 토큰 예측 손실의 감소이며 작업 성공률이나 정확도 향상률이 아니다.
2. 측정된 검증 손실 상승 구간: {rises if rises else '없음'}. 저장된 시점 사이의 변동은 알 수 없다.
3. {divergence_text if divergence else 'Train Loss 감소와 Validation Loss 상승이 함께 나타나는 측정 구간은 없었다.'} Step별 Train Loss는 매번 다른 샘플 묶음에서 나온 값이므로 직접 비교에 한계가 있다.
4. {'학습 후반의 Train 감소·Validation 상승은 과적합 시작을 의심할 수 있는 신호다. 그러나 단일 실행, 작은 검증셋과 한 번의 반등만으로 확정할 수 없다.' if divergence else '이 측정 범위만으로 과적합 여부를 확정할 수 없다.'} 측정점 사이의 추세와 실행 간 변동은 알 수 없다.
5. 최저 체크포인트: `{best['checkpoint']}`.
6. {'최종 Step 30이 최저 손실 모델이므로 후속 실행 평가의 우선 후보이다.' if best['step'] == 30 else f"Step {best['step']}와 최종 Step 30을 후속 실행 평가에서 비교할 수 있다."} 실제 실행 평가는 이번 작업에서 수행하지 않았다.
7. Validation 30개는 {len(metadata['families'])}개의 합성 시나리오 family({', '.join(metadata['families'])})로 구성된다. 같은 family의 변형들이므로 30개의 독립적인 실제 업무를 대표하지 않는다. 범주: {', '.join(metadata['categories'])}. 실제 사용자 입력·장기 작업·도구 실행 성공의 일반화 근거는 제한적이다.
8. MK0의 제한된 학습 가능성 검증 목표는 학습 및 미학습 family의 감독 토큰 손실 감소라는 범위에서 뒷받침된다. 제품 품질, 안전성, 실제 도구 실행 능력 검증을 대체하지 않는다.

## 그래프 및 코드

세 그래프는 실제 측정점만 사용한 16:9, 4800×2700, 300 DPI PNG와 SVG이다. 주황색 연결선은 시각적 보조선이며 중간 측정값을 뜻하지 않는다. train-step-metrics.csv는 원본 복사본이다.

- `01-train-validation-loss.png` / `.svg`: 학습 손실과 검증 손실, 최근 최대 5 Step 이동평균.
- `02-validation-loss-trend.png` / `.svg`: 실제 체크포인트 검증 손실과 값.
- `03-validation-before-after.png` / `.svg`: 순정과 최저/최종 모델 비교.
- `validation-metrics.csv`, `validation-metrics.json`, `validation-sample-metrics.csv`.
- `evaluate-checkpoints.py`: 실행한 평가 코드 보존본. 프로젝트 루트에서 `python -m src.evaluation.checkpoints <phase> --output <새 폴더>`로 실행.
- `plot-validation.py`: `python scripts/plot-validation.py <평가 폴더>`로 실행. 기존 이미지는 덮어쓰지 않는다.

불필요한 전체 회귀 테스트, 재학습, Test/벤치마크 실행, 모델 병합/QAT, GitHub push는 수행하지 않았다.
'''
    (out/'REPORT.md').write_text(report, encoding='utf-8')
    plot_meta = {'images': images, 'font': font, 'dpi': 300, 'figsize_inches': [16, 9],
                 'source_train_sha256': hashlib.sha256(train_path.read_bytes()).hexdigest(),
                 'validation_points': vx, 'reduction_percent': reduction, 'best_step': best['step']}
    (out/'plot-metadata.json').write_text(json.dumps(plot_meta, indent=2), encoding='utf-8')
    from PIL import Image
    for name in images:
        with Image.open(out/(name+'.png')) as im:
            assert im.size == (4800, 2700) and im.info['dpi'][0] >= 299.99
    print(json.dumps({'output': str(out), **plot_meta}, ensure_ascii=False))


if __name__ == '__main__':
    main()

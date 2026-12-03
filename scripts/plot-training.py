"""Plot the six training diagnostics from an existing run; never load a model or dataset."""
import argparse
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import statistics

import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase_dir', type=Path)
    args = parser.parse_args()
    phase = args.phase_dir.resolve()
    run = phase.parent
    events = [json.loads(line) for line in (phase/'events.jsonl').read_text().splitlines()]
    settings = json.loads((phase/'settings.json').read_text())
    result = json.loads((phase/'result.json').read_text())
    steps = [e for e in events if e['event'] == 'optimizer_step']
    validation = [e for e in events if e['event'] == 'validation_sample']
    assert result['status'] == 'PASS' and settings['phase'] == 'train' and not settings['resume']
    assert [s['step'] for s in steps] == list(range(1, result['optimizer_steps']+1))
    assert steps[-1]['samples'] == result['samples'] == len(settings['sample_order'])
    assert len(validation) == result['validation_samples']
    assert all(math.isfinite(s[k]) for s in steps for k in ('loss','gradient_norm','seconds'))
    assert all(s['seconds'] > 0 and s['adapter_max_delta'] > 0 for s in steps)
    source = (phase/'runner-source.py').read_text()
    assert 'lr=1e-4' in source and 'scheduler' not in source and settings['lr'] == 1e-4

    begin = events[0]['utc']-events[0]['elapsed']
    end = events[-1]['utc']
    hosts = []
    host_paths = sorted(run.glob('host-resources*.csv'))
    for path in host_paths:
        for row in csv.DictReader(path.open(encoding='utf-8-sig', newline='')):
            timestamp = datetime.fromisoformat(row['utc'].replace('Z','+00:00')).timestamp()
            if begin <= timestamp <= end:
                hosts.append({**row, 'timestamp': timestamp})
    hosts.sort(key=lambda r:r['timestamp'])
    assert hosts and len({r['timestamp'] for r in hosts}) == len(hosts)
    max_host_gap = max(b['timestamp']-a['timestamp'] for a,b in zip(hosts,hosts[1:]))
    plot_hosts = []
    for row in hosts:
        if plot_hosts and row['timestamp']-plot_hosts[-1]['timestamp'] > 5:
            plot_hosts.append(None)
        plot_hosts.append(row)
    wsl = [json.loads(line) for line in (phase/'wsl-resources.jsonl').read_text().splitlines()]
    assert wsl and all(begin <= r['utc'] <= end for r in wsl)

    out = run/('plots-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
    out.mkdir(exist_ok=False)
    available = {f.name for f in font_manager.fontManager.ttflist}
    font = next(name for name in ('Malgun Gothic','Noto Sans CJK KR','NanumGothic') if name in available)
    plt.rcParams.update({'font.family':font,'axes.unicode_minus':False,'font.size':12,
                         'axes.titlesize':15,'axes.labelsize':12,'axes.spines.top':False,
                         'axes.spines.right':False,'figure.facecolor':'#f6f8fc',
                         'axes.facecolor':'white','axes.edgecolor':'#c5cdd8',
                         'grid.color':'#e6eaf0','grid.linewidth':.8,'legend.frameon':False,
                         'savefig.dpi':150})
    blue, orange, green, gray = '#2459bf','#d27014','#168365','#65748b'
    x = [s['step'] for s in steps]
    losses = [s['loss'] for s in steps]
    images = []

    def finish(fig, name, title, note):
        fig.suptitle(title, x=.07, y=.97, ha='left', fontsize=20, fontweight='bold', color='#17243c')
        fig.text(.07,.895,'IRIS-MK0 · GPT-OSS 20B QLoRA | 본학습 240개 · 30 step · 1 epoch',color=gray,fontsize=11)
        fig.text(.07,.025,note,fontsize=10,color=gray,va='bottom',linespacing=1.5)
        fig.subplots_adjust(left=.08,right=.96,top=.85,bottom=.16,hspace=.48,wspace=.27)
        for ax in fig.axes:
            if ax.axison:
                ax.grid(axis='y',alpha=.85)
                ax.set_axisbelow(True)
        fig.savefig(out/name)
        plt.close(fig)
        images.append(name)

    fig,ax=plt.subplots(figsize=(12,6.2))
    ax.plot(x,losses,color=blue,alpha=.45,marker='o',markersize=4,label='step별 Train loss')
    moving=[statistics.mean(losses[max(0,i-4):i+1]) for i in range(len(losses))]
    ax.plot(x,moving,color=blue,lw=2.6,label='최근 최대 5 step 이동평균')
    ax.annotate(f'첫 step {losses[0]:.4f}',(x[0],losses[0]),xytext=(3,losses[0]-.1),color=blue)
    ax.annotate(f'마지막 {losses[-1]:.4f}',(x[-1],losses[-1]),xytext=(22,.5),arrowprops={'arrowstyle':'-','color':gray})
    ax.set(xlabel='Optimizer step (8 samples / step)',ylabel='Train loss',xlim=(.5,31),ylim=(0,max(losses)*1.15))
    ax.legend(loc='upper right')
    finish(fig,'01-train-loss.png','01  학습 손실 · Train loss',
           '감독 대상 토큰 수로 가중한 step loss입니다. 매 step의 샘플이 달라 일시적인 상승은 자연스럽습니다.\n이동평균은 표시용이며, 실제 기록된 loss를 대체하지 않습니다.')

    fig,ax=plt.subplots(figsize=(12,6.2))
    ax.plot(x,losses,color=blue,lw=1.8,alpha=.65,label='Train loss · 30개 학습 그룹')
    ax.scatter([x[-1]],[result['validation_loss']],s=150,marker='D',color=orange,zorder=5,label='Validation loss · 종료 후 1회')
    ax.annotate(f"Validation {result['validation_loss']:.4f}\n30개 검증 샘플의 가중 평균",(x[-1],result['validation_loss']),
                xytext=(17,1.3),arrowprops={'arrowstyle':'->','color':orange},color=orange)
    ax.set(xlabel='Optimizer step',ylabel='Loss',xlim=(.5,32),ylim=(0,max(losses)*1.15))
    ax.legend(loc='upper right')
    finish(fig,'02-validation-loss.png','02  검증 손실 · Validation loss',
           '본학습 종료 후 실제 평가한 한 점만 표시했습니다. 중간 Validation 값은 측정하지 않았습니다.\nTrain과 Validation은 서로 다른 데이터이므로 숫자 차이만으로 과적합을 판정할 수 없습니다.')

    fig,ax=plt.subplots(figsize=(12,6.2))
    norms=[s['gradient_norm'] for s in steps]
    ax.plot(x,norms,color=green,marker='o',markersize=4,lw=2,label='측정 gradient norm · clipping 전')
    ax.axhline(settings['gradient_clip'],color=orange,ls='--',lw=1.6,label='설정된 clipping 한도 = 1.0')
    ax.set(xlabel='Optimizer step',ylabel='Gradient norm (clipping 전)',xlim=(.5,31),ylim=(0,max(norms)*1.15))
    ax.legend(loc='upper right')
    finish(fig,'03-gradient-norm.png','03  학습 신호 크기 · Gradient norm',
           '그래프는 clipping 전의 측정값입니다. 1.0보다 크면 실행기가 크기를 제한한 뒤 업데이트했습니다.\n모든 step의 값은 유한했고 어댑터 업데이트도 확인됐습니다. clipping 후 값은 별도로 기록하지 않았습니다.')

    fig,ax=plt.subplots(figsize=(12,6.2))
    ax.plot(x,[settings['lr']]*len(x),color=blue,lw=2.5,label='실행 설정·소스 확인: 고정 학습률')
    ax.text(15,settings['lr']*1.10,'0.0001 = 1e-4',ha='center',fontsize=18,color=blue)
    ax.set(xlabel='Optimizer step',ylabel='Learning rate',xlim=(.5,31),ylim=(0,settings['lr']*1.45))
    ax.ticklabel_format(axis='y',style='sci',scilimits=(-4,-4))
    ax.legend(loc='lower right')
    finish(fig,'04-learning-rate.png','04  업데이트 크기 설정 · Learning rate',
           'step별 LR 텔레메트리가 아니라 settings.json과 실행 당시 소스에서 확인한 고정값입니다.\n이번 실행에는 scheduler나 warmup이 없었습니다. 손실처럼 측정된 곡선으로 해석하지 마세요.')

    fig=plt.figure(figsize=(12,9))
    gs=fig.add_gridspec(2,2,height_ratios=[1,1.15])
    ax=fig.add_subplot(gs[0,0]); ax2=fig.add_subplot(gs[0,1]); table_ax=fig.add_subplot(gs[1,:])
    seconds=[s['seconds'] for s in steps]
    rates=[s['input_tokens']/s['seconds'] for s in steps]
    ax.plot(x,seconds,color=blue,marker='.',lw=1.7)
    ax.axhline(statistics.median(seconds),color=gray,ls='--',label=f'중앙값 {statistics.median(seconds):.2f}초')
    ax.set(xlabel='Optimizer step',ylabel='초 / step',title='각 step에 걸린 시간'); ax.legend(fontsize=10)
    ax2.plot(x,rates,color=green,marker='.',lw=1.7)
    ax2.set(xlabel='Optimizer step',ylabel='실제 입력 tokens / s',title='실제 입력 토큰 기준 처리량')
    selected=[s for s in steps if s['step'] in (1,5,10,15,20,25,30)]
    table_ax.axis('off')
    data=[[str(s['step']),f"{s['samples']}/{result['samples']}",f"{s['samples']/result['samples']*100:.1f}%",
           f"{s['loss']:.4f}",f"{s['seconds']:.2f}",f"{s['input_tokens']/s['seconds']:.1f}"] for s in selected]
    tab=table_ax.table(cellText=data,colLabels=['Step','처리 샘플','진행률','Train loss','초 / step','입력 tokens/s'],
                       loc='center',cellLoc='center',bbox=[0,0,1,1])
    tab.auto_set_font_size(False); tab.set_fontsize(11)
    for (i,j),cell in tab.get_celld().items():
        cell.set_edgecolor('#e0e6ef')
        cell.set_facecolor('#e7edf9' if i==0 else ('white' if i%2 else '#f5f7fb'))
        if i==0: cell.set_text_props(weight='bold',color=blue)
    finish(fig,'05-speed-progress.png','05  학습 속도와 진행률',
           f"학습 구간 {result['training_seconds']:.1f}초(중간 저장 포함) · 로드/평가/최종 저장 포함 {result['elapsed_seconds']:.1f}초.\n"
           'step 시간은 forward/backward/optimizer 및 동기화·계측을 포함합니다. 별도 checkpoint 저장은 제외합니다.\n처리량의 토큰 수에는 패딩을 포함하지 않았습니다. 샘플 길이가 달라 처리량도 달라집니다.')

    fig,axes=plt.subplots(2,2,figsize=(12,9))
    ts=[(r['timestamp']-begin)/60 if r else math.nan for r in plot_hosts]
    gib=1024**3
    axes[0,0].plot(ts,[int(r['gpu_used_mib'])/1024 if r else math.nan for r in plot_hosts],color=blue,label='GPU 전체 사용 · nvidia-smi')
    axes[0,0].plot(ts,[int(r['gpu_free_mib'])/1024 if r else math.nan for r in plot_hosts],color=green,label='GPU 가용')
    axes[0,0].set(title='GPU 메모리',ylabel='GiB',ylim=(0,17))
    axes[0,1].plot(ts,[int(r['committed_bytes'])/gib if r else math.nan for r in plot_hosts],color=blue,label='Windows commit')
    axes[0,1].plot(ts,[int(r['commit_limit_bytes'])/gib if r else math.nan for r in plot_hosts],color=orange,ls='--',label='Commit limit')
    axes[0,1].set(title='Windows 커밋',ylabel='GiB',ylim=(0,90))
    axes[1,0].plot(ts,[int(r['available_bytes'])/gib if r else math.nan for r in plot_hosts],color=green,label='Windows 가용 물리 RAM')
    axes[1,0].set(title='Windows 물리 RAM 여유',ylabel='GiB',ylim=(0,30))
    wt=[(r['utc']-begin)/60 for r in wsl]
    axes[1,1].plot(wt,[r['available_bytes']/gib for r in wsl],color=blue,label='WSL MemAvailable')
    axes[1,1].plot(wt,[r['swap_used_bytes']/gib for r in wsl],color=orange,label='WSL swap 사용')
    axes[1,1].set(title='WSL 메모리 여유와 swap',ylabel='GiB',ylim=(-.7,26))
    train_start=next(e['elapsed']/60 for e in events if e['event']=='stage_start' and e['stage']=='forward')
    eval_start=next(e['elapsed']/60 for e in events if e['event']=='stage_start' and e['stage']=='validation')
    for ax in axes.flat:
        ax.axvspan(train_start,eval_start,color=blue,alpha=.055)
        ax.set_xlabel('본학습 프로세스 시작 후 시간 (분)')
        ax.legend(fontsize=9,loc='best')
    finish(fig,'06-memory.png','06  GPU · Windows · WSL 메모리',
           '옅은 파란 영역: 학습 구간(중간 저장 포함). 앞부분은 로드/초기화, 뒷부분은 평가/최종 저장입니다.\n'
           f'약 3초 간격 실측, 최대 간격 {max_host_gap:.1f}초. 5초 초과 공백은 선을 끊었습니다. Windows와 WSL은 합산하지 않습니다.\n'
           f"PyTorch 자체 최대값: allocated {result['max_allocated_bytes']/gib:.3f} GiB · reserved {result['max_reserved_bytes']/gib:.3f} GiB.")

    with (out/'step-metrics.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=['step','samples','loss','gradient_norm','seconds','input_tokens','padded_tokens','supervised_tokens'])
        writer.writeheader(); writer.writerows({k:s[k] for k in writer.fieldnames} for s in steps)
    sources=[phase/name for name in ['events.jsonl','result.json','settings.json','runner-source.py','wsl-resources.jsonl']]+host_paths
    metadata={'source_phase':str(phase),'images':images,'optimizer_steps':len(steps),'validation_evaluations':1,
              'host_samples':len(hosts),'max_host_sample_gap_seconds':max_host_gap,
              'learning_rate_source':'constant verified in settings and runner source; not step telemetry',
              'sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}}
    (out/'plot-metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    assert len(images)==6 and all((out/name).stat().st_size>10000 for name in images)
    print(json.dumps({'output':str(out),'images':images,'checks':'PASS'},ensure_ascii=False))


if __name__=='__main__':
    main()

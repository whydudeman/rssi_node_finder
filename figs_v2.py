import json,sys,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt, matplotlib.ticker as tk
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.spines.top':False,'axes.spines.right':False})
D=sys.argv[1]; R=json.load(open(D+'/results_v2.json'))
NAMES={'esp32:ECS1stFloor':'ESP32-C3, ECS-1','esp32:EOW3rdFloorDay2':'ESP32-C3, EOW-3','esp32:EOW5thFloor':'ESP32-C3, EOW-5',
       'rh:lecture_theatre':'Pixel 3, аудитория','rh:corridor':'Pixel 3, коридор','rh:office':'Pixel 3, офис'}
ORDER=list(NAMES)
COL={'rss':'#257de0','ftm':'#f47230','hybw':'#00b894'}; LS={'rss':'-','ftm':'--','hybw':':'}
LAB={'rss':'RSSI','ftm':'FTM/RTT','hybw':'RSSI+FTM (взвеш.)'}
com=lambda v,p: (f'{v:.0f}' if float(v).is_integer() and v>1.01 else f'{v:.1f}').replace('.',',')
fig,axs=plt.subplots(2,3,figsize=(6.5,4.0),sharey=True)
for ax,k in zip(axs.flat,ORDER):
    ds,sc=k.split(':'); e=np.load(f"{D}/err_{ds}_{sc}.npz")
    for m in ['rss','ftm','hybw']:
        x=np.sort(e[m]); y=np.arange(1,len(x)+1)/len(x); ax.plot(x,y,LS[m],color=COL[m],lw=1.6,label=LAB[m])
    ax.set_title(NAMES[k],fontsize=8); ax.set_xlim(0,5); ax.set_xticks([0,1,2,3,4,5]); ax.yaxis.grid(True,color='#ddd',lw=0.5)
    ax.xaxis.set_major_formatter(tk.FuncFormatter(com)); ax.yaxis.set_major_formatter(tk.FuncFormatter(com))
for ax in axs[1]: ax.set_xlabel('Ошибка, м')
for ax in axs[:,0]: ax.set_ylabel('Доля измерений')
h,l=axs[0,0].get_legend_handles_labels(); fig.legend(h,l,loc='upper center',ncol=3,frameon=False,bbox_to_anchor=(0.5,1.0))
fig.tight_layout(rect=(0,0,1,0.93)); fig.savefig(D+'/fig1_cdf.png',dpi=300)
# calibration curve
C2={'ml_ftm':('#f47230','--','o','Мультилатерация FTM/RTT'),'ml_rss':('#257de0','--','s','Мультилатерация RSSI'),
    'fp_ftm':('#f47230','-','o','Радиокарта FTM/RTT'),'fp_rss':('#257de0','-','s','Радиокарта RSSI')}
fig,axs=plt.subplots(2,3,figsize=(6.5,4.0))
for ax,k in zip(axs.flat,ORDER):
    cv=R['ml'][k]['curve']; ntr=None
    xs=[];lab=[]
    keys=[kk for kk in ['5','10','20'] if kk in cv]+['all']
    for i,kk in enumerate(keys): xs.append(i); lab.append('все' if kk=='all' else kk)
    for m,(c,ls,mk,lb) in C2.items():
        ax.plot(xs,[cv[kk][m] for kk in keys],ls,color=c,marker=mk,ms=3.5,lw=1.4,label=lb)
    ax.set_xticks(xs); ax.set_xticklabels(lab); ax.set_title(NAMES[k],fontsize=8); ax.set_ylim(0,None)
    ax.yaxis.grid(True,color='#ddd',lw=0.5); ax.yaxis.set_major_formatter(tk.FuncFormatter(com))
for ax in axs[1]: ax.set_xlabel('Число калибровочных точек')
for ax in axs[:,0]: ax.set_ylabel('Средняя ошибка, м')
h,l=axs[0,0].get_legend_handles_labels(); fig.legend(h,l,loc='upper center',ncol=2,frameon=False,bbox_to_anchor=(0.5,1.0))
fig.tight_layout(rect=(0,0,1,0.9)); fig.savefig(D+'/fig2_calibration.png',dpi=300)
print('ok')

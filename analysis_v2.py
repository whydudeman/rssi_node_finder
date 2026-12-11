# Revision analysis (v6 of article). Reuses loaders from analysis.py.
import sys, json, numpy as np, pandas as pd, warnings
warnings.filterwarnings('ignore')
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestRegressor
from scipy.optimize import least_squares
ROOT=sys.argv[1]; OUT=sys.argv[2]
C=299792458.0; RNG=np.random.default_rng(1); KEEP={}
KS=[1,3,5,7,9,15,25,35,50,75,120,200,300]; WS=[0.05,0.1,0.2,0.35,0.5,0.75,1,1.5,2,3,5]
ESP=["ECS1stFloor","EOW3rdFloorDay2","EOW5thFloor"]; RH=["lecture_theatre","corridor","office"]

def load_esp(scene, split, rss=True):
    df=pd.read_csv(f"{ROOT}/ftm/ESP32C3_WiFi_FTM_RSSI/{scene}/{split}_DATASET.csv",header=None)
    seg=(df[0].diff()<0).cumsum().values
    if rss: ftm=df.iloc[:,3::2].values.astype(float); r=df.iloc[:,4::2].values.astype(float)
    else: ftm=df.iloc[:,3:].values.astype(float); r=np.full_like(ftm,np.nan)
    win=np.floor(df[0].values).astype(int)
    key=pd.Series(seg).astype(str)+"_"+pd.Series(win).astype(str)
    g=pd.DataFrame(np.hstack([df[[1,2]].values,ftm,r])).groupby(key.values,sort=False).mean()
    grp=pd.Series(seg).groupby(key.values,sort=False).first().values
    n=ftm.shape[1]
    return dict(xy=g.iloc[:,:2].values, ftm=g.iloc[:,2:2+n].values, rss=g.iloc[:,2+n:].values, grp=grp)

def load_rh(scene, split, agg=1, rtt_fill=1.5, rss_fill=-100.0):
    df=pd.read_csv(f"{ROOT}/rh/WiFi_RSS_RTT_Dataset_for_Model_Selection-master/data/database_{scene}_{split}.csv")
    rtt=df[[c for c in df.columns if 'RTT' in c]].values.astype(float)
    rss=df[[c for c in df.columns if 'RSS' in c]].values.astype(float)
    if scene not in KEEP: KEEP[scene]=(rtt<100000).mean(0)>0.5
    keep=KEEP[scene]; rtt=rtt[:,keep]; rss=rss[:,keep]
    ok_t=rtt<100000; ok_s=rss>-200
    xy=df[['X','Y']].values.astype(float)*0.6
    los=df['LOS APs'].fillna('').astype(str).values
    grp=pd.Series([f"{a}_{b}" for a,b in xy]).astype("category").cat.codes.values.astype(np.int64)
    rtt=rtt/1000.0
    d=dict(xy=xy, ftm=rtt, rss=rss, ok_t=ok_t, ok_s=ok_s, los=los, grp=grp, apid=np.where(keep)[0]+1)
    if agg>1:  # average consecutive scans within a point (missing ignored)
        idx=np.zeros(len(xy),int)
        for gname in np.unique(grp):
            m=np.where(grp==gname)[0]; idx[m]=np.arange(len(m))//agg
        key=grp*1000+idx
        f=np.where(ok_t,rtt,np.nan); s=np.where(ok_s,rss,np.nan)
        D=pd.DataFrame(np.hstack([xy,f,s])); D['k']=key
        G=D.groupby('k',sort=False).mean(); n=rtt.shape[1]
        d=dict(xy=G.iloc[:,:2].values, ftm=G.iloc[:,2:2+n].values, rss=G.iloc[:,2+n:2+2*n].values,
               grp=pd.Series(key).groupby(key,sort=False).first().values//1000, apid=d['apid'], los=None)
        d['ok_t']=~np.isnan(d['ftm']); d['ok_s']=~np.isnan(d['rss'])
    d['rtt_fill']=rtt_fill; d['rss_fill']=rss_fill
    return d

def feats(d, kind, fillmax=None):
    f=d['ftm'].copy(); r=d['rss'].copy()
    if 'ok_t' in d:
        f[~d['ok_t']]=fillmax*d['rtt_fill']; r[~d['ok_s']]=d['rss_fill']
    return {'rss':r,'ftm':f,'hyb':np.hstack([f,r])}[kind]

err=lambda p,y: np.linalg.norm(p-y,axis=1)
def cboot(e,grp,B=2000):
    g=pd.Series(e).groupby(grp); sm=g.sum().values; cn=g.count().values
    i=RNG.integers(0,len(sm),(B,len(sm))); bs=sm[i].sum(1)/cn[i].sum(1)
    return bs
def stats(e,grp):
    bs=cboot(e,grp)
    return dict(mean=float(e.mean()),median=float(np.median(e)),p90=float(np.percentile(e,90)),rmse=float(np.sqrt((e**2).mean())),
                ci95=[float(np.percentile(bs,2.5)),float(np.percentile(bs,97.5))])
def pdiff(e1,e2,grp):
    bs=cboot(e1-e2,grp,4000); m=float((e1-e2).mean())
    p=float(min(1.0,2*min((bs<=0).mean(),(bs>=0).mean())))
    return dict(mean=m,ci95=[float(np.percentile(bs,2.5)),float(np.percentile(bs,97.5))],ci90=[float(np.percentile(bs,5)),float(np.percentile(bs,95))],p=p)

def cv_knn(Z,y,g,W=None):
    best=None
    for w in ([None] if W is None else WS):
        Zw=Z if w is None else Z*np.r_[np.ones(W),np.full(Z.shape[1]-W,w)]
        for k in KS:
            es=[]
            for a,b in GroupKFold(5).split(Zw,y,g):
                kk=min(k,len(a)-1)
                m=KNeighborsRegressor(n_neighbors=kk,weights='distance').fit(Zw[a],y[a]); es.append(err(m.predict(Zw[b]),y[b]).mean())
            s=np.mean(es)
            if best is None or s<best[2]: best=(k,w,s)
    return best

def fp_run(tr,te,methods=('rss','ftm','hybw'),algo='knn'):
    fm=None
    if 'ok_t' in tr: fm=np.nanmax(np.where(tr['ok_t'],tr['ftm'],np.nan))
    out={}; E={}
    for m in methods:
        kind='hyb' if m.startswith('hyb') else m
        Xtr=feats(tr,kind,fm); Xte=feats(te,kind,fm)
        sc=StandardScaler().fit(Xtr); Ztr=sc.transform(Xtr); Zte=sc.transform(Xte)
        nf=tr['ftm'].shape[1]
        if algo=='rf':
            mdl=RandomForestRegressor(300,min_samples_leaf=3,n_jobs=-1,random_state=0).fit(Ztr,tr['xy']); p=mdl.predict(Zte); info={}
        else:
            if m=='hybw':
                k,w,_=cv_knn(Ztr,tr['xy'],tr['grp'],W=nf); Wv=np.r_[np.ones(nf),np.full(Ztr.shape[1]-nf,w)]
            else:
                k,w,_=cv_knn(Ztr,tr['xy'],tr['grp']); Wv=1.0
            k=min(k,len(Ztr)-1); mdl=KNeighborsRegressor(n_neighbors=k,weights='distance').fit(Ztr*Wv,tr['xy']); p=mdl.predict(Zte*Wv)
            info=dict(k=int(k),w=w,k_edge=bool(k==KS[-1]),w_edge=bool(w is not None and w in (WS[0],WS[-1])))
        e=err(p,te['xy']); E[m]=e; out[m]=dict(stats(e,te['grp']),**info)
    return out,E

def strongest_ap_baseline(tr,te):
    rt=np.where(np.isnan(tr['rss']),-200,tr['rss']); re=np.where(np.isnan(te['rss']),-200,te['rss'])
    if 'ok_s' in tr: rt=np.where(tr['ok_s'],rt,-200); re=np.where(te['ok_s'],re,-200)
    a_tr=rt.argmax(1); a_te=re.argmax(1)
    cent={a:tr['xy'][a_tr==a].mean(0) for a in np.unique(a_tr)}
    gm=tr['xy'].mean(0)
    p=np.array([cent.get(a,gm) for a in a_te]); return err(p,te['xy'])

def L(ds,sc,split,**kw):
    return load_esp(sc,split.upper()) if ds=='esp32' else load_rh(sc,split.lower(),**kw)

R={'fp':{},'sens':{},'ml':{},'temporal':{},'apsub':{},'rf':{},'nn_dist':{}}
diffs=[]
for ds,scs in [('esp32',ESP),('rh',RH)]:
  for sc in scs:
    key=f"{ds}:{sc}"; tr=L(ds,sc,'train'); te=L(ds,sc,'test')
    # distance test->nearest train position
    ptr=np.unique(tr['xy'].round(3),axis=0); pte=np.unique(te['xy'].round(3),axis=0)
    dnn=np.min(np.linalg.norm(pte[:,None]-ptr[None],axis=2),1)
    R['nn_dist'][key]=dict(min=float(dnn.min()),median=float(np.median(dnn)),max=float(dnn.max()),n_te=int(len(pte)),n_tr=int(len(ptr)))
    out,E=fp_run(tr,te,('rss','ftm','hyb','hybw'))
    eb=err(np.tile(tr['xy'].mean(0),(len(te['xy']),1)),te['xy']); out['baseline_mean']=stats(eb,te['grp'])
    es=strongest_ap_baseline(tr,te); out['baseline_strongest_ap']=stats(es,te['grp'])
    for a,b in [('rss','ftm'),('ftm','hybw'),('rss','hybw'),('ftm','hyb')]:
        dd=pdiff(E[a],E[b],te['grp']); dd['scene']=key; dd['pair']=f"{a}-{b}"; out[f"d_{a}_{b}"]=dd
        if (a,b)!=('ftm','hyb'): diffs.append(dd)
    np.savez(f"{OUT}/err_{ds}_{sc}.npz",**E)
    R['fp'][key]=out
    print(key,{m:round(out[m]['mean'],2) for m in ['rss','ftm','hyb','hybw']},'k/w',[(out[m]['k'],out[m]['w']) for m in ['rss','ftm','hybw']],'strongestAP',round(out['baseline_strongest_ap']['mean'],2),'nn',R['nn_dist'][key],flush=True)
    rf,_=fp_run(tr,te,('rss','ftm','hyb'),algo='rf'); R['rf'][key]={m:rf[m] for m in rf}
    print('  RF',{m:round(rf[m]['mean'],2) for m in rf},flush=True)
# Holm
ps=np.array([d['p'] for d in diffs]); order=np.argsort(ps); m=len(ps); adj=np.empty(m); run=0
for r,i in enumerate(order):
    run=max(run,min(1,(m-r)*ps[i])); adj[i]=run
for d,a in zip(diffs,adj): d['p_holm']=float(a)
print('Holm',[(d['scene'],d['pair'],round(d['mean'],2),round(d['p'],4),round(d['p_holm'],4)) for d in diffs])

# RH sensitivity: aggregation of 10 scans, missing-value constants
for sc in RH:
    key=f"rh:{sc}"; s={}
    tr=load_rh(sc,'train',agg=10); te=load_rh(sc,'test',agg=10); o,_=fp_run(tr,te,('rss','ftm','hybw')); s['agg10']={k:round(v['mean'],3) for k,v in o.items()}
    for rf_,sf in [(1.2,-100.0),(3.0,-100.0),(1.5,-95.0),(1.5,-110.0)]:
        tr=load_rh(sc,'train',rtt_fill=rf_,rss_fill=sf); te=load_rh(sc,'test',rtt_fill=rf_,rss_fill=sf)
        o,_=fp_run(tr,te,('rss','ftm')); s[f"fill_{rf_}_{sf}"]={k:round(v['mean'],3) for k,v in o.items()}
    R['sens'][key]=s; print(key,'sens',s,flush=True)

# ESP32: random 5-AP subsets
for sc in ESP:
    tr=load_esp(sc,'TRAIN'); te=load_esp(sc,'TEST'); res={'rss':[],'ftm':[]}
    for rep in range(10):
        sub=np.sort(RNG.choice(8,5,replace=False))
        t2={**tr,'ftm':tr['ftm'][:,sub],'rss':tr['rss'][:,sub]}; e2={**te,'ftm':te['ftm'][:,sub],'rss':te['rss'][:,sub]}
        o,_=fp_run(t2,e2,('rss','ftm'))
        for k in res: res[k].append(o[k]['mean'])
    R['apsub'][f"esp32:{sc}"]={k:dict(mean=float(np.mean(v)),min=float(np.min(v)),max=float(np.max(v))) for k,v in res.items()}
    print(sc,'5AP',R['apsub'][f"esp32:{sc}"],flush=True)

# Temporal: EOW-3 day1 (FTM only) -> day2 test
d1=load_esp("EOW3rdFloorDay1","TRAIN",rss=False); d2tr=load_esp("EOW3rdFloorDay2","TRAIN"); d2te=load_esp("EOW3rdFloorDay2","TEST")
for name,tr in [('day1',d1),('day2',d2tr)]:
    o,_=fp_run(tr,d2te,('ftm',)); R['temporal'][name]=o['ftm']; print('temporal',name,round(o['ftm']['mean'],2),flush=True)

json.dump(R,open(f"{OUT}/results_v2_part.json","w"),ensure_ascii=False,indent=1,default=float)
# ---------- multilateration with honest checks ----------
def fit_ftm(P,r,pad):
    lo=[P[:,0].min()-pad,P[:,1].min()-pad,0.3,-1e3]; hi=[P[:,0].max()+pad,P[:,1].max()+pad,5.0,1e3]
    x0=np.clip([P[np.argmin(r),0],P[np.argmin(r),1],1.0,np.median(r)-1],np.array(lo)+1e-6,np.array(hi)-1e-6)
    t=least_squares(lambda t: t[2]*np.linalg.norm(P-t[:2],axis=1)+t[3]-r,x0,loss='soft_l1',f_scale=1.0,bounds=(lo,hi)).x
    edge=bool(np.any(np.isclose(t[:2],lo[:2],atol=0.05))|np.any(np.isclose(t[:2],hi[:2],atol=0.05)))
    return t,edge
def fit_rss(P,s,pad):  # independent: x,y,P0,n
    lo=[P[:,0].min()-pad,P[:,1].min()-pad,-80,1.0]; hi=[P[:,0].max()+pad,P[:,1].max()+pad,0,8.0]
    x0=np.clip([P[np.argmax(s),0],P[np.argmax(s),1],-40,2.5],np.array(lo)+1e-6,np.array(hi)-1e-6)
    f=lambda t: t[2]-10*t[3]*np.log10(np.maximum(np.linalg.norm(P-t[:2],axis=1),0.3))-s
    t=least_squares(f,x0,loss='soft_l1',f_scale=2.0,bounds=(lo,hi)).x
    edge=bool(np.any(np.isclose(t[:2],lo[:2],atol=0.05))|np.any(np.isclose(t[:2],hi[:2],atol=0.05)))
    return t,edge,bool(np.isclose(t[3],1.0,atol=0.01) or np.isclose(t[3],8.0,atol=0.01))
def mlat(Rm,aps):
    out=[]
    for r in Rm:
        ok=np.isfinite(r)&(r>0)
        if ok.sum()<3: out.append([np.nan,np.nan]); continue
        A=aps[ok]; rr=r[ok]
        out.append(least_squares(lambda p: np.linalg.norm(A-p,axis=1)-rr,A.mean(0),loss='soft_l1',f_scale=1.0).x)
    return np.array(out)
def ml_scene(ds,sc,tr,te,pos_subset=None,pad=5.0):
    if ds=='esp32': rtr=tr['ftm']*1e-12*C/2; rte=te['ftm']*1e-12*C/2; oktr=np.isfinite(rtr); okte=np.isfinite(rte)
    else: rtr=tr['ftm']; rte=te['ftm']; oktr=tr['ok_t']; okte=te['ok_t']
    stR=np.where(tr['ok_s'],tr['rss'],np.nan) if 'ok_s' in tr else tr['rss']
    steR=np.where(te['ok_s'],te['rss'],np.nan) if 'ok_s' in te else te['rss']
    nap=rtr.shape[1]; apsF=[];apsS=[];info=[]
    Df=np.full(rte.shape,np.nan); Ds=np.full(rte.shape,np.nan)
    for j in range(nap):
        D=pd.DataFrame({'g':tr['grp'],'x':tr['xy'][:,0],'y':tr['xy'][:,1],'r':np.where(oktr[:,j],rtr[:,j],np.nan),'s':stR[:,j]})
        M=D.groupby('g').median()
        if pos_subset is not None: M=M.loc[M.index.isin(pos_subset)]
        Mf=M.dropna(subset=['r']); Ms=M.dropna(subset=['s'])
        tf,ef=fit_ftm(Mf[['x','y']].values,Mf['r'].values,pad); ts,es_,ne=fit_rss(Ms[['x','y']].values,Ms['s'].values,pad)
        apsF.append(tf[:2]); apsS.append(ts[:2])
        Df[:,j]=np.where(okte[:,j],(rte[:,j]-tf[3])/tf[2],np.nan)
        Ds[:,j]=10**((ts[2]-steR[:,j])/(10*ts[3]))
        info.append(dict(ftm_xy=[float(tf[0]),float(tf[1])],ftm_scale=float(tf[2]),ftm_off=float(tf[3]),ftm_edge=ef,
                         rss_xy=[float(ts[0]),float(ts[1])],rss_P0=float(ts[2]),rss_n=float(ts[3]),rss_edge=es_,rss_n_edge=ne,
                         ap_gap=float(np.linalg.norm(tf[:2]-ts[:2]))))
    sub=np.arange(len(te['xy']))
    if len(sub)>2000: sub=np.sort(RNG.choice(sub,2000,replace=False))
    pf=mlat(Df[sub],np.array(apsF)); ps=mlat(Ds[sub],np.array(apsS))
    ef=err(pf,te['xy'][sub]); es=err(ps,te['xy'][sub]); g=te['grp'][sub]
    okf=np.isfinite(ef); oks=np.isfinite(es)
    return dict(ftm=stats(ef[okf],g[okf]),rss=stats(es[oks],g[oks]),aps=info,
                n_edge_ftm=int(sum(i['ftm_edge'] for i in info)),n_edge_rss=int(sum(i['rss_edge'] for i in info)),
                rss_n=[round(i['rss_n'],2) for i in info])
for ds,scs in [('esp32',ESP),('rh',RH)]:
  for sc in scs:
    key=f"{ds}:{sc}"; tr=L(ds,sc,'train'); te=L(ds,sc,'test')
    r={'full':ml_scene(ds,sc,tr,te), 'pad15':{k:v for k,v in ml_scene(ds,sc,tr,te,pad=15.0).items() if k in('ftm','rss','n_edge_ftm','n_edge_rss')}}
    # calibration-count curve vs fingerprint trained on the same subset
    pos=np.unique(tr['grp']); curve={}
    for mcount in [5,10,20]:
        if mcount>=len(pos): continue
        vals={'ml_ftm':[],'ml_rss':[],'fp_rss':[],'fp_ftm':[]}
        for rep in range(8):
            ss=RNG.choice(pos,mcount,replace=False)
            o=ml_scene(ds,sc,tr,te,pos_subset=ss); vals['ml_ftm'].append(o['ftm']['mean']); vals['ml_rss'].append(o['rss']['mean'])
            msk=np.isin(tr['grp'],ss); t2={k:(v[msk] if isinstance(v,np.ndarray) and len(v)==len(msk) else v) for k,v in tr.items()}
            fo,_=fp_run(t2,te,('rss','ftm')); vals['fp_rss'].append(fo['rss']['mean']); vals['fp_ftm'].append(fo['ftm']['mean'])
        curve[mcount]={k:float(np.mean(v)) for k,v in vals.items()}
    curve['all']=dict(ml_ftm=r['full']['ftm']['mean'],ml_rss=r['full']['rss']['mean'],fp_rss=R['fp'][key]['rss']['mean'],fp_ftm=R['fp'][key]['ftm']['mean'])
    r['curve']=curve; R['ml'][key]=r
    print(key,'ML ftm %.2f rss %.2f edgesF %d edgesS %d n'%(r['full']['ftm']['mean'],r['full']['rss']['mean'],r['full']['n_edge_ftm'],r['full']['n_edge_rss']),r['full']['rss_n'],'pad15',{k:(round(v['mean'],2) if isinstance(v,dict) else v) for k,v in r['pad15'].items()},'curve',{k:{kk:round(vv,2) for kk,vv in v.items()} for k,v in curve.items()},flush=True)
json.dump(R,open(f"{OUT}/results_v2.json","w"),ensure_ascii=False,indent=1,default=float)
print('done')

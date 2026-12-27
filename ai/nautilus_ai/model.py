"""Edge-AI pipeline: train/test split (temporal-style holdout), metrics, latency, drift (PSI)."""
from __future__ import annotations
import time, json
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix
from .dataset import generate, FEATURES
def train_and_evaluate(n=6000, seed=42):
    X,y,raw,_=generate(n,seed)
    split=int(n*0.7); Xtr,ytr,Xte,yte=X[:split],y[:split],X[split:],y[split:]
    clf=RandomForestClassifier(n_estimators=160, max_depth=10, random_state=seed, n_jobs=-1)
    clf.fit(Xtr,ytr); pred=clf.predict(Xte); prob=clf.predict_proba(Xte)[:,1]
    tn,fp,fn,tp=confusion_matrix(yte,pred).ravel()
    # inference latency on held-out set
    t0=time.perf_counter(); [clf.predict_proba(Xte[i:i+1]) for i in range(min(300,len(Xte)))]; lat=(time.perf_counter()-t0)/min(300,len(Xte))*1000
    iso=IsolationForest(contamination=0.08, random_state=seed).fit(Xtr)
    return {"model":"RandomForest (160 trees, depth 10) — desktop proxy for TinyML/ONNX export",
      "dataset":"synthetic (see dataset.py); NOT real-machinery validated",
      "n":n,"test_n":int(len(Xte)),"features":FEATURES,
      "precision":round(float(precision_score(yte,pred,zero_division=0)),4),
      "recall":round(float(recall_score(yte,pred,zero_division=0)),4),
      "f1":round(float(f1_score(yte,pred,zero_division=0)),4),
      "false_positive_rate":round(float(fp/(fp+tn)) if fp+tn else 0.0,4),
      "confusion":{"tp":int(tp),"fp":int(fp),"tn":int(tn),"fn":int(fn)},
      "inference_latency_ms_per_sample_desktop":round(float(lat),3),
      "isolation_forest_test_anomaly_rate":round(float((iso.predict(Xte)<0).mean()),4)}, clf
def psi(expected, actual, bins=10):
    qs=np.quantile(expected, np.linspace(0,1,bins+1)); qs[0]-=1e-9; qs[-1]+=1e-9
    e,_=np.histogram(expected,bins=qs); a,_=np.histogram(actual,bins=qs)
    e=e/len(expected); a=a/len(actual); e=np.clip(e,1e-6,None); a=np.clip(a,1e-6,None)
    return float(np.sum((a-e)*np.log(a/e)))
def drift_report(X_ref, X_new):
    return {FEATURES[i]: round(psi(X_ref[:,i], X_new[:,i]),4) for i in range(X_ref.shape[1])}
if __name__=="__main__":
    m,clf=train_and_evaluate(); print(json.dumps(m,indent=2))

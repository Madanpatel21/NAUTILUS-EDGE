import subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"ai"))
def test_c_inference_parity_and_bench(tmp_path):
    exe = tmp_path/"edge_infer"
    subprocess.run(["gcc","-O2","-std=c11","-o",str(exe),str(ROOT/"ai/edge_model/edge_infer.c"),"-lm"],check=True)
    from nautilus_ai.dataset import generate
    X,y,raw,_ = generate(6000,42); sp=int(6000*0.7)
    from sklearn.ensemble import RandomForestClassifier
    clf=RandomForestClassifier(n_estimators=40,max_depth=6,random_state=42,n_jobs=-1).fit(X[:sp],y[:sp])
    inp="\n".join(",".join(f"{v:.6f}" for v in row) for row in X[sp:sp+200])
    out=subprocess.run([str(exe)],input=inp,capture_output=True,text=True,check=True).stdout.strip().splitlines()
    cp=np.array([float(l.split(",")[0]) for l in out]); pp=clf.predict_proba(X[sp:sp+200])[:,1]
    assert float(np.mean((cp>=0.5)==(pp>=0.5))) > 0.99
    bench=subprocess.run([str(exe),"--bench","2000"],capture_output=True,text=True,check=True).stdout
    assert "BENCH" in bench

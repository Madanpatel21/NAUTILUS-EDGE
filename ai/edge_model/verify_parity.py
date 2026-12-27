"""Verify C-export parity vs sklearn and measure host latency. Run order:
export_edge.py -> verify_parity.py -> export_onnx.py (see run_all_exports.sh)."""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nautilus_ai.dataset import generate
from sklearn.ensemble import RandomForestClassifier

def main():
    here=Path(__file__).resolve().parent
    exe=str(Path(tempfile.mkdtemp())/"edge_infer")
    subprocess.run(["gcc","-O2","-std=c11","-o",exe,str(here/"edge_infer.c"),"-lm"],check=True)
    X,y,raw,_=generate(6000,42); sp=int(6000*0.7)
    clf=RandomForestClassifier(n_estimators=40,max_depth=6,random_state=42,n_jobs=-1).fit(X[:sp],y[:sp])
    inp="\n".join(",".join(f"{v:.6f}" for v in row) for row in X[sp:sp+500])
    out=subprocess.run([exe],input=inp,capture_output=True,text=True,check=True).stdout.strip().splitlines()
    cp=np.array([float(l.split(",")[0]) for l in out]); pp=clf.predict_proba(X[sp:sp+500])[:,1]
    bench=subprocess.run([exe,"--bench","100000"],capture_output=True,text=True,check=True).stdout
    us=float(bench.split("us_per_sample=")[1].split()[0])
    m=json.loads((here/"edge_metrics.json").read_text())
    m["c_parity"]={"n":500,"class_agreement":round(float(np.mean((cp>=0.5)==(pp>=0.5))),4),
                  "max_prob_diff":round(float(np.max(np.abs(cp-pp))),6)}
    m["c_host_latency"]={"us_per_sample_x86_measured":us,"n_bench":100000,
                        "note":"host x86 -O2; MCU latency TBD on target (FPU dependent)"}
    m["quantization"]=m.get("int8",{}).get("summary","float32 thresholds (6dp). int8/fixed-point quantization NOT yet done — next step.")
    (here/"edge_metrics.json").write_text(json.dumps(m,indent=2))
    print(json.dumps({"c_parity":m["c_parity"],"c_host_latency":m["c_host_latency"]},indent=2))
if __name__=="__main__": main()

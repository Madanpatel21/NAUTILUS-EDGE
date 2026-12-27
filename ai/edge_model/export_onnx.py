"""Export the compact forest to ONNX and verify parity with onnxruntime."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nautilus_ai.dataset import generate
from sklearn.ensemble import RandomForestClassifier
from skl2onnx import to_onnx
import onnxruntime as ort

def main():
    X,y,raw,_ = generate(6000,42); sp=int(6000*0.7)
    clf=RandomForestClassifier(n_estimators=40,max_depth=6,random_state=42,n_jobs=-1).fit(X[:sp],y[:sp])
    onx=to_onnx(clf, X[:sp].astype(np.float32), target_opset=12)
    here=Path(__file__).resolve().parent
    (here/"edge_forest.onnx").write_bytes(onx.SerializeToString())
    sess=ort.InferenceSession(str(here/"edge_forest.onnx"), providers=["CPUExecutionProvider"])
    inp=sess.get_inputs()[0].name
    Xte=X[sp:sp+500].astype(np.float32)
    pp=clf.predict_proba(Xte)[:,1]
    got=None
    for o in sess.run(None,{inp:Xte}):
        if isinstance(o,np.ndarray) and o.dtype!=object and o.ndim==2 and o.shape[1]>=2: got=o[:,1]
        elif isinstance(o,list) and o and isinstance(o[0],dict): got=np.array([d.get(1,0.0) if 1 in d else d.get("1",0.0) for d in o])
    assert got is not None, "no probability output parsed"
    m=json.loads((here/"edge_metrics.json").read_text())
    m["onnx"]={"file":"edge_forest.onnx","parity_n":500,
      "class_agreement":round(float(np.mean((got>=0.5)==(pp>=0.5))),4),
      "max_prob_diff":round(float(np.max(np.abs(got-pp))),6),
      "bytes":(here/"edge_forest.onnx").stat().st_size}
    (here/"edge_metrics.json").write_text(json.dumps(m,indent=2))
    print(json.dumps(m["onnx"],indent=2))
if __name__=="__main__": main()

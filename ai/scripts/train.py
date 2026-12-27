import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from nautilus_ai.model import train_and_evaluate, drift_report
from nautilus_ai.dataset import generate
import joblib, numpy as np
m, clf = train_and_evaluate()
root = Path(__file__).resolve().parents[2]
(root/"ai"/"metrics.json").write_text(json.dumps(m, indent=2))
joblib.dump(clf, root/"ai"/"model.joblib")
X,y,raw,feat = generate(6000,42)
np.savetxt(root/"ai"/"data"/"synthetic_sample.csv", np.column_stack([X,raw]), delimiter=",", header=",".join(feat+["label_raw"]), comments="", fmt="%.4f")
print(json.dumps(m,indent=2))

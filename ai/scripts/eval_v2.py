"""Cross-domain experiment: v1 (random-walk synthetic) vs v2 (physics MVM synthetic).

Trains the compact edge-config forest (40 trees, depth 6) on each dataset and
evaluates on both held-out sets. Both datasets are SYNTHETIC — v2 is physics-
parameterized but not calibrated to any real engine, so this measures generator
domain shift only, NOT field performance. Writes ai/metrics_v2.json.
Run: python3 ai/scripts/eval_v2.py
"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from nautilus_ai.dataset import generate as generate_v1, FEATURES
from nautilus_ai.dataset_v2 import generate_v2
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, f1_score

def prf(yte, pred):
    return {"precision": round(float(precision_score(yte, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(yte, pred, zero_division=0)), 4),
            "f1": round(float(f1_score(yte, pred, zero_division=0)), 4)}

def fit(X, y):
    return RandomForestClassifier(n_estimators=40, max_depth=6, random_state=42, n_jobs=-1).fit(X, y)

def main():
    X1, y1, _, _ = generate_v1(6000, 42); sp = int(6000 * 0.7)
    X1tr, y1tr, X1te, y1te = X1[:sp], y1[:sp], X1[sp:], y1[sp:]
    print("generating v2 train/test (physics episodes)...")
    X2, y2, _, _ = generate_v2(6000, 42)
    X2tr, y2tr = X2[:sp], y2[:sp]
    X2te, y2te, _, _ = generate_v2(6000, 123)
    m_v1 = fit(X1tr, y1tr); m_v2 = fit(X2tr, y2tr)
    results = {
        "note": "BOTH datasets synthetic; v2 = MVM physics simulator with domain randomization, not calibrated to a real engine. Cross-domain gaps measure generator shift only.",
        "features": FEATURES,
        "train_v1_test_v1": prf(y1te, m_v1.predict(X1te)),
        "train_v1_test_v2": prf(y2te, m_v1.predict(X2te)),
        "train_v2_test_v2": prf(y2te, m_v2.predict(X2te)),
        "train_v2_test_v1": prf(y1te, m_v2.predict(X1te)),
        "v2_test_anomaly_rate": round(float(y2te.mean()), 4),
        "v1_test_anomaly_rate": round(float(y1te.mean()), 4),
    }
    out = Path(__file__).resolve().parent.parent / "metrics_v2.json"
    out.write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))

if __name__ == "__main__": main()

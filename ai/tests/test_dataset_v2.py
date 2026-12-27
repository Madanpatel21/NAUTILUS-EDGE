import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai"))

def test_dataset_v2_physics_shapes_and_label_separation():
    from nautilus_ai.dataset_v2 import generate_v2
    from nautilus_ai.dataset import FEATURES
    X, y, lab, feats = generate_v2(600, 42)
    assert X.shape == (600, 8) and feats == FEATURES
    assert set(np.unique(y)) <= {0, 1}
    assert not np.isnan(X).any()
    assert X[:, 2].min() >= 0  # rpm observations physically bounded
    # injected wear classes must separate on physics channels
    assert X[lab == 2, 1].mean() > X[lab == 0, 1].mean() + 2   # vibration proxy
    assert X[lab == 2, 0].mean() > X[lab == 0, 0].mean() + 5   # coolant temperature
    assert X[lab == 2, 3].mean() < X[lab == 0, 3].mean()       # oil pressure drops with wear

def test_metrics_v2_cross_domain_file():
    m = json.loads((ROOT / "ai" / "metrics_v2.json").read_text())
    for k in ("train_v1_test_v1", "train_v1_test_v2", "train_v2_test_v2", "train_v2_test_v1"):
        assert 0.0 <= m[k]["f1"] <= 1.0
    assert "synthetic" in m["note"].lower()

import json, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai"))
sys.path.insert(0, str(ROOT / "ai" / "edge_model"))

def _train():
    from nautilus_ai.dataset import generate
    from sklearn.ensemble import RandomForestClassifier
    X, y, raw, _ = generate(6000, 42); sp = int(6000 * 0.7)
    clf = RandomForestClassifier(n_estimators=40, max_depth=6, random_state=42, n_jobs=-1).fit(X[:sp], y[:sp])
    return clf, X[:sp], X[sp:], y[sp:]

def test_int8_c_matches_python_sim_and_metrics():
    from quantization import feature_ranges, quantize_forest, predict_quantized
    clf, Xtr, Xte, yte = _train()
    mn, scale, levels = feature_ranges(Xtr, 8)
    trees = quantize_forest(clf, mn, scale, levels)
    sim = predict_quantized(trees, Xte[:200], mn, scale, levels)
    # compiled C must reproduce the Python quantized simulation
    import tempfile
    exe = str(Path(tempfile.mkdtemp()) / "edge_infer_int8")
    subprocess.run(["gcc", "-O2", "-std=c11", "-o", exe, str(ROOT / "ai/edge_model/edge_infer_int8.c"), "-lm"], check=True)
    inp = "\n".join(",".join(f"{v:.6f}" for v in row) for row in Xte[:200])
    out = subprocess.run([exe], input=inp, capture_output=True, text=True, check=True).stdout.strip().splitlines()
    cp = np.array([float(l.split(",")[0]) for l in out])
    assert float(np.max(np.abs(cp - sim))) < 0.01
    assert float(np.mean((cp >= 0.5) == (sim >= 0.5))) > 0.99
    bench = subprocess.run([exe, "--bench", "1000"], capture_output=True, text=True, check=True).stdout
    assert "BENCH" in bench
    # size + accuracy claims recorded in metrics must hold
    m = json.loads((ROOT / "ai/edge_model/edge_metrics.json").read_text())
    assert "int8" in m and "int16" in m["int8"]
    assert m["int8"]["int8"]["est_flash_bytes"] < m["int8"]["float32_reference"]["est_flash_bytes"] * 0.4
    assert abs(m["int8"]["int8"]["metrics"]["f1"] - m["int8"]["float32_reference"]["metrics"]["f1"]) < 0.01
    assert m["int8"]["c_verification"]["int8"]["c_vs_python_sim_max_prob_diff"] < 0.01

def test_int16_c_matches_python_sim():
    from quantization import feature_ranges, quantize_forest, predict_quantized
    clf, Xtr, Xte, yte = _train()
    mn, scale, levels = feature_ranges(Xtr, 16)
    trees = quantize_forest(clf, mn, scale, levels)
    sim = predict_quantized(trees, Xte[:200], mn, scale, levels)
    import tempfile
    exe = str(Path(tempfile.mkdtemp()) / "edge_infer_int16")
    subprocess.run(["gcc", "-O2", "-std=c11", "-o", exe, str(ROOT / "ai/edge_model/edge_infer_int16.c"), "-lm"], check=True)
    inp = "\n".join(",".join(f"{v:.6f}" for v in row) for row in Xte[:200])
    out = subprocess.run([exe], input=inp, capture_output=True, text=True, check=True).stdout.strip().splitlines()
    cp = np.array([float(l.split(",")[0]) for l in out])
    assert float(np.max(np.abs(cp - sim))) < 0.01
    assert float(np.mean((cp >= 0.5) == (sim >= 0.5))) > 0.99

def test_tflite_int8_distilled_model_runs_and_agrees():
    import pytest
    tf = pytest.importorskip("tensorflow")
    from nautilus_ai.dataset import generate
    from sklearn.ensemble import RandomForestClassifier
    tfl_path = ROOT / "ai/edge_model/edge_mlp_int8.tflite"
    assert tfl_path.exists()
    m = json.loads((ROOT / "ai/edge_model/edge_metrics.json").read_text())
    assert tfl_path.stat().st_size == m["tflite"]["bytes"]
    assert tfl_path.stat().st_size < 20000
    X, y, raw, _ = generate(6000, 42); sp = int(6000 * 0.7)
    clf = RandomForestClassifier(n_estimators=40, max_depth=6, random_state=42, n_jobs=-1).fit(X[:sp], y[:sp])
    pp = clf.predict_proba(X[sp:sp + 200])[:, 1]
    mu = np.array(m["tflite"]["input_preprocessing"]["mu"]); sd = np.array(m["tflite"]["input_preprocessing"]["sd"])
    interp = tf.lite.Interpreter(model_path=str(tfl_path)); interp.allocate_tensors()
    inp = interp.get_input_details()[0]; outp = interp.get_output_details()[0]
    def sz(d):
        qp = d["quantization_parameters"]; sc = qp.get("scale", qp.get("scales")); zp = qp.get("zero_point", qp.get("zero_points"))
        return float(np.ravel(sc)[0]), int(np.ravel(zp)[0])
    in_s, in_z = sz(inp); out_s, out_z = sz(outp)
    preds = []
    for row in ((X[sp:sp + 200] - mu) / sd).astype(np.float32):
        q = np.clip(np.rint(row / in_s + in_z), -128, 127).astype(np.int8).reshape(1, 8)
        interp.set_tensor(inp["index"], q); interp.invoke()
        preds.append(float((interp.get_tensor(outp["index"]).ravel().astype(np.float64)[0] - out_z) * out_s))
    preds = np.array(preds)
    assert float(np.mean((preds >= 0.5) == (pp >= 0.5))) > 0.95

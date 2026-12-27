"""Verify compiled C int8/int16 inference reproduces the Python quantized simulation
(quantization.py) and measure host latency. Run after quantize_edge.py.
Pipeline: export_edge.py -> verify_parity.py -> export_onnx.py -> quantize_edge.py -> verify_int8.py"""
import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nautilus_ai.dataset import generate
from quantization import feature_ranges, quantize_forest, predict_quantized
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, f1_score

def run_variant(here, bits, Xte, yte, clf):
    src = here / f"edge_infer_int{bits}.c"
    exe = str(Path(tempfile.mkdtemp()) / f"edge_infer_int{bits}")
    subprocess.run(["gcc", "-O2", "-std=c11", "-o", exe, str(src), "-lm"], check=True)
    inp = "\n".join(",".join(f"{v:.6f}" for v in row) for row in Xte)
    out = subprocess.run([exe], input=inp, capture_output=True, text=True, check=True).stdout.strip().splitlines()
    cp = np.array([float(l.split(",")[0]) for l in out])
    bench = subprocess.run([exe, "--bench", "100000"], capture_output=True, text=True, check=True).stdout
    us = float(bench.split("us_per_sample=")[1].split()[0])
    return cp, us

def main():
    here = Path(__file__).resolve().parent
    X, y, raw, _ = generate(6000, 42); sp = int(6000 * 0.7)
    Xtr, ytr, Xte_full, yte_full = X[:sp], y[:sp], X[sp:], y[sp:]
    clf = RandomForestClassifier(n_estimators=40, max_depth=6, random_state=42, n_jobs=-1).fit(Xtr, ytr)
    pp = clf.predict_proba(Xte_full)[:, 1]
    Xte, yte = Xte_full[:500], yte_full[:500]
    verif = {}
    for bits in (8, 16):
        mn, scale, levels = feature_ranges(Xtr, bits)
        trees = quantize_forest(clf, mn, scale, levels)
        sim = predict_quantized(trees, Xte, mn, scale, levels)
        cp, us = run_variant(here, bits, Xte, yte, clf)
        pp500 = pp[:500]
        verif[f"int{bits}"] = {
            "n": 500,
            "c_vs_python_sim_max_prob_diff": round(float(np.max(np.abs(cp - sim))), 6),
            "c_vs_float_class_agreement": round(float(np.mean((cp >= 0.5) == (pp500 >= 0.5))), 4),
            "c_precision": round(float(precision_score(yte, cp >= 0.5, zero_division=0)), 4),
            "c_recall": round(float(recall_score(yte, cp >= 0.5, zero_division=0)), 4),
            "c_f1": round(float(f1_score(yte, cp >= 0.5, zero_division=0)), 4),
            "host_us_per_sample_x86": us,
            "note": "host x86 -O2; MCU latency/RAM TBD on target",
        }
        print(f"bits={bits}: C vs sim maxdiff={verif[f'int{bits}']['c_vs_python_sim_max_prob_diff']} "
              f"agree_vs_float={verif[f'int{bits}']['c_vs_float_class_agreement']} us={us}")
    m = json.loads((here / "edge_metrics.json").read_text())
    if "int8" not in m:
        raise SystemExit("edge_metrics.json has no 'int8' section — run quantize_edge.py first")
    m["int8"]["c_verification"] = verif
    m["int8"]["host_latency_note"] = "host x86 -O2 measurements only; MCU latency TBD on target hardware (ARM FPU/MPU dependent)"
    m["quantization"] = m["int8"]["summary"]
    (here / "edge_metrics.json").write_text(json.dumps(m, indent=2))
    print(json.dumps(verif, indent=2))

if __name__ == "__main__": main()

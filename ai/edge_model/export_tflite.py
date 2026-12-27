"""Distill the forest into a tiny MLP and export a fully-int8 TFLite model.

Why a separate model: TFLite has no TreeEnsemble op, so the forest itself cannot be
converted. This trains a small MLP (8 -> 32 -> 16 -> 1) on the forest's soft labels
(train split + augmented synthetic samples from the same generator), then post-training int8-quantizes with a
representative dataset of standardized train inputs (raw mixed-scale features cannot
share a single int8 input tensor scale - the caller standardizes with train mu/sd). The resulting edge_mlp_int8.tflite uses
only FULLY_CONNECTED/RELU-class ops and is usable from TFLite Micro / tflite-runtime.
This is a DIFFERENT model from the int8 forest — its metrics are recorded separately
under metrics["tflite"] and must not be quoted as forest metrics.
Export-time dependency: tensorflow-cpu (not a runtime dependency anywhere).
Run: python3 export_tflite.py  (after quantize_edge.py)
"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from nautilus_ai.dataset import generate, FEATURES
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import precision_score, recall_score, f1_score

def prf(yte, pred):
    return {"precision": round(float(precision_score(yte, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(yte, pred, zero_division=0)), 4),
            "f1": round(float(f1_score(yte, pred, zero_division=0)), 4)}

def main():
    import tensorflow as tf
    tf.get_logger().setLevel("ERROR")
    here = Path(__file__).resolve().parent
    X, y, raw, _ = generate(6000, 42); sp = int(6000 * 0.7)
    Xtr, ytr, Xte, yte = X[:sp], y[:sp], X[sp:], y[sp:]
    clf = RandomForestClassifier(n_estimators=40, max_depth=6, random_state=42, n_jobs=-1).fit(Xtr, ytr)
    pp = clf.predict_proba(Xte)[:, 1]
    # Distillation pool: train split (soft labels) + augmented synthetic samples (forest soft labels)
    Xa, ya, _, _ = generate(30000, 777)
    pa = clf.predict_proba(Xa)[:, 1]
    Xd = np.vstack([Xtr, Xa]).astype(np.float32)
    yd = np.concatenate([clf.predict_proba(Xtr)[:, 1], pa]).astype(np.float32).reshape(-1, 1)
    mu, sd = Xtr.mean(0), Xtr.std(0)
    Xd_s = (Xd - mu) / sd
    tf.random.set_seed(42)
    student = tf.keras.Sequential([
        tf.keras.layers.Input(shape=(8,)),
        tf.keras.layers.Dense(32, activation="relu"),
        tf.keras.layers.Dense(16, activation="relu"),
        tf.keras.layers.Dense(1, activation="sigmoid"),
    ])
    student.compile(optimizer=tf.keras.optimizers.Adam(0.003), loss="binary_crossentropy")
    student.fit(Xd_s, yd, epochs=40, batch_size=256, verbose=0)
    # NOTE: raw-feature int8 inputs fail here - one per-tensor scale cannot cover rpm (~1800)
    # and vibration (~15) together. The deployed graph therefore takes STANDARDIZED inputs
    # (caller applies (x-mu)/sd with the constants recorded in metrics; ranges then match).
    deploy = student
    pf = deploy.predict(((Xte - mu) / sd).astype(np.float32), verbose=0).ravel()
    float_m = prf(yte, (pf >= 0.5).astype(int))
    float_agree = round(float(np.mean((pf >= 0.5) == (pp >= 0.5))), 4)
    print("distilled float MLP:", float_m, "agree_vs_forest:", float_agree)
    # Full-int8 conversion with representative dataset of RAW train inputs
    def representative():
        for row in ((Xtr[:2000] - mu) / sd).astype(np.float32):
            yield [row.reshape(1, 8)]
    converter = tf.lite.TFLiteConverter.from_keras_model(deploy)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = representative
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = tf.int8
    converter.inference_output_type = tf.int8
    tfl = converter.convert()
    out_path = here / "edge_mlp_int8.tflite"
    out_path.write_bytes(tfl)
    # Verify with the interpreter on the first 500 test rows (dequantize output)
    interp = tf.lite.Interpreter(model_path=str(out_path))
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]; outp = interp.get_output_details()[0]
    def _scale_zp(d):
        qp = d["quantization_parameters"]
        sc = qp.get("scale", qp.get("scales")); zp = qp.get("zero_point", qp.get("zero_points"))
        return float(np.ravel(sc)[0]), int(np.ravel(zp)[0])
    in_scale, in_zp = _scale_zp(inp); out_scale, out_zp = _scale_zp(outp)
    preds = []
    for row in ((Xte[:500] - mu) / sd).astype(np.float32):
        q = np.clip(np.rint(row / in_scale + in_zp), -128, 127).astype(np.int8).reshape(1, 8)
        interp.set_tensor(inp["index"], q)
        interp.invoke()
        o = interp.get_tensor(outp["index"]).ravel().astype(np.float64)
        preds.append(float((o[0] - out_zp) * out_scale))  # dequantize: real = scale*(q - zero_point)
    preds = np.array(preds)
    int8_m = prf(yte[:500], (preds >= 0.5).astype(int))
    info = {
        "file": "edge_mlp_int8.tflite",
        "bytes": len(tfl),
        "model": "distilled MLP 8->32->16->1 (relu, sigmoid), full-int8 post-training quantization",
        "input_preprocessing": {"mu": [round(float(v),6) for v in mu], "sd": [round(float(v),6) for v in sd], "note": "caller standardizes raw features with train mu/sd before int8 input quantization (raw mixed-scale features cannot share one int8 tensor scale)"},
        "ops_note": "FULLY_CONNECTED/RELU-class ops only - TFLite Micro compatible in principle; on-target TFLM build/memory TBD (no board)",
        "float_metrics_on_test1800": float_m,
        "float_class_agreement_vs_forest": float_agree,
        "int8_metrics_on_test500": int8_m,
        "int8_class_agreement_vs_float_mlp_500": round(float(np.mean((preds >= 0.5) == (pf[:500] >= 0.5))), 4),
        "int8_class_agreement_vs_forest_500": round(float(np.mean((preds >= 0.5) == (pp[:500] >= 0.5))), 4),
        "distinct_from_forest": True,
        "tensorflow_version": tf.__version__,
    }
    print(json.dumps(info, indent=2))
    m = json.loads((here / "edge_metrics.json").read_text())
    m["tflite"] = info
    (here / "edge_metrics.json").write_text(json.dumps(m, indent=2))

if __name__ == "__main__": main()

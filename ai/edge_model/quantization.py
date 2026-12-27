"""Int8/int16 quantization for the exported RandomForest.

Scheme (matches edge_infer_int8.c / edge_infer_int16.c exactly):
- Per-feature affine input quantization: q = clamp(round((x - min) / scale), 0, levels)
  with min/scale from the TRAIN split ranges expanded by a 5% margin.
- Tree thresholds are quantized into the same per-feature code space, so the C code
  compares quantized input codes against quantized threshold codes (no floats at runtime).
- Leaf anomaly probabilities are quantized to uint8: p_q = round(p * 255), used as p_q/255.
- Node layout (structure-of-arrays equivalent, packed structs):
    int8 variant : int8 feature (-1 = leaf), uint8 threshold, uint8 left, uint8 right, uint8 p_q  -> 5 B/node
    int16 variant: int8 feature, uint8 left, uint8 right, uint8 p_q, uint16 threshold              -> 6 B/node
  vs the float32 export at 16 B/node (alignment-padded struct).
This module is the Python mirror used for evaluation; verify_int8.py checks the compiled
C inference reproduces these quantized predictions.
"""
import numpy as np

MARGIN = 0.05

def feature_ranges(X_train, bits, margin=MARGIN):
    levels = (1 << bits) - 1
    mn = X_train.min(0); mx = X_train.max(0); span = mx - mn
    mn = mn - margin * span; mx = mx + margin * span
    scale = (mx - mn) / levels
    return mn, scale, levels

def quantize_value(v, mn_f, scale_f, levels):
    return int(np.clip(np.rint((v - mn_f) / scale_f), 0, levels))

def quantize_forest(clf, mn, scale, levels):
    """Return list per tree of node tuples (feature, thr_q, left, right, p_q).
    Leaf: feature=-1, thr_q=0, left=right=255 (unused), p_q=round(p*255)."""
    trees = []
    for est in clf.estimators_:
        t = est.tree_; nodes = []
        for i in range(t.node_count):
            l, r = int(t.children_left[i]), int(t.children_right[i])
            if l == -1:
                v = t.value[i][0]; p = float(v[1] / v.sum()) if v.sum() > 0 else 0.0
                nodes.append((-1, 0, 255, 255, int(np.rint(p * 255))))
            else:
                f = int(t.feature[i])
                tq = quantize_value(float(t.threshold[i]), mn[f], scale[f], levels)
                nodes.append((f, tq, l, r, 0))
        trees.append(nodes)
    return trees

def quantize_inputs(X, mn, scale, levels):
    return np.clip(np.rint((X - mn) / scale), 0, levels)

def predict_quantized(trees, X, mn, scale, levels):
    """Simulate the C inference exactly: quantized inputs vs quantized thresholds."""
    Xq = quantize_inputs(X, mn, scale, levels)
    probs = np.zeros(len(X), dtype=np.float64)
    for nodes in trees:
        idx = np.zeros(len(X), dtype=int)
        for _ in range(32):
            feat = np.array([nodes[i][0] for i in idx])
            act = feat >= 0
            if not act.any():
                break
            thr = np.array([nodes[i][1] for i in idx[act]])
            left = np.array([nodes[i][2] for i in idx[act]])
            right = np.array([nodes[i][3] for i in idx[act]])
            go_left = Xq[act, feat[act]] <= thr
            nxt = idx.copy()
            nxt[act] = np.where(go_left, left, right)
            idx = nxt
        probs += np.array([nodes[i][4] for i in idx], dtype=np.float64) / 255.0
    return probs / len(trees)

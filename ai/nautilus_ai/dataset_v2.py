"""Physics-driven synthetic dataset (v2) for domain-shift evaluation.

Episodes are simulated with the MVM PhysicsEngine (twin v2) under domain
randomization: rated speed/power class, wear class (label), propeller fouling,
cooling fouling, injector degradation, telegraph profile, coolant inlet temp.
Core channels (rpm, coolant temp, oil pressure, fuel flow) come from the
physics integration; vibration/current/voltage/flow remain documented
empirical proxies (an MVM does not predict them) with observation noise.

STILL SYNTHETIC: parameters are plausible simulator assumptions, not
calibrated from a real engine, and labels derive from the *injected* wear
class. Use for robustness/cross-domain experiments (train v1 ↔ test v2),
never as field-performance evidence.
"""
from __future__ import annotations
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "twin"))
from nautilus_ai.dataset import FEATURES  # noqa: E402
from nautilus_twin.physics import PhysicsEngine, EngineParams  # noqa: E402

def _episode(rng):
    label = rng.choice([0, 1, 2], p=[0.72, 0.20, 0.08])
    wear = {0: rng.uniform(0, 0.08), 1: rng.uniform(0.15, 0.55), 2: rng.uniform(0.6, 1.0)}[label]
    rated_rpm = float(rng.choice([900.0, 1200.0, 1500.0, 1800.0]))
    rated_kw = float(rng.uniform(200.0, 1100.0))
    mode = "propulsion" if rng.random() < 0.6 else "genset"
    params = EngineParams(rated_rpm=rated_rpm, rated_power_kw=rated_kw)
    eng = PhysicsEngine(params=params, mode=mode, wear=float(wear),
                        prop_fouling=float(rng.uniform(0, 0.8) if label else rng.uniform(0, 0.25)),
                        cooling_fouling=float(rng.uniform(0, 0.7) if label else rng.uniform(0, 0.15)),
                        injector_degradation=float(rng.uniform(0, 0.5) if label == 2 else rng.uniform(0, 0.15)),
                        coolant_inlet_c=float(rng.uniform(28.0, 38.0)))
    telegraph = float(rng.uniform(20, 100))
    load_kw = float(rng.uniform(0.1, 0.95) * rated_kw)
    steps = 60
    rows = []
    for i in range(steps):
        if i > 0 and i % rng.integers(15, 30) == 0:
            telegraph = float(np.clip(telegraph + rng.normal(0, 25), 5, 100))
            load_kw = float(np.clip(load_kw * rng.uniform(0.6, 1.4), 0.05 * rated_kw, 0.98 * rated_kw))
        if mode == "propulsion":
            eng.set_telegraph(telegraph)
        else:
            # Real gensets accept electrical load only near synchronous speed;
            # applying full load at idle lugs/stalls the engine (as the MVM shows).
            cmd_rpm = 0.833 * rated_rpm
            speed_frac = (eng.omega * 60.0 / (2 * 3.141592653589793)) / cmd_rpm if cmd_rpm else 0.0
            applied = load_kw * float(min(1.0, max(0.0, (speed_frac - 0.75) / 0.2)))
            eng.set_load_kw(applied)
        st = eng.step(5.0)
        rows.append(st)
    return label, rows

def generate_v2(n=6000, seed=42):
    """Return X, y, label, FEATURES with the same semantics/order as dataset.generate."""
    rng = np.random.default_rng(seed)
    noise = np.random.RandomState(seed + 1000)
    X_rows, labels = [], []
    while len(X_rows) < n:
        label, rows = _episode(rng)
        for st in rows[5:]:  # discard cold-start transient
            if len(X_rows) >= n: break
            X_rows.append([
                st["temperature_c"] + noise.normal(0, 1.2),
                max(0.05, st["vibration_mm_s"] + noise.uniform(0, 0.35)),
                max(0.0, st["rpm"] + noise.normal(0, 8)),
                max(0.0, st["oil_pressure_bar"] + noise.normal(0, 0.1)),
                8 + min(1.4, st["shaft_power_kw"] / 300.0) * 30 + st["wear"] * 18 + noise.normal(0, 1.0),
                24 - min(1.2, st["shaft_power_kw"] / 300.0) * 1.8 - st["wear"] * 2.5 + noise.normal(0, 0.18),
                max(0.0, st["fuel_lph"] + noise.normal(0, 0.3)),
                40 + min(1.2, st["shaft_power_kw"] / 300.0) * 66 - st["wear"] * 15 + noise.normal(0, 2.0),
            ])
            labels.append(label)
    X = np.array(X_rows, dtype=float)
    label_arr = np.array(labels, dtype=int)
    y = (label_arr > 0).astype(int)
    return X, y, label_arr, FEATURES

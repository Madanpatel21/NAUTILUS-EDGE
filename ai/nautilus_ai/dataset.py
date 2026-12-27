"""Synthetic dataset generator. LIMITATION: synthetic only — NOT validated on real machinery."""
from __future__ import annotations
import numpy as np
FEATURES=["temperature_c","vibration_mm_s","rpm","pressure_bar","current_a","voltage_v","fuel_lph","flow_lpm"]
def generate(n=6000, seed=42):
    rng=np.random.RandomState(seed)
    label=rng.choice([0,1,2], size=n, p=[0.72,0.20,0.08])  # 0 normal 1 degrading 2 fault
    load=rng.uniform(0.3,1.05,size=n)
    wear=np.where(label==0, rng.uniform(0,0.08,n), np.where(label==1, rng.uniform(0.15,0.55,n), rng.uniform(0.6,1.0,n)))
    X=np.column_stack([
        62+load*28+wear*38+rng.normal(0,1.6,n),
        1.1+load*1.6+wear**2*11+rng.uniform(0,0.4,n),
        600+load*1200+rng.normal(0,10,n),
        6.5-load*1.2-wear*2+rng.normal(0,0.12,n),
        8+load*42+wear*18+rng.normal(0,1.0,n),
        24-load*1.8-wear*2.5+rng.normal(0,0.18,n),
        2+load**2*22+wear*6+rng.normal(0,0.35,n),
        40+load*80-wear*15+rng.normal(0,2.0,n),
    ])
    y=(label>0).astype(int)  # anomaly = degrading or fault
    return X,y,label,FEATURES

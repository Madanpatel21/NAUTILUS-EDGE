import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from nautilus_ai import generate
from nautilus_ai.model import psi
import numpy as np
def test_dataset_shapes():
    X,y,raw,f=generate(200,1); assert X.shape==(200,8) and set(raw)<= {0,1,2}
def test_psi_zero_for_same():
    a=np.random.RandomState(0).randn(500); assert psi(a,a)<1e-9
def test_psi_detects_shift():
    r=np.random.RandomState(0); assert psi(r.randn(1000), r.randn(1000)+2)>0.5

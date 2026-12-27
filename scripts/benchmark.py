"""Reproducible benchmarks + coverage snapshot. Writes docs/benchmarks.json with measured numbers."""
import json, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"twin")); sys.path.insert(0,str(ROOT/"gateway")); sys.path.insert(0,str(ROOT/"protocols"))
def bench_gateway(cycles=200):
    from nautilus_gateway import Gateway
    g=Gateway(); t0=time.time()
    for _ in range(cycles): g.poll_once()
    dt=time.time()-t0
    return {"gateway_samples":cycles*4,"seconds":round(dt,3),"samples_per_s":round(cycles*4/dt)}
def bench_c_sim(steps=200000):
    exe=ROOT/"firmware/build/nautilus_sim"
    if not exe.exists(): return {"note":"firmware not built"}
    t0=time.time()
    with open("/tmp/nau_bench.csv","wb") as f: subprocess.run([str(exe),"42",str(steps),"normal"],stdout=f,stderr=subprocess.DEVNULL,check=True)
    dt=time.time()-t0
    return {"c_sim_steps":steps,"seconds":round(dt,3),"steps_per_s":round(steps/dt)}
def coverage():
    try:
        import coverage as _c  # noqa
    except ImportError:
        return {"note":"coverage package not installed; pip install coverage to measure"}
    return {"note":"run: coverage run -m pytest ... && coverage json (see scripts/coverage.sh)"}
if __name__=="__main__":
    out={"gateway":bench_gateway(),"c_sim":bench_c_sim()}
    (ROOT/"docs/benchmarks.json").write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== Firmware =="
cmake -S firmware -B firmware/build -DCMAKE_BUILD_TYPE=Release
cmake --build firmware/build -j4
ctest --test-dir firmware/build --output-on-failure
echo "== Python tests =="
PYTHONPATH=protocols:twin:gateway:ai:backend:security python3 -m pytest protocols/tests twin/tests ai/tests gateway/tests backend/tests security/test_security.py -q
echo "== AI training =="
PYTHONPATH=protocols:twin:gateway:ai python3 ai/scripts/train.py
echo "== Edge exports (C + ONNX parity) =="
bash ai/edge_model/run_all_exports.sh
echo "== Frontend build =="
(cd frontend && npm install --no-audit && npm run build)
echo "Done. Start backend: PYTHONPATH=protocols:twin:gateway:ai:backend uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 8000"
echo "Start frontend: cd frontend && npm run dev"

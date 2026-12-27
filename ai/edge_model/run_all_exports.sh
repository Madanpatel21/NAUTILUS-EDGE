#!/usr/bin/env bash
# Full edge-export pipeline: C header -> C parity/latency -> ONNX parity.
set -euo pipefail
cd "$(dirname "$0")"
python3 export_edge.py
python3 verify_parity.py
python3 export_onnx.py
cat edge_metrics.json

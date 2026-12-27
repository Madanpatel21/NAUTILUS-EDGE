#!/usr/bin/env bash
# Full edge-export pipeline: C header -> C parity/latency -> ONNX parity -> int8/int16 quantize
# -> C quant verification -> TFLite distill+int8 (optional, requires tensorflow-cpu; skipped if absent).
set -euo pipefail
cd "$(dirname "$0")"
python3 export_edge.py
python3 verify_parity.py
python3 export_onnx.py
python3 quantize_edge.py
python3 verify_int8.py
if python3 -c "import tensorflow" >/dev/null 2>&1; then
  python3 export_tflite.py
else
  echo "SKIP export_tflite.py: tensorflow-cpu not installed (optional export-time dependency)"
fi
cat edge_metrics.json

# Edge AI
Dataset: `nautilus_ai/dataset.py` — synthetic generator mirroring the twin physics (load + wear). **Not real machinery data.**
Pipeline: 70/30 holdout → RandomForest anomaly classifier + IsolationForest reference → precision/recall/F1/FPR/confusion in `metrics.json`; PSI drift function included.
Export path (planned, not yet executed): distill to a small model → ONNX → TFLite-Micro/ONNX Runtime Micro with int8 quantization → measure latency/RAM on STM32H7/ESP32-S3 targets. Desktop latency in metrics.json is a Python/sklearn number and must not be quoted as MCU latency.

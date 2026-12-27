# NAUTILUS EDGE — Offline maintenance copilot (Roadmap H1 #7)

A RAG-style advisory copilot that answers maintainer questions from manuals
**plus live twin state**, fully offline (no network I/O anywhere in the
package). It is diagnostic support only — never a control input.

## Pipeline

1. **Guardrails** — imperative machinery-control requests ("increase the fuel
   rack", "shut down the engine", "override the governor") are refused with an
   advisory-only explanation.
2. **Retrieval** — dependency-free BM25 over manual chunks
   (`nautilus_copilot/retrieval.py`). If nothing matches well enough the
   copilot **abstains** instead of fabricating.
3. **Twin grounding** — when a twin state is supplied, abnormal values are
   flagged against the simulator thresholds (TEMP_HIGH > 95 °C, VIB_HIGH >
   7.1 mm/s), active alarms are listed, disconnected-sensor states are warned
   about, and alarm terms augment the retrieval query.
4. **Answer composition** — every factual sentence carries a citation
   `[Manual title § Section]`; the response reports confidence
   (high/medium/low), the backend used, and the advisory disclaimer.

## Backends

- **Extractive (default, always available):** selects the most
  query-relevant sentences from the retrieved chunks. Deterministic, no
  dependencies beyond the standard library.
- **Local quantized LLM (optional):** set `NAUTILUS_COPILOT_MODEL=/path/to/model.gguf`
  and install `llama-cpp-python`. The copilot then prompts the local GGUF
  model constrained to the retrieved excerpts with citation instructions.
  If either piece is missing it transparently falls back to extractive and
  reports `llm_available: false`. No cloud API is ever used.

## Manual corpus

`manuals/*.md` is the shipped **demo corpus**: synthetic simulator-profile
excerpts written for this project (thresholds match the twin; labelled as
such in every file). To use real manuals, drop `.md`/`.txt` files into a
directory and point `NAUTILUS_COPILOT_MANUALS` at it (colon-separated for
multiple directories) — small markdown files need no conversion.

## API

- `GET /api/copilot/status` — corpus size, backend availability, offline flag.
- `POST /api/copilot/ask` — JSON `{"question": "...", "device": "ME-01"}`;
  `device` optionally grounds the answer in that asset's latest twin state.

## Run the demo

```
python3 copilot/scripts/demo_copilot.py
```

## Limits (honest labelling)

- Demo corpus is synthetic; answers are only as good as the manuals provided
  and must be verified against official documentation (stated in every reply).
- Extractive answers quote/select sentences; they do not reason beyond
  retrieval. The optional local-LLM backend improves fluency but is bound to
  the same retrieved context by prompt instruction, not by proof.
- Simulator thresholds (95 °C / 7.1 mm/s) are project values, not OEM limits.

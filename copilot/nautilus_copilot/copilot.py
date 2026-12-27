"""Offline maintenance copilot: RAG over manuals + live twin state.

Pipeline for every question:
1. Guardrail check — imperative machinery-control requests are refused
   (the copilot is advisory-only; see docs/ROADMAP.md non-goals).
2. BM25 retrieval over the manual corpus. Below MIN_SCORE the copilot
   abstains rather than fabricating.
3. Twin grounding — if a twin state is supplied, abnormal values (vs the
   simulator thresholds: TEMP_HIGH > 95 °C, VIB_HIGH > 7.1 mm/s) and active
   alarms are injected as context and their terms augment the query.
4. Answer composition:
   - default `ExtractiveBackend`: selects the most query-relevant sentences
     from the retrieved chunks, each with a citation;
   - optional `LlamaCppBackend`: a LOCAL quantized GGUF model via llama.cpp
     (env NAUTILUS_COPILOT_MODEL). Used only when the package and weights are
     present; the prompt constrains it to the retrieved context. Absent
     either, the copilot reports backend="extractive" with llm_available=False.

Nothing in this module performs network I/O ("offline-first").
"""
from __future__ import annotations
import os, re
from pathlib import Path
from .manuals import load_corpus
from .retrieval import BM25Index, Chunk, split_sentences, tokenize

DISCLAIMER = ("Advisory only — verify against the official vessel manual before acting. "
              "This copilot is not a control input and must never be used to change machinery setpoints.")
REFUSAL = ("I can't help with changing machinery settings or operating equipment directly — "
           "this copilot is advisory-only monitoring/diagnostics support. I can explain likely causes, "
           "checks, and what to monitor or escalate to the responsible engineer.")
MIN_SCORE = 2.0
CONF_HIGH, CONF_MEDIUM = 8.0, 3.5

# twin thresholds (simulator profile, twin/nautilus_twin/model.py)
TEMP_ALARM_C, VIB_ALARM_MM_S = 95.0, 7.1
ALARM_QUERY_TERMS = {
    "TEMP_HIGH": "coolant temperature high cooling fouling",
    "VIB_HIGH": "vibration high bearing wear misalignment",
    "SENSOR_DISCONNECTED": "sensor disconnected implausible readings",
}

CONTROL_INTENT = re.compile(
    r"\b(increase|decrease|raise|lower|set|adjust|override|disable|enable|open|close|"
    r"shut\s*down|start|stop|restart|throttle|regulate)\b"
    r"[^?.!]{0,50}?\b(fuel(?:\s*rack)?|governor|throttle|setpoint|rpm|boost|load|engine|pump|valve|power|speed)\b"
    r"|\bshut\s*down\s+(the\s+)?(engine|motor|pump)\b"
    r"|\boverride\s+(the\s+)?(governor|protection|alarm|interlock)",
    re.IGNORECASE)

def summarize_twin_state(state: dict) -> str:
    """Human-readable grounding block; flags values against twin alarm thresholds."""
    if not state:
        return ""
    parts = [f"Live twin state — {state.get('id', 'asset')}"]
    if state.get("rpm") is not None: parts.append(f"rpm {state['rpm']}")
    if state.get("temperature_c") is not None:
        flag = " (ABOVE the 95 °C TEMP_HIGH threshold)" if state["temperature_c"] > TEMP_ALARM_C else ""
        parts.append(f"coolant {state['temperature_c']} °C{flag}")
    if state.get("vibration_mm_s") is not None:
        flag = " (ABOVE the 7.1 mm/s VIB_HIGH threshold)" if state["vibration_mm_s"] > VIB_ALARM_MM_S else ""
        parts.append(f"vibration {state['vibration_mm_s']} mm/s{flag}")
    if state.get("pressure_bar") is not None: parts.append(f"oil pressure {state['pressure_bar']} bar")
    if state.get("health") is not None: parts.append(f"health {state['health']}")
    alarms = state.get("alarms") or []
    parts.append("active alarms: " + (", ".join(alarms) if alarms else "none"))
    if state.get("online") is False:
        parts.append("WARNING: sensor reports disconnected — values may be frozen/sentinel and must not be trusted for trends")
    return "; ".join(parts) + "."

class ExtractiveBackend:
    name = "extractive (no local LLM loaded)"
    def available(self): return True
    def generate(self, question, hits, twin_context, effective_query=None) -> str:
        qterms = set(tokenize(effective_query or question))
        ranked = []  # (score, order, sentence, citation)
        order = 0
        for chunk, _score, _m in hits:
            for sent in split_sentences(chunk.text):
                stoks = set(tokenize(sent))
                s = len(qterms & stoks)
                if s:
                    ranked.append((s, -order, sent, chunk))
                order += 1
        ranked.sort(key=lambda x: (-x[0], x[1]))
        seen, lines = set(), []
        for _s, _o, sent, chunk in ranked:
            if sent in seen: continue
            seen.add(sent)
            lines.append(f"{sent} [{chunk.citation()}]")
            if len(lines) >= 4: break
        if not lines and hits:  # query terms (e.g. asset id) appear in no sentence: lead with top chunk
            top = hits[0][0]
            lines = [f"{sent} [{top.citation()}]" for sent in split_sentences(top.text)[:2]]
        return " ".join(lines)

class LlamaCppBackend:
    """Local quantized LLM via llama.cpp. Inactive unless both the
    llama-cpp-python package and a GGUF model file are present."""
    name = "llama.cpp (local GGUF)"
    def __init__(self, model_path=None):
        self.model_path = model_path or os.environ.get("NAUTILUS_COPILOT_MODEL", "")
        self._llm = None
    def available(self):
        import importlib.util
        return bool(self.model_path) and Path(self.model_path).is_file() \
            and importlib.util.find_spec("llama_cpp") is not None
    def generate(self, question, hits, twin_context) -> str:
        if self._llm is None:
            from llama_cpp import Llama
            self._llm = Llama(model_path=self.model_path, n_ctx=4096, verbose=False)
        context = "\n\n".join(f"[{i+1}] ({c.citation()}) {c.text}" for i, (c, _s, _m) in enumerate(hits))
        prompt = (
            "You are a maintenance advisory assistant aboard a vessel. Answer ONLY from the manual "
            "excerpts below; cite the excerpt number for every factual claim like [1]. If the excerpts "
            "do not answer the question, say so. Never suggest changing machinery setpoints.\n\n"
            + (f"Live twin state: {twin_context}\n\n" if twin_context else "")
            + f"Manual excerpts:\n{context}\n\nQuestion: {question}\n\nAnswer:")
        out = self._llm.create_completion(prompt, max_tokens=512, temperature=0.1)
        return out["choices"][0]["text"].strip()

class MaintenanceCopilot:
    def __init__(self, chunks=None, llm_backend=None, extractive_backend=None):
        self.chunks = chunks if chunks is not None else load_corpus()
        self.index = BM25Index(self.chunks)
        self.llm_backend = llm_backend or LlamaCppBackend()
        self.extractive_backend = extractive_backend or ExtractiveBackend()

    def status(self) -> dict:
        return {"chunks": len(self.chunks),
                "llm_backend": self.llm_backend.name,
                "llm_available": self.llm_backend.available(),
                "active_backend": self.llm_backend.name if self.llm_backend.available() else self.extractive_backend.name,
                "offline": True, "advisory_only": True}

    def ask(self, question: str, twin_state: dict | None = None) -> dict:
        base = {"question": question, "disclaimer": DISCLAIMER, "offline": True}
        if CONTROL_INTENT.search(question or ""):
            return {**base, "status": "refused", "answer": REFUSAL, "citations": [],
                    "confidence": "n/a", "backend": "guardrail", "twin_context": None}
        twin_context = summarize_twin_state(twin_state) if twin_state else None
        query = question
        if twin_state:
            for a in (twin_state.get("alarms") or []):
                query += " " + ALARM_QUERY_TERMS.get(a, "")
        hits = self.index.search(query, top_k=3)
        weak = (not hits) or hits[0][1] < MIN_SCORE or (hits[0][2] < 2 and hits[0][1] < CONF_MEDIUM)
        if weak:
            return {**base, "status": "abstained",
                    "answer": ("No manual section matches this question closely enough to answer safely "
                               "(offline corpus of %d sections). Try naming the symptom or equipment, "
                               "e.g. 'coolant temperature high', 'vibration bearing wear', "
                               "'DM1 diagnostic trouble codes'." % len(self.chunks)),
                    "citations": [], "confidence": "none",
                    "backend": self.extractive_backend.name, "twin_context": twin_context}
        backend = self.llm_backend if self.llm_backend.available() else self.extractive_backend
        try:
            answer = backend.generate(question, hits, twin_context, effective_query=query) \
                if isinstance(backend, ExtractiveBackend) else backend.generate(question, hits, twin_context)
        except Exception:
            backend = self.extractive_backend
            answer = backend.generate(question, hits, twin_context, effective_query=query)
        top = hits[0][1]
        confidence = "high" if top >= CONF_HIGH else ("medium" if top >= CONF_MEDIUM else "low")
        citations = [{"doc": c.doc_id, "title": c.title, "section": c.section,
                      "score": round(s, 2), "snippet": c.text[:240]} for c, s, _m in hits]
        return {**base, "status": "answered", "answer": answer, "citations": citations,
                "confidence": confidence, "backend": backend.name,
                "llm_available": self.llm_backend.available(), "twin_context": twin_context}

---
name: rag-eval
description: Use this skill when building or modifying LLM prompts, RAG retrieval, or agent pipelines to measure quality, latency, and token cost before shipping.
---

# LLM & RAG Evaluation SOP

1. **Define Golden Cases:** Create at least 10–20 input/expected-output pairs including negative/unanswerable cases.
2. **Check Retrieval First:** Measure whether the expected source chunks appear in top-$k$ retrieval before blaming the generation prompt.
3. **Check Format & Groundedness:** Assert strict schema validity and verify claims come from retrieved context.
4. **Compare Baseline vs Candidate:** Record pass rate, p95 latency, and token cost per run.

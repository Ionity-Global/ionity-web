# IONITY OFFICIAL — ML / Knowledge Distillation Plan (SPLITZ Neuromathway)

**Policy 986 AED · License AED 900 · Proudly South African**

## 1. Architecture: Static Neuro-Symbolic (Neuromathway)
`neuromathway.mjs` (zero-VRAM, deterministic, <1 ms per call):
- **Symbolic core**: SPLITZ 1–9 cyclic reduction, 5-set coordinates (`pos,set.`), stroke weights.
- **Neural-style scoring (weight-free)**: confidence, context-bias prior from a de-identified cookie/session key, glyph-forecast hints (next-glyph adjacency).
- **RAG hook**: `ragRank(query, docs)` ranks chunks by SPLITZ cycle/set similarity — pure cosine over symbolic vectors, runs at edge.
- **Routing**: picks tool (`ionity_segments`/`ionity_encode`/`ionity_decode`/`ionity_cycle`) by cycle value.

## 2. Knowledge Distillation plan (SFT + LoRA/QLoRA)
| Stage | What | Free-tier footprint |
|---|---|---|
| **Data** | De-identified SPLITZ pairs: `text ↔ 5-set coords ↔ Text-Stencil ↔ PUA` + RAG chunks. Stored in a separate namespace (never co-mingled with API logs). | `rag_corpus.json` (~2 KB seed; grows from public spec) |
| **SFT** | Teacher = LLM generating `ionity_segments`/`cycle` explanations; student = small open model fine-tuned with **LoRA** (r=8–16, 4-bit QLoRA) on the SPLITZ dataset. | 1× free Colab T4 or Cloud Run CPU for eval; **local GPU/VM for training** |
| **Distill** | Soft labels from Neuromathway (route + confidence) → small classifier (logistic/decision tree) to mirror routing. | BigQuery (free 1 TiB/mo) for feature joins |
| **Serve** | Neuromathway in Worker (static) + distilled model optional on **Cloud Run** free tier (2M req/mo) behind `/api/neuromathway`. | Cloud Run free |
| **Keep separate** | Raw API logs vs training data vs model artifacts. Logs are hashed + de-identified before any storage; training corpus has no PII. | Firestore (Spark) + Cloud Storage (5 GB) |

## 3. POPIA / GDPR guardrails
- No PII in training data; de-identified by SHA-256 rotating salt (see `SECURITY-POPIA-DPO.md`).
- Humans-in-the-loop for write actions; no automated decisions with legal effect.
- Model card + datasheet recorded in `final/ml/model-card.json`.

## 4. Free-tier stack (quote / FREE only)
- **Cloudflare** Workers/Pages (100k req/day), WAF managed rules, Bot Fight, Analytics (free)
- **Firebase Spark**: Auth (OAuth2), Firestore (1 DB, 1 GiB), Hosting, FCM, Crashlytics, Analytics, Cloud Storage (5 GB)
- **Google Cloud free**: Cloud Run (2M req/mo), BigQuery (1 TiB/mo), Cloud Logging, Artifact Registry
- **GitHub**: private repos (Actions free minutes), GitHub Pages
- **Observability & Security**: Cloudflare Analytics + Logpush (free tier), Google Cloud Monitoring (free), Firebase Crashlytics
- **NO paid resources**. Free tier caps are monitored; alerts at 80%.

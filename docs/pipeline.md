# Pipeline architecture

What runs when, where it lives, and what each step consumes and produces.
For the reasoning behind it, see [`methodology.md`](methodology.md). For status
and owners, see [`tasks.md`](tasks.md). How to deploy and operate what exists
today is in [`services/README.md`](../services/README.md).

Status legend: **live** = in the code and running · **transitional** = live,
to be replaced · **pending** = being developed elsewhere (spec or code coming)
· **planned** = not started.

---

## 1. Overview: what runs when

```mermaid
flowchart TB
  classDef live fill:#d9f2e8,stroke:#10b981,color:#000
  classDef trans fill:#eeeeee,stroke:#888,color:#000,stroke-dasharray:4 3
  classDef pend fill:#fde7c2,stroke:#F4A124,color:#000
  classDef plan fill:#dde8f8,stroke:#3b6fb6,color:#000
  classDef store fill:#f4f4f8,stroke:#666,color:#000

  IN[/"input/&lt;collection&gt;/ · JSON / PDF"/]

  subgraph D["① per document · graphvisor_ingest (RabbitMQ, one at a time)"]
    direction TB
    LOAD["1.1 load · 1.2 OCR (PDF) · 1.3 chunk<br/>live"]:::live
    ABB["1.4 abbreviations · SciSpacy, full text<br/>planned"]:::plan
    L1["1.5 L1 · abstract, claims + evidence,<br/>candidate RQs · pending (colleague)"]:::pend
    CLS["argument classification<br/>transitional"]:::trans
    L2["1.6 L2 · entity mentions vs ontologies,<br/>trigger / mechanism / outcome / disease · pending"]:::pend
    LOAD --> ABB --> L2
    LOAD --> L1 --> CLS --> L2
  end

  subgraph C["② whole collection · graphvisor_finalize (after every document is done)"]
    direction TB
    NORM["2.1 entity normalization · tier 1 Gilda,<br/>tier 2+ models · pending spec"]:::pend
    EG["2.2 entity graph + descriptions<br/>planned"]:::plan
    GRQ["2.3 global research questions<br/>planned"]:::plan
    OLD["2.4 concepts · metadata · citations · map<br/>live (concepts: open question)"]:::live
    M0["concept-batch hypotheses (M0)<br/>transitional, to delete"]:::trans
    NORM --> EG
    GRQ
    OLD --> M0
  end

  subgraph B["③ per research question · graphvisor_backgrounds"]
    BGC["3.1 claim-level survey · LLM<br/>planned"]:::plan
    BGG["3.2 entity glossary · from entity graph<br/>planned"]:::plan
  end

  subgraph G["④ per run · services/moose (manual)"]
    MC["4.1 MOOSE-Chem · inspirations = claims<br/>∉ INCLUDES(bg) · ranking off · planned"]:::plan
    STR["4.2 structure + trace · trigger / mechanism /<br/>outcome / disease → entities → claims · planned"]:::plan
    MC --> STR
  end

  UI["⑤ GraphVisor · Discover by RQ, provenance trail, blind ratings"]:::live

  K[("Neo4j: Document · Chunk · Claim · Evidence · CandidateQuestion<br/>Mention · Entity(CURIE) · ResearchQuestion · Background<br/>GlossaryEntry · GenerationRun · Hypothesis · Evaluation")]:::store

  IN --> LOAD
  L2 --> NORM
  L1 --> GRQ
  EG --> BGG
  GRQ --> BGC
  BGC --> MC
  BGG --> MC
  STR --> UI
  D & C & B & G -. read/write .- K
```

### Run order and data flow

| # | Step | When / trigger | Runs in | Input | Output (stored) | Status |
|---|---|---|---|---|---|---|
| 1.1–1.3 | load, OCR, chunk | message on `graphvisor_ingest` | n8n + worker + IARAG OCR/chunker | `input/<c>/<id>.json\|pdf` | `Document` (text, abstract if the source has one), `Chunk` (title, text) | live |
| 1.4 | abbreviations | after chunking, once per document | worker (SciSpacy) | `Document.text` (full text) | `Abbreviation {short, long, count}` –IN→ Document | planned |
| 1.5 | L1 | after chunking (independent of 1.4) | n8n LLM + worker | chunks (+ abstract) | `Document.abstract` when missing; `Claim` –HAS_EVIDENCE→ `Evidence` –FROM_CHUNK→ Chunk; `CandidateQuestion` –FROM→ Document | pending (colleague) |
| — | argument classification | after L1 | n8n LLM + worker | arguments | `Argument.argument_type` | transitional: kept until L1 says whether claims carry a type |
| 1.6 | L2 | after 1.4 and 1.5 | n8n LLM + worker | each claim, **abbreviations expanded** with the 1.4 map; ontology/terminology lists | `Mention {surface, span, category}` –IN→ Claim | pending (in development) |
| 2.1 | entity normalization | finalize, after every document is done | worker (Gilda, then models) | all `Mention`s (long forms from 1.4) | `Grounding {tier, score, ontology, id}`; `Entity {curie, name, description}` ←REFERS_TO– Mention | pending spec |
| 2.2 | entity graph | after 2.1 | worker | Entities, Claims | Entity–Entity edges (co-mention in a claim / L2 relations), `Entity.description` (ontology definition, else LLM from claims) | planned |
| 2.3 | global research questions | finalize, after every document is done | n8n LLM + worker | all `CandidateQuestion`s | `ResearchQuestion` –DERIVED_FROM→ CandidateQuestion(s) | planned |
| 2.4 | concepts, metadata, citations, map | finalize | n8n LLM + worker | arguments, documents | `Concept`, citations, PCA positions | live |
| — | M0 hypotheses | finalize | n8n LLM + worker | concept batches | `Hypothesis` (old shape) | transitional: delete (tasks.md T1) |
| 3.1 | claim-level survey | `graphvisor_backgrounds` (manual, or chained after ready) | worker + n8n LLM | RQ + candidate claims (vector top-k + claims of its source docs) | `Background {survey}` –FOR→ RQ, –INCLUDES→ Claim | planned |
| 3.2 | glossary | same run | worker (+ optional LLM) | entities in `INCLUDES(bg)` and their neighbourhood in the entity graph | `GlossaryEntry {term, description, curie}` –IN→ Background | planned |
| 4.1 | MOOSE-Chem | `services/moose/generate.sh <c>` | `graphvisor-moose` container → worker API | RQ, survey, glossary; inspiration pool = claims ∉ INCLUDES(bg), ∉ the RQ's source docs | `GenerationRun`; `Hypothesis` (every stage) –INSPIRED_BY→ Claim, –REFINES→ Hypothesis | planned |
| 4.2 | structure + trace | after each hypothesis | worker (+ LLM for slot filling) | hypothesis text, its inspiration claims' mentions | `Hypothesis.{trigger, mechanism, outcome, disease}` –SLOT {role}→ Entity, traced to the claims that mention it | planned |
| 5 | view + rate | user | GraphVisor | API | `Evaluation` | live (to adapt) |

**Rerun rules:** rerunning a step invalidates everything downstream of it. For
example, rerunning 2.1 deletes groundings, the entity graph, glossaries and every
run that used them. Each step deletes its own outputs before it writes, so
retries are safe (as the current steps already do).

### Why the abbreviation step sits at 1.4
- It needs the **whole document**: definitions ("tumor necrosis factor
  (TNF)") usually appear once, early on. Claims from later chunks use only
  "TNF". It can't run per chunk or per claim.
- It must come **before L2 and normalization**, because both work much
  better on long forms (Gilda grounds "tumor necrosis factor" and not a bare
  "TNF").
- It runs **beside L1 rather than before it**. It's deterministic and cheap,
  and it doesn't change L1's input, so the colleague's L1 work isn't affected.
  The stored text stays the original, which keeps the evidence spans valid. The
  expansion is applied only to the text that L2 and normalization receive.

---

## 2. Code map (target)

| Step | Worker package (`services/worker/app/`) | n8n workflow | Prompts (`services/orchestrator/prompts/`) |
|---|---|---|---|
| 1.1–1.3 | `ingest/` (live) | `graphvisor_ingest` | — |
| 1.4 | `abbreviations/` | `graphvisor_ingest` | — |
| 1.5 | `claims/` (save abstract, claims, evidence, candidate questions) | `graphvisor_ingest` | `L1_*` (colleague) |
| 1.6 | `entities/` (save mentions) | `graphvisor_ingest` | `L2_*` |
| 2.1–2.2 | `normalization/`, `entities/graph.py` | `graphvisor_finalize` | model-tier prompts, if any |
| 2.3 | `questions/` | `graphvisor_finalize` | `research_questions.*` |
| 2.4 | `concepts/`, `enrichment/` (live) | `graphvisor_finalize` | `concept_*`, `metadata` |
| 3.x | `backgrounds/` | `graphvisor_backgrounds` (new) | `background_survey.*`, `glossary_description.*` |
| 4.x | `generation/` (export, import, structure) | — (`services/moose/`) | `hypothesis_structure.*` |
| all | `shared/provenance.py` (the `produced_by` + `DERIVED_FROM` helper) | — | — |
| 5 | `api/`, `evaluation/` | — | — |

`services/moose/` holds the MOOSE-Chem runner: a Dockerfile pinned to a commit,
`run.py` (worker export → MOOSE-Chem → worker import), `params.yaml` and
`generate.sh`. Ontology resources are pinned under `services/ontologies/` (a
manifest with versions; large files are downloaded, not committed).

---

## 3. Provenance convention

Every node a step creates carries:

```
produced_by_step     "l1" | "abbreviations" | "l2" | "normalization.gilda" | …
produced_by_version  prompt file hash, or package version (scispacy, gilda, moose commit)
produced_by_model    LLM / model id, or null for deterministic steps
run_uid              the collection run (finalize) or GenerationRun
produced_at          datetime
```

It also gets `DERIVED_FROM` edges to the nodes it was built from (inputs, not
merely context). So for any hypothesis slot, the trail is:

```
Hypothesis –SLOT{role}→ Entity ←REFERS_TO– Mention –IN→ Claim (inspiration)
  –HAS_EVIDENCE→ Evidence –FROM_CHUNK→ Chunk ←HAS_CHUNK– Document
```

`shared/provenance.py` writes these, so that no step formats them by hand. The
API serves the trail, and GraphVisor shows it in Discover → Explore.

---

## 4. Module contract (definition of ready)

A module isn't built until it has all five of these. That's the "test set up
and prompts" gap.

1. **Input / output contract:** the JSON in and out of its worker endpoint(s),
   and the nodes and edges it writes (the tables above).
2. **Prompt(s):** if it calls an LLM, in `prompts/`, with JSON-only answers and
   a parser that returns `invalid` for retries (as `save_concepts` does).
3. **Fixtures:** a small hand-checked set under
   `services/worker/tests/fixtures/<module>/` (2–3 documents from the `smoke`
   collection, plus expected outputs).
4. **Tests:** unit tests (parsing, validation, idempotent rerun) and a Neo4j
   integration test on `smoke` (as `test_concepts_flow.py` does).
5. **Evaluation:** a metric and a small gold set where quality matters
   (abbreviations: precision/recall on annotated pairs; normalization:
   accuracy per tier; RQs and surveys: human rating in GraphVisor).

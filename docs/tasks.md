# Tasks

Work toward the pipeline in [`pipeline.md`](pipeline.md). Step numbers (1.4,
2.1, …) refer to its tables. "Ready" means the module has its contract, prompts,
fixtures, tests and evaluation ([`pipeline.md` §4](pipeline.md#4-module-contract-definition-of-ready)).

Owners: **AS** = you · **COL** = colleague (L1) · **—** = unassigned.

## Done (branch `restructure/pipeline-v2`)

- [x] Removed **topic generation**: worker `enrichment/topics.py`, the
      `topic_label` prompt, the 7 topic nodes in `graphvisor_finalize`, the
      `Topic` constraint and index, the `/api/…/topics` endpoint, the
      dashboard query, the GraphVisor "by Topic" view (`TopicsView`,
      `topics.ts`), `DocNode.topic_id`, and the legacy
      `preprocessing/cluster_topics.py`.
- [x] Removed the **abstraction module**: worker `ingest/save_abstract.py`
      (`POST /documents/abstract`), the 4 nodes in `graphvisor_ingest`, the
      abstraction check in `graphvisor_diagnose`, and the dashboard stage.
      A document with no abstract keeps none until L1 writes one.
- [x] Stage codes kept stable (2 = abstraction, 7 = topics are retired, not
      reused), so older Loki data still maps correctly.
- [x] Docs: `methodology.md`, `pipeline.md`, this file; root and services
      READMEs updated.

**Before merging:** run the Neo4j integration tests
(`NEO4J_URI=bolt://localhost:7688 … pytest`), run `sync-to-n8n.sh` and
`sync-to-grafana.sh`, then ingest `smoke` end to end. Existing collections
still have `Topic` nodes; they're harmless, but a fresh start of the collection
clears them.

## T1 · Remove the M0 hypothesis generator — —
Independent; can go next.
- [ ] Delete `prompts/hypothesis_generation.*` (this also discards the
      uncommitted 0.7-threshold edit), `worker/app/hypotheses/`,
      `tests/test_hypotheses.py`, `tests/fixtures/old_hypotheses/`.
- [ ] `graphvisor_finalize`: delete the 10 hypothesis nodes; rewire
      `Grounding → Ready`.
- [ ] `events.py`: retire stage 8 `hypotheses`; dashboard mapping.
- [ ] `test_render.py` prompt list; `services/README.md` Phase 4.
- [ ] Keep: the `Hypothesis` constraint, ratings, and Discover (it shows an
      empty state until T9).

## T2 · Provenance helper — —
Blocks every new module.
- [ ] `shared/provenance.py`: `stamp(props, step, version, model, run_uid)`
      and `derived_from(tx, node_uid, input_uids)`. Unit tests.
- [ ] Prompt hashing for `produced_by_version` (in `render.py`, exposed to n8n).

## T3 · Abbreviations (1.4) — AS
- [ ] Decide where it runs: inside the worker image (scispacy pins spaCy;
      check for conflicts with the current requirements) or as a small
      sidecar container.
- [ ] `worker/app/abbreviations/`: `POST /documents/abbreviations`, which
      reads `Document.text`, runs `AbbreviationDetector` (model
      `en_core_sci_sm`), and writes `Abbreviation` nodes. Also `expand(text,
      abbreviations)`.
- [ ] `graphvisor_ingest`: call it after `Save chunks`.
- [ ] Fixtures: 3 `sci_corpus` documents with hand-annotated pairs; P/R test.
- [ ] Stage code + dashboard row.

## T4 · L1 integration (1.5) — COL, then AS
Blocked on the colleague's spec.
- [ ] Agree on L1's output JSON: abstract, claims, evidence (chunk index +
      span), candidate questions.
- [ ] Decide **Claim vs Argument**: a new label (GraphVisor migrates), or
      `Argument` gains claim/evidence fields.
- [ ] Decide whether argument classification stays.
- [ ] `worker/app/claims/` save endpoint(s); replaces `save_L1_arguments.py`.
- [ ] Prompts `L1_*` from the colleague; fixtures + tests per §4.

## T5 · L2 integration (1.6) — AS
Blocked on T3 and T4.
- [ ] Ontology/terminology manifest (`services/ontologies/`, pinned
      versions).
- [ ] Category definitions: trigger, mechanism, outcome, disease.
- [ ] L2 input = claim with abbreviations expanded; output = mentions with
      spans and categories.
- [ ] `worker/app/entities/` save endpoint; replaces `save_L2_entities.py`
      (and decide what happens to the current Entity→Entity relations used by
      Explore).
- [ ] Prompts, fixtures, tests.

## T6 · Entity normalization (2.1–2.2) — AS
Blocked on T5 and the tiered spec.
- [ ] `worker/app/normalization/`: tier 1 Gilda (grounding against the
      manifest's ontologies, long forms from T3), tier 2+ per the spec. Store
      tier, score and CURIE.
- [ ] Entity graph + descriptions (ontology definition, else LLM from claims).
- [ ] `graphvisor_finalize`: run first, before concepts.
- [ ] Gold set + accuracy per tier.

## T7 · Global research questions (2.3) — —
Blocked on T4.
- [ ] `worker/app/questions/`: candidate questions in, research questions
      out (merged), each with `DERIVED_FROM` its candidates.
- [ ] Prompt `research_questions.*`; decide batching for large corpora
      (cluster the candidates first, then one call per cluster).
- [ ] Finalize nodes; rating in GraphVisor (T10).

## T8 · Background surveys (3.1–3.2) — —
Blocked on T6 and T7.
- [ ] `worker/app/backgrounds/`: claim candidates per RQ, then the survey
      (LLM, cites claim ids → `INCLUDES`), then a glossary from the entity
      graph.
- [ ] New `graphvisor_backgrounds` workflow; add it to `sync-to-n8n.sh`,
      `workflows.sh` and `diagnose.sh`.
- [ ] Prompts `background_survey.*`, `glossary_description.*`; fixtures,
      tests.

## T9 · MOOSE-Chem + structuring (4.x) — —
Blocked on T8.
- [ ] `services/moose/`: Dockerfile pinned to a commit; override MOOSE-Chem's
      default `base_url` (it points at a third-party proxy) with
      `ollama_high:11434/v1`.
- [ ] `worker/app/generation/`: export (RQ, survey, glossary, claim pool ∉
      INCLUDES, ∉ source documents), import (every stage, `INSPIRED_BY`,
      `REFINES`).
- [ ] Specify the rest of the MOOSE-Chem setup (parameters, budget per RQ,
      pool cap, papers baseline yes/no).
- [ ] Structuring: trigger / mechanism / outcome / disease slots → entities →
      claims.

## T10 · GraphVisor + API — —
Follows each of T4–T9.
- [ ] API: research questions, backgrounds, runs, hypotheses (flat, with
      slots and inspirations), provenance trail.
- [ ] Discover grouped by RQ; slot chips; inspiration claims → Explore.
- [ ] Ratings: hypotheses by RQ and run; optional RQ and background ratings.
- [ ] Explore on claims and normalized entities (after T4 and T6).

## Housekeeping — —
- [ ] `preprocessing/` is the pre-worker static-JSON pipeline. Delete it, or
      move it to `legacy/`.
- [ ] `input/README.md`: the abstract row (done); revisit after L1.
- [ ] Concepts phase: keep, or replace with the entity graph (decide after T6).

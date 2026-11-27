# Methodology

How GraphVisor turns a corpus into hypotheses, and what is held fixed so that
results can be compared. Module map, run order and contracts:
[`docs/pipeline.md`](pipeline.md). Work status: [`docs/tasks.md`](tasks.md).

*Status (2026-11-04): agreed direction. Most modules aren't built yet; L1 and
L2 are being developed separately (see §7).*

## 1. Knowledge base

The knowledge base **K** is one ingested collection (e.g. `sci_corpus`). K is
frozen before any corpus-level step (§3 onward) runs, and every later step reads
the same K.

## 2. Per-document extraction

For each document, in order:

1. **Load, OCR and chunking.** The text is rebuilt as markdown (OCR for PDFs)
   and split into chunks that keep their section titles. *(existing)*
2. **Abbreviation normalization** (SciSpacy `AbbreviationDetector`,
   Schwartz–Hearst), run **once per document over its full text**. An
   abbreviation is usually defined once, early in the paper, and then used
   alone in later sections, so detecting it per chunk or per claim would miss
   most of them. The result is a per-document map, short form → long form.
   It doesn't rewrite the stored text. It's applied to the inputs of L2 and
   entity normalization.
3. **L1: claims.** An LLM produces, per document:
   - the **abstract**, when the source has none (this replaces the old
     abstraction service),
   - **claims with their evidence** (the evidence points back to its chunk),
   - **candidate research questions**.
4. **L2: entities.** For each claim (with abbreviations expanded), entities
   are extracted against fixed terminologies/ontologies. Every entity
   mention is typed with one of four categories: **trigger, mechanism,
   outcome, disease**.

## 3. Corpus-level steps (after every document is indexed)

5. **Entity normalization, in tiers.** Mentions are grounded to ontology
   identifiers: first **Gilda** against the fixed ontologies, then model-based
   tiers for whatever Gilda can't resolve. Each grounding stores its tier, its
   score and the ontology id. *(Full specification pending.)* The result is
   the **entity graph**: normalized entities, their descriptions, and the
   claims that mention them.
6. **Global research questions.** One generator reads the candidate
   questions of all documents and produces the collection's research
   questions (merged and deduplicated). Each one keeps links to the candidate
   questions and documents it came from.

## 4. Background surveys

For each research question, the background is built at two levels:

- **Claim level:** a survey written from the claims relevant to the
  question. It cites the claims it uses, and that set is stored as
  `INCLUDES(bg)`.
- **Glossary level:** a glossary of the entities involved, with their
  descriptions, taken from the entity graph (ontology definitions where
  normalization found one).

## 5. Hypothesis generation (MOOSE-Chem)

MOOSE-Chem (Yang et al., `ZonglinY/MOOSE-Chem`) receives the research question,
the background (both levels) and a pool of **inspirations made of claims**. It
screens the pool for inspirations, then composes hypotheses: mutate → refine
with feedback → recombine. Its final ranking stage is not used to select or
filter anything. The rest of the MOOSE-Chem configuration is still to be
specified (§7).

Each hypothesis is **structured as trigger / mechanism / outcome / disease**.
Every slot is linked to a normalized entity, and through it to the
inspiration claims that mention that entity. That makes each part of a
hypothesis traceable to concrete claims, their evidence and their documents.

### Default rules (until specified otherwise)
- The inspiration pool excludes `INCLUDES(bg)`. An inspiration has to be
  knowledge that isn't already in the background (MOOSE-Chem's premise).
- The pool also excludes claims from the documents the research question was
  derived from, so a generator can't just restate the source.

## 6. Provenance and what is held fixed

Every generated node (abstract, claim, candidate question, research question,
mention, grounding, survey, glossary entry, hypothesis) records:
- **what produced it:** step, model, prompt or code version, run id,
- **what it came from:** `DERIVED_FROM` edges to its inputs, down to chunk and
  document.

Within a comparison, these stay fixed and recorded: K, the ontologies and
their versions, the LLM (default gemma4:31b on `ollama_high`), the MOOSE-Chem
commit and parameters, and the number of hypotheses per research question.
Intermediate hypotheses (each mutate / refine / recombine stage) are kept,
not only the final ones.

Evaluation uses GraphVisor's blind ratings: a verdict, optional scores and a
comment, recorded per hypothesis with its research question and run.
Evaluators can also rate research questions and backgrounds, so a weak input
can be told apart from a weak generator.

## 7. Pending and open

**Pending (being developed separately):**
- **L1:** abstract, claims + evidence, candidate questions (a colleague).
- **L2:** entity extraction against the ontologies (in development).
- **Entity normalization:** the tiered spec is coming after testing.
- **MOOSE-Chem setup:** anything beyond "inspirations = claims".

**Open questions:**
- Whether a **papers-as-inspirations** setup (the original MOOSE-Chem
  configuration) stays as a baseline.
- Whether **claims replace the current `Argument` nodes** (and the argument
  type classification), or sit alongside them.
- Whether the current **concepts** phase stays, now that the entity graph
  carries the structure.
- Leakage once questions are **global**: which documents to exclude from the
  pool for a question merged from several papers.
- Which **ontologies**, and the exact definitions of the four categories.

# GraphVisor

An argument-centric pipeline and explorer for scientific literature. A
collection of papers is ingested into a Neo4j knowledge graph (claims, evidence,
entities, concepts), and research questions, background surveys and hypotheses
are generated from it. Everything is explored and rated in the GraphVisor web
app, with every hypothesis traceable back to claims, evidence and documents.

- **Method** (what is generated and how it's compared): [`docs/methodology.md`](docs/methodology.md)
- **Pipeline** (what runs when, inputs and outputs, code map): [`docs/pipeline.md`](docs/pipeline.md)
- **Tasks** (status, owners, what's next): [`docs/tasks.md`](docs/tasks.md)
- **Operating the services** (deploy, run a collection, diagnose, monitor): [`services/README.md`](services/README.md)

## Pipeline at a glance

```
per document     load → OCR → chunk → abbreviations ─┐
                                   └→ L1: abstract, claims + evidence, candidate RQs → L2: entities
whole collection entity normalization (Gilda → models) → entity graph · global research questions
per RQ           background survey (claims) + glossary (entity graph)
per run          MOOSE-Chem (inspirations = claims) → hypotheses as trigger / mechanism / outcome / disease
```

Load, OCR and chunking, concepts, citations and the map are live. L1 and L2
are being developed; the rest is planned. See `docs/pipeline.md` for each
step's status.

## Repository layout

```text
.
├── src/                    GraphVisor frontend (React + D3, Vite)
│   ├── views/              Corpus (map, timeline), Explore graph, Detail, Discover
│   ├── graph/              graph simulation modules
│   ├── evaluation/         rating UI
│   ├── auth/               login, admin panel
│   └── data/               API client (collections come from the worker)
├── tests/                  frontend tests (vitest)
├── services/               ingestion and generation services (see services/README.md)
│   ├── worker/             FastAPI: one endpoint per non-LLM step + GraphVisor's read API
│   ├── orchestrator/       n8n workflows and LLM prompts
│   ├── graphdb/            Neo4j container and schema
│   ├── messaging/          RabbitMQ queues
│   └── observability/      Grafana dashboard
├── input/                  collections to ingest, one folder each (see input/README.md)
├── docs/                   methodology, pipeline, tasks, Neo4j schema
└── preprocessing/          legacy static-JSON pipeline (superseded by services/worker)
```

## Development

```bash
npm install
npm run dev          # Vite; proxies /graphvisor/api to the worker on localhost:8090
npm test             # vitest
npx tsc --noEmit     # typecheck
```

Worker tests are run from `services/worker` (see `services/README.md` → Tests).

## Confidentiality

Input documents may contain confidential or restricted scientific information.
Users of this repository must ensure that all processing complies with the
corresponding confidentiality agreements and institutional policies.

## Acknowledgements

Developed by the Ontology Engineering Group and AI.nnovation Center at
Universidad Politécnica de Madrid, as part of a scientific and technical support
activity for the Ruđer Bošković Institute.

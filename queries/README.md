# Queries

Competency questions as SPARQL.

| Files | Graph |
| --- | --- |
| `cq01`–`cq08`, `cq10` | the KG of the paper, `profile_kg/release/airisp-kg.nt.gz` |
| `catalogue/cq09` | the catalogue graph, `build/airisp-core-kg.ttl`: the KG of the paper has no links between catalogues |
| `paper/` | the use case of the paper: the KG with the workflow description, the pattern shapes and their validation report |

Rows on the KG of the paper, without inference:

| Query | Rows |
| --- | --- |
| `cq01_pattern_risks.rq` | 100 (limit) |
| `cq02_risk_coverage.rq` | 1,593 |
| `cq03_risk_location.rq` | 985 |
| `cq04_required_context.rq` | 217 |
| `cq05_pattern_architecture.rq` | 70 |
| `cq06_affected_stakeholders.rq` | 687 |
| `cq07_workflow_context.rq` | 2,497 |
| `cq08_domain_risks.rq` | 41 |
| `cq10_risk_hub.rq` | 80 |

A store with RDFS inference also returns the superclasses of components and contexts, so `cq03` and `cq04` give more rows there.

`python -m scripts.run validate` runs `catalogue/` only. Expected row counts can go in `expected.json`.

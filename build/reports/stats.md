# AIRISP-KG: statistics

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.
Merged graph: `build/airisp-core-kg.ttl`, 70211 triples.

## Individuals per class (asserted `rdf:type`)

Authored = in `airisp:` (ontology file); pipeline = minted from `base_iri` (imported); blank = blank nodes (e.g. architectural contexts written inline).

| Class | Authored | Pipeline | Blank | Total |
|---|---|---|---|---|
| `airisp:AISystem` | 0 | 1082 | 0 | 1082 |
| `airisp:AIWorkflow` | 0 | 1082 | 0 | 1082 |
| `airisp:Agent` | 0 | 825 | 0 | 825 |
| `airisp:AnonymisedData` | 0 | 0 | 0 | 0 |
| `airisp:ApplicationContext` | 0 | 0 | 0 | 0 |
| `airisp:ArchitecturalContext` | 0 | 1181 | 0 | 1181 |
| `airisp:AutonomyLevel` | 7 | 0 | 0 | 7 |
| `airisp:Capability` | 0 | 0 | 0 | 0 |
| `airisp:Context` | 0 | 0 | 0 | 0 |
| `airisp:Data` | 0 | 11 | 0 | 11 |
| `airisp:DeploymentEnvironment` | 4 | 0 | 0 | 4 |
| `airisp:Domain` | 21 | 0 | 0 | 21 |
| `airisp:Element` | 0 | 0 | 0 | 0 |
| `airisp:Engineer` | 0 | 0 | 0 | 0 |
| `airisp:Generate` | 0 | 0 | 0 | 0 |
| `airisp:Infer` | 0 | 1222 | 0 | 1222 |
| `airisp:LLM` | 0 | 538 | 0 | 538 |
| `airisp:LifecycleStage` | 6 | 0 | 0 | 6 |
| `airisp:Mitigation` | 0 | 11 | 0 | 11 |
| `airisp:Model` | 0 | 284 | 0 | 284 |
| `airisp:NeuralNetwork` | 0 | 310 | 0 | 310 |
| `airisp:NonPersonalData` | 0 | 40 | 0 | 40 |
| `airisp:OrganisationalMitigation` | 0 | 718 | 0 | 718 |
| `airisp:PersonalData` | 0 | 434 | 0 | 434 |
| `airisp:Process` | 0 | 145 | 0 | 145 |
| `airisp:PseudonymisedData` | 0 | 0 | 0 | 0 |
| `airisp:RegulatoryContext` | 2 | 0 | 0 | 2 |
| `airisp:Risk` | 0 | 133 | 0 | 133 |
| `airisp:RiskPattern` | 0 | 99 | 0 | 99 |
| `airisp:SemanticModel` | 0 | 3 | 0 | 3 |
| `airisp:SensitivePersonalData` | 0 | 55 | 0 | 55 |
| `airisp:SpecialCategoryPersonalData` | 0 | 165 | 0 | 165 |
| `airisp:Stakeholder` | 15 | 0 | 0 | 15 |
| `airisp:StatisticalModel` | 0 | 52 | 0 | 52 |
| `airisp:Task` | 35 | 0 | 0 | 35 |
| `airisp:TechnicalMitigation` | 0 | 102 | 0 | 102 |
| `airisp:Train` | 0 | 7 | 0 | 7 |
| `airisp:Transform` | 0 | 133 | 0 | 133 |

## Imported risks per catalogue

| Catalogue | Risks | With description | Excluded | Licence |
|---|---|---|---|---|
| IBM AI Risk Atlas | 99 | 99 | 0 | Apache-2.0 |
| MIT AI Risk Repository (Domain Taxonomy) | 24 | 24 | 9 | CC BY 4.0 |
| OWASP Top 10 for LLM Applications 2025 | 10 | 10 | 0 | CC BY-SA 4.0 |
| **Total** | 133 | 133 | 9 |  |

## Crosswalks between imported risks

| Predicate | Links |
|---|---|
| `skos:broadMatch` | 23 |
| `skos:exactMatch` | 1 |
| `skos:narrowMatch` | 7 |
| `skos:relatedMatch` | 77 |
| **Total** | 108 |

| Nexus mapping file | Rows | Kept | Dropped (reason: count) |
|---|---|---|---|
| ibm2ibm.tsv | 16 | 16 | — |
| ibm2owasp.tsv | 73 | 31 | duplicate row: 1, object sssom:NoTermFound: 15, predicate_modifier Not (negated mapping): 26 |
| mit-ai-risk-repository_ibm-risk-atlas.tsv | 252 | 61 | causal_facet: 189, duplicate row: 2 |

## Mitigations

| Type rule result (MIT top category) | Controls |
|---|---|
| `airisp:Mitigation` | 11 |
| `airisp:OrganisationalMitigation` | 718 |
| `airisp:TechnicalMitigation` | 102 |
| **Total MIT controls** | 831 |

Mitigation→risk links (`airisp:mitigates`):

- curated and reviewed by the authors: 156 (ibm: 90, owasp: 66), covering 37 risks and 52 controls
- proposed by the LLM (`profile_kg/llm_mitigation/`): 0 (LLM run not done yet)
- LLM proposals accepted by review: 0
- `airisp:mitigates` triples in the graph: 156 (0 authored in the ontology file, 156 on imported controls)

## Risk patterns

- `airisp:RiskPattern` individuals: 99
- risks indicated by a pattern: 36
- detections in the last validation run: 20073 (`build/reports/pattern_detections.csv`)

## Validation

**PASS** — 0 errors, 0 warnings. (details: `build/reports/validation.md`).

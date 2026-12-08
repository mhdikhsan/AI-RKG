# AIRiMO-KG: statistics

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.
Merged graph: `build/airkg-core-kg.ttl`, 22762 triples.

## Individuals per class (asserted `rdf:type`)

Authored = in `ak:` (ontology file); pipeline = minted from `base_iri` (imported); blank = blank nodes (e.g. architectural contexts written inline).

| Class | Authored | Pipeline | Blank | Total |
|---|---|---|---|---|
| `ak:AISystem` | 0 | 198 | 0 | 198 |
| `ak:AIWorkflow` | 0 | 198 | 0 | 198 |
| `ak:Agent` | 0 | 128 | 0 | 128 |
| `ak:AnonymisedData` | 0 | 0 | 0 | 0 |
| `ak:ApplicationContext` | 0 | 0 | 0 | 0 |
| `ak:ArchitecturalContext` | 0 | 238 | 0 | 238 |
| `ak:AutonomyLevel` | 11 | 0 | 0 | 11 |
| `ak:Context` | 0 | 0 | 0 | 0 |
| `ak:Data` | 0 | 59 | 0 | 59 |
| `ak:DeploymentEnvironment` | 8 | 0 | 0 | 8 |
| `ak:Domain` | 29 | 0 | 0 | 29 |
| `ak:Element` | 0 | 0 | 0 | 0 |
| `ak:Engineer` | 0 | 0 | 0 | 0 |
| `ak:Generate` | 0 | 0 | 0 | 0 |
| `ak:Infer` | 0 | 11 | 0 | 11 |
| `ak:LLM` | 0 | 81 | 0 | 81 |
| `ak:LifecycleStage` | 6 | 0 | 0 | 6 |
| `ak:Mitigation` | 0 | 11 | 0 | 11 |
| `ak:Model` | 0 | 27 | 0 | 27 |
| `ak:NeuralNetwork` | 0 | 34 | 0 | 34 |
| `ak:NonPersonalData` | 0 | 3 | 0 | 3 |
| `ak:OrganisationalMitigation` | 0 | 718 | 0 | 718 |
| `ak:PersonalData` | 0 | 78 | 0 | 78 |
| `ak:Process` | 0 | 22 | 0 | 22 |
| `ak:PseudonymisedData` | 0 | 0 | 0 | 0 |
| `ak:RegulatoryContext` | 2 | 0 | 0 | 2 |
| `ak:Risk` | 0 | 133 | 0 | 133 |
| `ak:RiskMotif` | 0 | 40 | 0 | 40 |
| `ak:SemanticModel` | 0 | 0 | 0 | 0 |
| `ak:SensitivePersonalData` | 0 | 16 | 0 | 16 |
| `ak:SpecialCategoryPersonalData` | 0 | 60 | 0 | 60 |
| `ak:Stakeholder` | 15 | 0 | 0 | 15 |
| `ak:StatisticalModel` | 0 | 12 | 0 | 12 |
| `ak:Task` | 29 | 0 | 0 | 29 |
| `ak:TechnicalMitigation` | 0 | 102 | 0 | 102 |
| `ak:Train` | 0 | 10 | 0 | 10 |
| `ak:Transform` | 0 | 9 | 0 | 9 |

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
| `ak:Mitigation` | 11 |
| `ak:OrganisationalMitigation` | 718 |
| `ak:TechnicalMitigation` | 102 |
| **Total MIT controls** | 831 |

Mitigation→risk links (`ak:mitigates`):

- curated and reviewed by the authors: 156 (ibm: 90, owasp: 66), covering 37 risks and 52 controls
- proposed by the LLM (`extractor/llm_mitigation/`): 0 (LLM run not done yet)
- LLM proposals accepted by review: 0
- `ak:mitigates` triples in the graph: 156 (0 authored in the ontology file, 156 on imported controls)

## Risk motifs

- `ak:RiskMotif` individuals: 40
- risks indicated by a motif: 23
- detections in the last validation run: 1139 (`build/reports/motif_detections.csv`)

## Validation

**PASS** — 0 errors, 0 warnings. (details: `build/reports/validation.md`).

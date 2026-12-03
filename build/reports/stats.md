# AI-RKG core knowledge graph: statistics

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.
Merged graph: `build/airkg-core-kg.ttl`, 10943 triples.

## Individuals per class (asserted `rdf:type`)

Authored = in `ak:` (ontology file); pipeline = minted from `base_iri` (imported); blank = blank nodes (e.g. architectural contexts written inline).

| Class | Authored | Pipeline | Blank | Total |
|---|---|---|---|---|
| `ak:AISystem` | 0 | 0 | 0 | 0 |
| `ak:AIWorkflow` | 0 | 0 | 0 | 0 |
| `ak:Agent` | 0 | 0 | 0 | 0 |
| `ak:AnonymisedData` | 0 | 0 | 0 | 0 |
| `ak:ApplicationContext` | 0 | 0 | 0 | 0 |
| `ak:ArchitecturalContext` | 3 | 0 | 0 | 3 |
| `ak:AutonomyLevel` | 7 | 0 | 0 | 7 |
| `ak:Context` | 0 | 0 | 0 | 0 |
| `ak:Data` | 4 | 0 | 0 | 4 |
| `ak:DeploymentEnvironment` | 6 | 0 | 0 | 6 |
| `ak:Domain` | 35 | 0 | 0 | 35 |
| `ak:Element` | 0 | 0 | 0 | 0 |
| `ak:Engineer` | 0 | 0 | 0 | 0 |
| `ak:Generate` | 0 | 0 | 0 | 0 |
| `ak:Infer` | 3 | 0 | 0 | 3 |
| `ak:LLM` | 3 | 0 | 0 | 3 |
| `ak:LifecycleStage` | 6 | 0 | 0 | 6 |
| `ak:Mitigation` | 0 | 11 | 0 | 11 |
| `ak:Model` | 0 | 0 | 0 | 0 |
| `ak:NeuralNetwork` | 0 | 0 | 0 | 0 |
| `ak:NonPersonalData` | 0 | 0 | 0 | 0 |
| `ak:OrganisationalMitigation` | 1 | 718 | 0 | 719 |
| `ak:PersonalData` | 1 | 0 | 0 | 1 |
| `ak:Process` | 0 | 0 | 0 | 0 |
| `ak:PseudonymisedData` | 0 | 0 | 0 | 0 |
| `ak:RegulatoryContext` | 2 | 0 | 0 | 2 |
| `ak:Risk` | 3 | 133 | 0 | 136 |
| `ak:RiskMotif` | 3 | 0 | 0 | 3 |
| `ak:SemanticModel` | 0 | 0 | 0 | 0 |
| `ak:SensitivePersonalData` | 0 | 0 | 0 | 0 |
| `ak:SpecialCategoryPersonalData` | 0 | 0 | 0 | 0 |
| `ak:Stakeholder` | 13 | 0 | 0 | 13 |
| `ak:StatisticalModel` | 0 | 0 | 0 | 0 |
| `ak:Task` | 30 | 0 | 0 | 30 |
| `ak:TechnicalMitigation` | 1 | 102 | 0 | 103 |
| `ak:Train` | 0 | 0 | 0 | 0 |
| `ak:Transform` | 0 | 0 | 0 | 0 |

## Imported risks per catalogue

| Catalogue | Risks | With description | Excluded | Licence |
|---|---|---|---|---|
| IBM AI Risk Atlas | 99 | 99 | 0 | Apache-2.0 |
| MIT AI Risk Repository (Domain Taxonomy) | 24 | 24 | 9 | CC BY 4.0 |
| OWASP Top 10 for LLM Applications 2025 | 10 | 0 | 0 | CC BY-SA 4.0 |
| **Total** | 133 | 123 | 9 |  |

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
- `ak:mitigates` triples in the graph: 158 (2 authored in the ontology file, 156 on imported controls)

## Risk motifs

- `ak:RiskMotif` individuals: 3
- risks indicated by a motif: 3
- detections in the last validation run: 5 (`build/reports/motif_detections.csv`)

## Validation

**PASS** — 0 errors, 1 warnings. (details: `build/reports/validation.md`).

# Documentation

| Page | Content |
| --- | --- |
| [Data model](data-model.md) | terms: risk pattern, context, element, case |
| [Using the graph](using-the-graph.md) | load, query, check a system |
| [Risk patterns](risk-patterns.md) | how patterns are made and how to read their numbers |
| [Pipeline](pipeline.md) | rebuild the catalog graph and the website |
| [KG construction](../profile_kg/docs/kg_construction.md) | from incident reports to AIRISP-KG, step by step |
| [Pattern to SHACL](../profile_kg/docs/system_to_shacl.md) | the mapping rules |
| [Website and identifiers](website-and-identifiers.md) | build and serve the website |

## The two graphs

| Graph | File | Content |
| --- | --- | --- |
| AIRISP-KG | `profile_kg/release/airisp-kg.nt.gz` | ontology, incident cases, risk patterns, reported risks |
| Catalog graph | `build/airisp-core-kg.ttl` | all risks of the three catalogs, links between them, mitigations |

The system descriptions in AIRISP-KG were extracted from incident reports by a language model. Treat them as evidence for a pattern, not as verified architectures.

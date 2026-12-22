# AIRISP-KG documentation

AIRISP-KG is a knowledge graph about how risks arise in AI systems. It links the risks listed in three public catalogues to **risk patterns**: recurring arrangements of system components and usage contexts in which a risk has actually been reported.

A catalogue tells you that "hallucination" or "jailbreaking" is a risk. AIRISP-KG adds where in a system the risk appears, in which context, and which reported incidents show it.

## What is in the graph

| Content | Amount | Where it comes from |
| --- | --- | --- |
| Catalogue risks | 133 | IBM AI Risk Atlas (99), MIT AI Risk Repository (24), OWASP Top 10 for LLM Applications 2025 (10) |
| Links between catalogue risks | 108 | Mapping sets of IBM AI Atlas Nexus |
| Risk patterns | 12,064 | Pairs of a pattern and a risk, found in the incident descriptions |
| Incident cases behind the patterns | 2,497 | Described from reports of the AI Incident Database and the AI Vulnerability Database |
| Mitigation controls | 831 | MIT AI Risk Mitigation Taxonomy |

The patterns and cases are in the KG of the paper (471,027 triples). The links between catalogue risks and the mitigation controls are in the catalogue graph (11,051 triples).

The AI systems are descriptions that a language model extracted from incident reports. They are evidence for a pattern, not verified architectures.

## Where to start

| You want to | Read |
| --- | --- |
| Understand the terms (risk, pattern, context, element) | [The data model](data-model.md) |
| Query the graph or check your own system for risks | [Using the graph](using-the-graph.md) |
| Rebuild the graph from its sources | [The pipeline](pipeline.md) |
| See how the risk patterns were derived | [How risk patterns are made](risk-patterns.md) |
| Put the website online | [Website and identifiers](website-and-identifiers.md) |

## Files you will most likely need

| File | Content |
| --- | --- |
| `ontology/new_design/airisp.ttl` | The ontology: classes and properties |
| `ontology/new_design/contexts.ttl` | Context values (tasks, domains, and so on) and terms reused from other vocabularies |
| `ontology/new_design/shapes.ttl` | SHACL shapes: validation rules and the rule that detects patterns in a system |
| `profile_kg/release/airisp-kg.nt.gz` | The knowledge graph of the paper: cases, risk patterns, risks |
| `build/airisp-core-kg.ttl` | The catalogue graph: risks, links between them, mitigations (also as `.nt`) |
| `build/risk-patterns.ttl`, `build/risk-pattern-shapes.ttl` | The risk patterns and one SHACL shape for each, as shown on the website |
| `build/dataset.ttl` | Description of the parts of the catalogue graph, with their licences |
| `queries/` | Ten example questions as SPARQL |

Licences of the parts are listed in [LICENSES.md](../LICENSES.md).

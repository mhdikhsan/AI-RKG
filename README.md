# AIRISP-KG

A knowledge graph of AI risk patterns: recurring arrangements of system components and usage contexts in which a catalogued AI risk has been reported. The KG of the paper is `profile_kg/release/airisp-kg.nt.gz`: 2,497 incident cases described with AIRISP and 12,064 risk patterns, 471,027 triples ([how it is built](docs/pipeline.md#airisp-kg-of-the-paper)).

A second, smaller graph, `build/airisp-core-kg.ttl`, holds the catalogue entries: 133 risks from the IBM AI Risk Atlas, the MIT AI Risk Repository and the OWASP Top 10 for LLM Applications, their mitigations and crosswalks. The website shows these entries together with the 12,064 risk patterns of the paper (`build/risk-patterns.ttl`).

Documentation: [docs/](docs/README.md).

## Quick start

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python on Linux and macOS
.venv/Scripts/python -m scripts.run site
.venv/Scripts/python -m http.server 8000 --directory site
```

Open <http://localhost:8000>. It is built from `build/airisp-core-kg.ttl`, `build/risk-patterns.ttl` and `build/risk-pattern-shapes.ttl`.

## Repository

| Path | Content |
| --- | --- |
| `ontology/new_design/` | ontology (`airisp.ttl`), context values (`contexts.ttl`), SHACL shapes (`shapes.ttl`), alignment to BEAM (`airisp-beam-alignment.ttl`), examples (`example.ttl`; cases, findings and a pattern: `example-cases.ttl`) |
| `ontology/beam/`, `ontology/examples/` | BEAM core 0.1.0 (snapshot, for the alignment checks), a hypothetical system design to test the pattern shapes |
| `profile_kg/` | the pipeline of the KG of the paper, in one folder: LLM descriptions of the incidents (`llm_profile/`), integration, alignment to AIRISP, RDF, pattern shapes; release files in `profile_kg/release/`; the mitigation-link tool `llm_mitigation/` (on hold) |
| `build/` | the catalogue graph and its reports; the risk patterns and shapes shown on the website |
| `queries/` | example questions as SPARQL: `cq01`–`cq08` and `cq10` on the KG of the paper, `paper/` the use case of the paper, `catalogue/` on the catalogue graph |
| `scripts/` | the website's pipeline: fetch, stage, map, merge, validate, coverage, report, site |
| `config/pipeline.yaml` | pinned sources, licences, paths |
| `mappings/` | RML mappings from tables to RDF |
| `staging/` | tables made from the sources |
| `deploy/` | container for the website and the draft for the w3id.org identifiers |
| `docs/` | documentation |

Identifiers use `https://w3id.org/airisp`. Licences: [LICENSES.md](LICENSES.md). Changes: [CHANGELOG.md](CHANGELOG.md).

## License and third-party sources

AIRISP and AIRISP-KG are licensed under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). The source code of the construction pipeline is licensed under MIT.

AIRISP-KG reuses the following sources with attribution:

- Risk entries and mappings: IBM AI Risk Atlas, MIT AI Risk Repository, and OWASP Top 10 for LLM Applications, taken from a pinned snapshot of AI Atlas Nexus (commit 54fcc4e935150004dfec483d32387a58225e09ba).
- Incident records: AI Incident Database (AIID) and AI Vulnerability Database (AVID).
- Domain vocabulary: the sections of NACE Rev. 2 (Regulation (EC) No 1893/2006, © European Union, reused under CC BY 4.0), which are identical to the sections of ISIC Rev.4.
- Deployment environment, autonomy level, lifecycle stage, and regulatory context: Data Privacy Vocabulary (DPV) 2.3.

The task and data form vocabularies follow the TÜV AI System Taxonomy (TÜV AI.Lab, 2025). The taxonomy is third-party material, reused with attribution, and is not covered by the CC BY-SA 4.0 license of this resource.

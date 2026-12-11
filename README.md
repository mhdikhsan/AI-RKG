# AIRISM-KG

A knowledge graph of AI risk motifs: recurring arrangements of system components and usage contexts in which a catalogued AI risk has been reported. It connects 133 risks from the IBM AI Risk Atlas, the MIT AI Risk Repository and the OWASP Top 10 for LLM Applications to 27 risk motifs derived from incident reports.

Documentation: [docs/](docs/README.md).

## Quick start

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python on Linux and macOS
.venv/Scripts/python -m scripts.run site
.venv/Scripts/python -m http.server 8000 --directory site
```

Open <http://localhost:8000>. The graph itself is `build/airkg-core-kg.ttl`.

## Repository

| Path | Content |
| --- | --- |
| `ontology/new_design/` | ontology (`airkg.ttl`), context values (`contexts.ttl`), SHACL shapes (`shapes.ttl`), examples |
| `build/` | the knowledge graph and the reports |
| `queries/` | example questions as SPARQL |
| `scripts/` | the pipeline: fetch, stage, map, merge, validate, coverage, report, site |
| `config/pipeline.yaml` | pinned sources, licences, paths |
| `mappings/` | RML mappings from tables to RDF |
| `staging/` | tables made from the sources, and the accepted risk motifs |
| `extractor/` | language-model tools with human review (`llm_motif`, `llm_mitigation`) |
| `deploy/` | container for the website and the draft for the w3id.org identifiers |
| `docs/` | documentation |

Identifiers use `https://w3id.org/airism`. Licences: [LICENSES.md](LICENSES.md). Changes: [CHANGELOG.md](CHANGELOG.md).

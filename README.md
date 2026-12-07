# AIRiMO-KG

Knowledge graph of the AI Risk Motif (AIRiMO) ontology.

| Path | Content |
|---|---|
| `ontology/new_design/` | ontology (`airkg.ttl`) and SHACL shapes (`shapes.ttl`) |
| `config/pipeline.yaml` | pinned sources, licences, paths |
| `scripts/` | pipeline: fetch, stage, map, merge, validate, coverage, report, site |
| `mappings/` | RML mappings (CSV to RDF) |
| `extractor/` | LLM-assisted extraction with human review (`llm_mitigation`, `llm_motif`) |
| `build/` | the knowledge graph (`airkg-core-kg.ttl`) and reports |

Run with `python -m scripts.run all` or `make all`. Extractors: [extractor/README.md](extractor/README.md). Licences: [LICENSES.md](LICENSES.md).

## Reproduce the site

The site (`site/`) is built from the committed graph in `build/`.

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python on Linux and macOS
.venv/Scripts/python -m scripts.run site
.venv/Scripts/python -m http.server 8000 --directory site
```

Open <http://localhost:8000>. Incident titles and links on the evidence pages need `staging/incidents/incidents.csv`, run `scripts.run fetch` and `scripts.run stage` first, or `scripts.run all` for the whole pipeline.

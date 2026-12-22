# AIRISP-KG

A knowledge graph of AI risk patterns: arrangements of system components and usage contexts in which a cataloged AI risk has been reported.

Website and identifiers: <https://w3id.org/airisp/>. Archive: <https://doi.org/10.5281/zenodo.25371223>.

## Use it

| You want to | Go to |
| --- | --- |
| Query the graph | [docs/using-the-graph.md](docs/using-the-graph.md) |
| Check your own AI system for risk patterns | [docs/using-the-graph.md](docs/using-the-graph.md#check-a-system) |
| Understand the terms | [docs/data-model.md](docs/data-model.md) |
| Rebuild the graph or the website | [docs/pipeline.md](docs/pipeline.md) |

## Files

| Path | Content |
| --- | --- |
| `profile_kg/release/` | AIRISP-KG (`airisp-kg.nt.gz`) and the SHACL shapes of its patterns |
| `build/airisp-core-kg.ttl` | catalog graph: risks, links between catalogs, mitigations |
| `ontology/new_design/` | the AIRISP ontology, context values, SHACL shapes, examples |
| `queries/` | example questions as SPARQL |
| `profile_kg/` | pipeline from incident reports to AIRISP-KG |
| `scripts/`, `config/`, `mappings/`, `staging/` | pipeline of the catalog graph and the website |
| `deploy/` | container for the website |

## Run the website locally

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # Linux, macOS: .venv/bin/python
.venv/Scripts/python -m scripts.run site
.venv/Scripts/python -m http.server 8000 --directory site
```

Open <http://localhost:8000>.

## License

AIRISP and AIRISP-KG: CC BY-SA 4.0. Code: MIT. Per file: [LICENSES.md](LICENSES.md).

Third-party sources, reused with attribution:

- Risks and mappings: IBM AI Risk Atlas, MIT AI Risk Repository, OWASP Top 10 for LLM Applications, from AI Atlas Nexus (commit 54fcc4e935150004dfec483d32387a58225e09ba).
- Incidents: AI Incident Database (AIID), AI Vulnerability Database (AVID).
- Domains: sections of NACE Rev. 2 (Regulation (EC) No 1893/2006, © European Union, CC BY 4.0), identical to the sections of ISIC Rev. 4.
- Deployment environments, autonomy levels, lifecycle stages, regulatory contexts: Data Privacy Vocabulary (DPV) 2.3.
- Tasks and data forms: TÜV AI System Taxonomy (TÜV AI.Lab, 2025). It is third-party material and not covered by the CC BY-SA 4.0 license of this resource.

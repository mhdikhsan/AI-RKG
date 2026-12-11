# Pipeline

The pipeline builds the knowledge graph from pinned public sources. Running it again on the same sources gives the same graph.

## Set up

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # .venv/bin/python on Linux and macOS
.venv/Scripts/python -m pip install -e extractor/llm_mitigation -e extractor/llm_motif
```

`make venv` does the same.

## Run

```sh
python -m scripts.run all          # every step, in order
python -m scripts.run merge site   # only the named steps
```

`make all`, `make site` and so on are shortcuts. `make test` runs the tests.

## Steps

| Step | What it does | Writes |
| --- | --- | --- |
| `fetch` | Downloads the sources at the versions pinned in `config/pipeline.yaml` and records their checksums | `sources/`, `sources/manifest.json` |
| `stage` | Turns the sources into plain tables | `staging/` (risks, crosswalks, mitigations, incidents) |
| `map` | Turns the tables into RDF with RML mappings (`mappings/`) and adds the accepted risk motifs | `build/parts/*.nt` |
| `merge` | Joins the parts with the ontology's context values into one graph | `build/airkg-core-kg.ttl`, `.nt`, `build/dataset.ttl` |
| `validate` | Checks the graph: it parses, it is logically consistent (HermiT), it passes the SHACL shapes, and the example queries run. Also detects motifs in the systems | `build/reports/validation.md`, `motif_detections.csv` |
| `coverage` | Counts which catalogue risks have a motif or a mitigation | `build/reports/coverage.md`, `.csv` |
| `report` | Counts individuals per class and other statistics | `build/reports/stats.md` |
| `site` | Builds the website | `site/` |

Only `fetch` needs the network. The repository already contains `staging/` and `build/`, so you can start at `map` or `site` without downloading anything.

One table is not in the repository: `staging/incidents/incidents.csv` holds the incident texts, which are not redistributed here. Run `fetch` and `stage` to create it. Without it the site still builds, but incident titles on the evidence pages are missing.

## Sources

| Content | Source | Pinned by |
| --- | --- | --- |
| Risks, crosswalks, mitigation controls | IBM AI Atlas Nexus | git commit |
| Vocabulary terms for contexts and data categories | W3C Data Privacy Vocabulary 2.3 | git commit |
| Incident reports | AI Incident Database | snapshot file and checksum |
| Vulnerability reports | AI Vulnerability Database | git commit |
| Risk motifs | `staging/motifs/accepted_motifs.ttl`, written by the motif extractor after review | in the repository |
| Curated control-to-risk links | `sources/mapping/` | in the repository |


The pipeline never changes the ontology files. Their checksums are stored in `config/pipeline.yaml`, and every run stops if a file differs from its checksum. After an intended change to the ontology, record the new checksums with:

```sh
python -m scripts.run accept-ontology
```

## Extractor

Two tools in `extractor/` use a language model to propose content. A proposal enters the graph only after it is accepted in review.

| Tool | Proposes | State |
| --- | --- | --- |
| `llm_motif` | Risk motifs from incident reports | Used for the 27 motifs in the graph. See [How risk motifs are made](risk-motifs.md) |
| `llm_mitigation` | Links between mitigation controls and risks | On hold; no proposed link is in the graph |

Both cache every model answer, so repeating a run costs nothing, and both can run without an API key on cached answers (`--replay`).

# Pipeline

Two pipelines build the two graphs:

- the **catalog graph and the website**, described on this page;
- **AIRISP-KG**, from incident reports to patterns and shapes: [KG construction](../profile_kg/docs/kg_construction.md).

## Set up

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Linux, macOS: .venv/bin/python
.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_profile
```

`make venv` does the same.

## Run

```sh
python -m scripts.run all          # every step, in order
python -m scripts.run merge site   # only the named steps
```

`make all`, `make site` and so on are shortcuts; `make test` runs the tests.

| Step | Does | Writes |
| --- | --- | --- |
| `fetch` | downloads the sources at the versions pinned in `config/pipeline.yaml` | `sources/`, `sources/manifest.json` |
| `stage` | turns the sources into tables | `staging/` |
| `map` | turns the tables into RDF with RML (`mappings/`) | `build/parts/*.nt` |
| `merge` | joins the parts and the context values | `build/airisp-core-kg.ttl`, `.nt`, `build/dataset.ttl` |
| `validate` | checks syntax, consistency (HermiT), SHACL shapes and `queries/catalogue/`; tests pattern detection on the example systems | `build/reports/validation.md` |
| `coverage` | counts the risks that have a pattern or a mitigation | `build/reports/coverage.md`, `.csv` |
| `report` | counts individuals per class | `build/reports/stats.md` |
| `site` | builds the website | `site/` |

Only `fetch` needs the network. `staging/` and `build/` are in the repository, so you can start at `map` or `site`.

`staging/incidents/incidents.csv` holds the incident texts and is not redistributed. Run `fetch` and `stage` to create it. Without it the website still builds, but without incident titles.

The risk patterns on the website come from `build/risk-patterns.ttl` and `build/risk-pattern-shapes.ttl`, which `profile_kg/pattern_shapes.py` makes.

## Change the ontology

Every run stops if an ontology file differs from its checksum in `config/pipeline.yaml`. After an intended change:

```sh
python -m scripts.run accept-ontology
```

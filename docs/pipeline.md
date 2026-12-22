# Pipeline

The pipeline builds the knowledge graph from pinned public sources. Running it again on the same sources gives the same graph.

## Set up

```sh
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # .venv/bin/python on Linux and macOS
.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation -e profile_kg/llm_motif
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
| `map` | Turns the tables into RDF with RML mappings (`mappings/`) and adds the accepted risk patterns | `build/parts/*.nt` |
| `merge` | Joins the parts with the ontology's context values into one graph | `build/airisp-core-kg.ttl`, `.nt`, `build/dataset.ttl` |
| `validate` | Checks the graph: it parses, it is logically consistent (HermiT), it passes the SHACL shapes, and the example queries run. Also detects patterns in the systems | `build/reports/validation.md`, `pattern_detections.csv` |
| `coverage` | Counts which catalogue risks have a pattern or a mitigation | `build/reports/coverage.md`, `.csv` |
| `report` | Counts individuals per class and other statistics, and copies the rule tables of the risk patterns | `build/reports/stats.md`, `pattern_rules.csv`, `part_effects.csv` |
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
| Risk patterns | `staging/patterns/accepted_patterns.ttl`, written by the pattern extractor after review | in the repository |
| Curated control-to-risk links | `sources/mapping/` | in the repository |

The pipeline never changes the ontology files. Their checksums are stored in `config/pipeline.yaml`, and every run stops if a file differs from its checksum. After an intended change to the ontology, record the new checksums with:

```sh
python -m scripts.run accept-ontology
```

## AIRISP-KG of the paper

The AIRISP-KG release (ESWC 2027 paper) is the main KG of the repository. It is built in a second flow, separate from the website's steps above:

```text
incidents ── llm-motif profile (3 runs) ── integrate ── retype to AIRISP ── profile_kg ── release
```

1. **Incident descriptions** (`profile_kg/llm_motif/`, profile stage), three runs:

   ```sh
   llm-motif --config config_prompt_v2.yaml    run --stage profile
   llm-motif --config config_prompt_v2_r2.yaml run --stage profile
   llm-motif --config config_prompt_v2_r3.yaml run --stage profile
   ```

   The prompt is `prompts/extract_profile.md` with `prompts/abstract_motif.md` (prompt hash `33d83d9445b3…`), the schema `schema/profile.schema.json`. The descriptions use the AIRKG vocabulary of the runs of 17 December 2026, kept in `profile_kg/llm_motif/airkg_snapshot/` (ontology files and `pipeline.yaml` of commit `881333e`). The `llm-motif` command and its tests select it through `AIRKG_PIPELINE_CONFIG`; everything else reads `config/pipeline.yaml`. `--dry-run` writes the prompts without API calls. The answer caches of the paper runs are not in the repository.

2. **Integration, alignment to AIRISP, RDF, shapes and the KG** (`profile_kg/`): steps, commands and settings in [profile_kg/docs/kg_construction.md](../profile_kg/docs/kg_construction.md). Release files: `profile_kg/release/`.

Tags: `paper-extraction-2026-12-17` (code, prompt and inputs of the three runs), `kg-release-2026-12-18` (the release).

In those tags the two language-model tools are still in `extractor/` and the integration scripts in `docs/experiments/`; since 22 December 2026 the whole flow is in `profile_kg/`.

## Language-model tools (`profile_kg/llm_motif/`, `profile_kg/llm_mitigation/`)

| Tool | Proposes | State |
| --- | --- | --- |
| `llm_motif` | Incident descriptions (profile stage) | Used for AIRISP-KG, see above |
| `llm_mitigation` | Links between mitigation controls and risks | On hold; no proposed link is in the graph |

The earlier extract, abstract and judge stages of `llm_motif`, which made the 99 patterns of the core graph, are kept in the tag `legacy-llm-motif-refactor`. Its later motif stages (group, abstract, check, evaluate, review, apply) are kept in the tag `paper-extraction-2026-12-17`; `llm_motif` now has the profile stage only, and the grouping of the paper is in `profile_kg/grouping/`.

Both tools cache every model answer, so repeating a run costs nothing, and both can run without an API key on cached answers (`--replay`).

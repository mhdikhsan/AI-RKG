# Queries

Competency questions as SPARQL. Each file starts with the question it answers.

| Files | Load |
| --- | --- |
| `cq01`–`cq08`, `cq10` | AIRISP-KG, `profile_kg/release/airisp-kg.nt.gz` |
| `catalogue/cq09` | the catalog graph, `build/airisp-core-kg.ttl` |
| `paper/` | AIRISP-KG, a system description, the pattern shapes and their validation report |

Turn RDFS inference off in the store. With inference, `cq03` and `cq04` also count the superclasses of components and contexts.

Queries about one risk, domain or system name it in `VALUES`; change it there.

`python -m scripts.run validate` runs `catalogue/`. Expected row counts can go in `expected.json`.

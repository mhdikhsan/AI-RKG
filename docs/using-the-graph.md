# Using the graph

## Load

AIRISP-KG is `profile_kg/release/airisp-kg.nt.gz`. It includes the ontology. Load it into any triple store, or with a library:

```python
import gzip
from rdflib import Graph
g = Graph().parse(gzip.open("profile_kg/release/airisp-kg.nt.gz"), format="nt")
```

Links between catalogs and mitigations are in a second file, `build/airisp-core-kg.ttl` (or `.nt`).

## Query

`queries/` holds example questions as SPARQL ([notes](../queries/README.md)):

| File | Question |
| --- | --- |
| `cq01_pattern_risks.rq` | What risks are known for each risk pattern? |
| `cq02_risk_coverage.rq` | Through which arrangements can a catalog risk arise? |
| `cq03_risk_location.rq` | Which risks are associated with specific components? |
| `cq04_required_context.rq` | Which context causes a risk to manifest? |
| `cq05_pattern_architecture.rq` | Which change of context would make a new risk relevant? |
| `cq06_affected_stakeholders.rq` | Who is potentially affected by a risk? |
| `cq07_workflow_context.rq` | In which context is an AI system used? |
| `cq08_domain_risks.rq` | Which risks are known for AI systems in a domain? |
| `catalogue/cq09_risk_crosswalks.rq` | Under which names do other catalogs list a risk? |
| `cq10_risk_hub.rq` | For a catalog risk, which patterns indicate it and from how many incidents? |

`cq09` runs on `build/airisp-core-kg.ttl`, all others on AIRISP-KG.

## Check a system

**1. Describe the system** with the terms of the [data model](data-model.md): one workflow, its elements and their connections. This is `ontology/examples/design_yearbook_app.ttl`, a yearbook app that restyles class photos:

```turtle
@prefix airisp: <https://w3id.org/airisp#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix ex: <https://w3id.org/airisp/data/example/> .

ex:yearbook-v1 a airisp:AISystem ; airisp:hasWorkflow ex:yearbook-v1-wf ;
    airisp:hasCapability airisp:image_generation ; airisp:hasDomain airisp:education ;
    airisp:hasDeploymentEnvironment airisp:virtual_environment ;
    airisp:hasStakeholder airisp:student, airisp:child .
ex:yearbook-v1-wf a airisp:AIWorkflow ; airisp:isWorkflowOf ex:yearbook-v1 ;
    airisp:hasLifecycleStage airisp:operation ; airisp:hasTask airisp:generation_transformation_static_2d_image ;
    airisp:hasArchitecturalContext ex:yearbook-v1-ac .
ex:yearbook-v1-ac a airisp:ArchitecturalContext ;
    airisp:hasElement ex:y-user, ex:y-photo, ex:y-restyle, ex:y-model, ex:y-result .
ex:y-user a airisp:Agent ; rdfs:label "student uploading a class photo" ; airisp:participatedIn ex:y-restyle .
ex:y-photo a airisp:Static2DImage, airisp:PersonalData ; rdfs:label "class photo showing classmates" .
ex:y-model a airisp:LLM ; rdfs:label "multimodal LLM that edits images" .
ex:y-restyle a airisp:ContentGeneration ; rdfs:label "restyle the photo from a text prompt" ;
    airisp:uses ex:y-photo, ex:y-model ; airisp:produces ex:y-result .
ex:y-result a airisp:Static2DImage, airisp:PersonalData ; rdfs:label "restyled photo of the classmates" .
```

Leave nothing relevant out. A pattern that requires a context value or an agent only matches if your description has one.

**2. Choose the shapes.** Unpack the patterns and shapes to where the script reads them:

```sh
mkdir -p profile_kg/data/pattern_shapes
cp build/risk-patterns.ttl profile_kg/data/pattern_shapes/patterns.ttl
cp build/risk-pattern-shapes.ttl profile_kg/data/pattern_shapes/shapes.ttl
```

**3. Run them** (Linux, macOS: `.venv/bin/python`):

```sh
.venv/Scripts/python -I profile_kg/select_shapes.py --specific --risk=atlas-nonconsensual-use \
    --validate=ontology/examples/design_yearbook_app.ttl
```

| Filter | Keeps the patterns |
| --- | --- |
| `--specific` | with a lift of at least 3 and at least 3 reporting incidents |
| `--kind=architecture,application,combination` | of these types |
| `--min-support=N`, `--min-reporting=N`, `--min-lift=X` | above these numbers |
| `--risk=ID,...` | of these risks |
| `--catalogue=ibm,mit,owasp` | of these catalogs |

Without `--validate`, the script only writes the chosen shapes to a file (`--out=FILE`), which any SHACL-SPARQL engine can run. Load the ontology together with your data.

With `--specific` and no other filter, the example takes one to two minutes.

**4. Read the result.** Each line names the risk, the pattern, how many incidents with this pattern report the risk, and the pattern element where it manifests.

- A match means that systems like yours were involved in reported incidents with this risk. Use it as a pointer for a risk assessment, not as a finding about your system.
- No match does not mean no risk. Parts that reports rarely mention, such as retrieval steps, are hardly covered.
- `sh:Warning` marks specific patterns, `sh:Info` all others. More on the numbers: [Risk patterns](risk-patterns.md#numbers-of-a-pattern).

## Browse

The website shows the patterns with filters, diagrams and shapes: <https://w3id.org/airisp/>. To run it yourself, see [Website and identifiers](website-and-identifiers.md).

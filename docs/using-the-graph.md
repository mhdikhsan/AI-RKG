# Usage

## Load

The KG of the paper is `profile_kg/release/airisp-kg.nt.gz`. Load it into any triple store, or read it with a library:

```python
import gzip
from rdflib import Graph
g = Graph().parse(gzip.open("profile_kg/release/airisp-kg.nt.gz"), format="nt")
```

It contains the ontology, so no other file is needed. The links between catalogues and the mitigations are in a second file, `build/airisp-core-kg.ttl` (or `.nt`).

## CQs
The folder `queries/` holds ten questions as SPARQL. Each file starts with the question it answers.

| File | Question |
| --- | --- |
| `cq01_pattern_risks.rq` | What risks are known for each risk pattern? |
| `cq02_risk_coverage.rq` | Through which arrangements can a catalogue risk arise? |
| `cq03_risk_location.rq` | Which risks are associated with specific components? |
| `cq04_required_context.rq` | Which context causes a risk to manifest? |
| `cq05_pattern_architecture.rq` | Which change of context would make a new risk relevant? |
| `cq06_affected_stakeholders.rq` | Who is potentially affected by a risk? |
| `cq07_workflow_context.rq` | In which context is an AI system used? |
| `cq08_domain_risks.rq` | Which risks are known for AI systems in a domain? |
| `catalogue/cq09_risk_crosswalks.rq` | Under which names do other catalogues list a risk? |
| `cq10_risk_hub.rq` | For a catalogue risk, which patterns indicate it and from how many incidents? |

All run on the KG of the paper, except `cq09`, which runs on `build/airisp-core-kg.ttl`. Some ask about one example risk, domain or system; change the value in `VALUES` for another one.

## Risk Identification 

You describe your system with the terms of the [data model](data-model.md), and the shapes report every risk pattern that matches it.

**1. Describe the system.** One system, one workflow, and the elements with their connections. `ontology/examples/design_yearbook_app.ttl` is a complete example, a yearbook app that restyles class photos:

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

**2. Run the shapes.** `build/risk-pattern-shapes.ttl` has one SHACL-SPARQL shape per risk pattern, which any SHACL-SPARQL engine can run. For one system it is faster to run the query inside each shape. From the repository root:

```python
from rdflib import SH, Graph, URIRef

system = URIRef("https://w3id.org/airisp/data/example/yearbook-v1")
data = Graph()
for path in ("ontology/new_design/airisp.ttl", "ontology/new_design/contexts.ttl", "ontology/examples/design_yearbook_app.ttl"):
    data.parse(path)
shapes = Graph().parse("build/risk-pattern-shapes.ttl")
prefixes = "".join(f"PREFIX {shapes.value(d, SH.prefix)}: <{shapes.value(d, SH.namespace)}>\n" for d in shapes.objects(None, SH.declare))

for shape in shapes.subjects(SH.severity, SH.Warning):
    constraint = shapes.value(shape, SH.sparql)
    if len(data.query(prefixes + shapes.value(constraint, SH.select), initBindings={"this": system})):
        print(shapes.value(constraint, SH.message))
```

`sh:Warning` marks the 2,327 specific patterns: lift of at least 3, with at least 3 incidents that report the risk. The other patterns have `sh:Info`. The example gives 62 matches in about a minute.

Each line names the risk, the pattern, how many incidents with this pattern report the risk, and the element of the pattern where the risk appears.

**3. Result.**

- A match means that systems built and used like yours were involved in reported incidents with this risk. It is a pointer for a risk assessment, not a finding about your system.
- No match does not mean no risk. The patterns come from incident reports, which mostly describe harm from deployed systems. Parts that rarely appear in such reports, such as retrieval steps or knowledge sources, are hardly covered.
- A pattern that needs a context (for example a task) only matches when your description states that context.
- What you leave out matters. A pattern that involves a person only matches if your description has an agent.

## Browse

The website opens on the risk patterns, with filters, diagrams and their SHACL shapes. It also has one page per risk, mitigation and context value, and the files for download. Build it with `python -m scripts.run site` and open `site/index.html`, or see [Website and identifiers](website-and-identifiers.md).

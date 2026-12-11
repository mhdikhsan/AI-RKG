# Usage

## Load

Load `build/airkg-core-kg.ttl` (or `.nt`) into any triple store, or read it with a library:

```python
from rdflib import Graph
g = Graph().parse("build/airkg-core-kg.nt")
```

The file already contains the class hierarchy, so the example queries give the same result with and without RDFS inference.

## CQs
The folder `queries/` holds ten questions as SPARQL. Each file starts with the question it answers.

| File | Question |
| --- | --- |
| `cq01_motif_risks.rq` | What risks are known for each risk motif? |
| `cq02_risk_coverage.rq` | Through which arrangements can a catalogue risk arise? |
| `cq03_risk_location.rq` | Which risks are associated with specific components? |
| `cq04_required_context.rq` | Which context causes a risk to manifest? |
| `cq05_motif_architecture.rq` | Which change of context would make a new risk relevant? |
| `cq06_affected_stakeholders.rq` | Who is potentially affected by a risk? |
| `cq07_system_context.rq` | In which context is an AI system used? |
| `cq08_domain_risks.rq` | Which risks are known for AI systems in a domain? |
| `cq09_risk_crosswalks.rq` | Under which names do other catalogues list a risk? |
| `cq10_risk_hub.rq` | For a catalogue risk, which motifs indicate it and from how many incidents? |

`python -m scripts.run validate` runs all of them as a check.

A short example, the motifs with their risk and the number of systems behind them:

```sparql
PREFIX ak: <https://w3id.org/airism#>
PREFIX prov: <http://www.w3.org/ns/prov#>

SELECT ?motifName ?riskName (COUNT(DISTINCT ?system) AS ?evidenceSystems)
WHERE {
  ?motif a ak:RiskMotif ; ak:name ?motifName ;
         ak:indicatesRisk ?risk ; prov:wasDerivedFrom ?system .
  ?risk ak:name ?riskName .
}
GROUP BY ?motifName ?riskName
ORDER BY DESC(?evidenceSystems)
```

## Risk Identification 

You describe your system with the terms of the [data model](data-model.md), and the SHACL shapes report every risk motif that matches it.

**1. Describe the system.** One system, one workflow, and the elements with their connections:

```turtle
@prefix ak: <https://w3id.org/airism#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix s: <https://example.com/my-system/> .

s:system a ak:AISystem ; ak:name "Support chatbot" ; ak:hasWorkflow s:workflow .

s:workflow a ak:AIWorkflow ;
    ak:isWorkflowOf s:system ;
    ak:hasTask ak:question_answering ;
    ak:hasArchitecturalContext s:architecture .

s:architecture a ak:ArchitecturalContext ;
    ak:hasElement s:prompt, s:llm, s:generation, s:answer, s:user .

s:prompt a ak:InputData, ak:Text ; rdfs:label "user question"@en .
s:llm a ak:LLM ; rdfs:label "language model"@en .
s:generation a ak:Infer ; rdfs:label "answer generation"@en ;
    ak:uses s:prompt, s:llm ; ak:produces s:answer .
s:answer a ak:Output, ak:Text ; rdfs:label "generated answer"@en .
s:user a ak:Agent ; rdfs:label "end user"@en ; ak:participatedIn s:generation .
```

More examples are in `ontology/new_design/example.ttl`.

**2. Run the detection.** From the repository root:

```python
from rdflib import Graph
from scripts.validate import run_shacl

if __name__ == "__main__":
    data = Graph()
    data.parse("build/airkg-core-kg.nt")
    data.parse("my_system.ttl")
    shapes = Graph().parse("ontology/new_design/shapes.ttl")
    for severity, message, focus, motif in run_shacl(data, shapes, "https://w3id.org/airism#"):
        if "my-system" in focus:
            print(message)
```

Each line names the motif, the risk it indicates and the element of your system where the risk appears. The run checks all workflows in the graph and takes a few minutes.

**3. Result.**

- A match means that systems built and used like yours were involved in reported incidents with this risk. It is a pointer for a risk assessment, not a finding about your system.
- No match does not mean no risk. The 27 motifs come from incident reports, which mostly describe harm from deployed systems. Parts that rarely appear in such reports, such as retrieval steps or knowledge sources, are hardly covered.
- A motif that needs a context (for example a task) only matches when your description states that context.
- What you leave out matters. A motif that involves a person only matches if your description has an agent.

## Browse

The website has one page per risk, motif, system and mitigation, an overview of the analysis, and the files for download. Build it with `python -m scripts.run site` and open `site/index.html`, or see [Website and identifiers](website-and-identifiers.md).

# Ontology

This page explains the few terms you need to read the graph. The formal definitions are in `ontology/new_design/airisp.ttl`.

## The main idea

A **risk pattern** says: *when a system is built like this and used like this, this risk has been observed.*

It has three parts:

1. an **architectural context**: the components of the system and how they are connected;
2. optional **application contexts**: how and where the system is used;
3. the **risk** it indicates, taken from a catalogue.

```
RiskPattern ── requiresContext ──> ArchitecturalContext ── hasElement ──> Element
    │                                                                    (Data, Model, Process, Agent)
    ├── requiresContext ──> ApplicationContext   (Task, Domain, ...)
    ├── indicatesRisk ────> Risk                 (catalogue entry)
    ├── manifestsAt ──────> Element              (where the risk shows)
    └── prov:wasDerivedFrom ──> RiskFinding      (the incidents behind it)
```

## Elements: what a system is made of

Every component of a system is an element of one of four kinds.

| Kind | Meaning | More specific classes |
| --- | --- | --- |
| Data | Anything a process reads or writes | InputData, Output, PredictionResult, TrainingData, Text, ImageData, AudioData, VideoData, StructuredData, TimeSeriesData, GraphData, Multimedia, PersonalData, NonPersonalData, ConfidentialData |
| Model | A model used by a process | LLM, NeuralNetwork, StatisticalModel, SemanticModel, TrainedModel, GenerativeModel, PretrainedModel |
| Process | A step that uses and produces elements | Infer (ContentGeneration, Prediction, Ranking, Planning, Guardrail), Transform (Retrieval, ToolInvocation, DataPreparation, Redaction, Anonymisation, Pseudonymisation), Generate (Train, Engineer) |
| Agent | A person or organisation taking part in a process | AIAgent |

An element can have more than one class, for example input data that is also personal data.

Processes are connected to the other elements by `uses` and `produces`. An agent is connected by `participatedIn`. The process classes follow the BEAM notation; note that `Generate` means creating a model, and a language model producing text is `Infer`.

## Contexts: how a system is used

| Context | Example values | Attached to |
| --- | --- | --- |
| Task | retrieval, generation of unstructured text | the workflow |
| Domain | education, financial and insurance activities | the system |
| Deployment environment | public space, virtual environment | the system |
| Autonomy level | assistive, autonomous | the workflow |
| Lifecycle stage | development, operation | the workflow |
| Regulatory context | GDPR, EU AI Act | the system |
| Capability | question answering, image generation | the system |
| Stakeholder | student, child | the system |

The values are listed in `ontology/new_design/contexts.ttl`. Each vocabulary comes from one source (for example DPV for data categories).

## Systems and workflows

An **AI system** has one or more **workflows**. A workflow has an architectural context (its elements) and its contexts. This is the shape you use to describe your own system, and the shape of the 2,497 systems described from incident reports.

Each report is a **case** (`airisp:AISystemCase`: an `AIIncident` or an `AISystemAssessment`) that `concerns` one system. The case carries the link to its report (`airisp:source`) and its date (`airisp:date`). For every risk the report shows, the case has a **risk finding** (`airisp:hasRiskFinding`) with the risk (`ofRisk`), the element where it shows (`manifestsAt`) and the people affected (`affects`). Risk patterns are derived from these findings.

## Risks and their links

Each risk is an entry of one catalogue (`dct:source`). Entries of different catalogues are linked with SKOS mapping properties (`skos:exactMatch`, `closeMatch`, `broadMatch`, `narrowMatch`, `relatedMatch`).

All links start from the IBM AI Risk Atlas: IBM to MIT and IBM to OWASP. There are no links between MIT and OWASP. Most links are related matches, which are not transitive, so two links in a row do not make a new link.

## Identifiers

| Kind | Pattern |
| --- | --- |
| Classes, properties, context values | `https://w3id.org/airisp#Name` (prefix `airisp:`) |
| Risks | `https://w3id.org/airisp/risk/<id>` |
| Risk patterns | `https://w3id.org/airisp/data/pattern/<pattern>/<risk>`, e.g. `CO-265/atlas-nonconsensual-use` |
| Cases | `https://w3id.org/airisp/data/case/<incident id>` |
| AI systems | `https://w3id.org/airisp/data/system/<incident id>` |
| Mitigations | `https://w3id.org/airisp/mitigation/<id>` |

The prefix of a pattern says what it requires: `AR-` an architecture, `AP-` application contexts, `CO-` both.

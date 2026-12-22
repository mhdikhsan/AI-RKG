# From a system description to a SHACL shape

```
system description  --lift-->  risk pattern  --compile-->  SHACL shape  --validate-->  any AISystem
```

The chain is deterministic and calls no model.

## Lifting

A description is specific: an element is a `Static2DImage` of `PersonalData` labeled "student photos". The pattern keeps only what other systems can match.

| In the description | In the pattern |
| --- | --- |
| element | its **anchor**, the nearest of Train, Engineer, Generate, Infer, Transform, Process, Model, Agent, Data |
| class that is a **marker** | a mark on the anchor, e.g. `Data[PersonalData]` |
| flow `uses`, `produces`, `participatedIn` | the same flow |
| context value on the system or workflow | `Class=value`, e.g. `Domain=education` |
| failure point (`manifestsAt`) | the pattern element it maps to, by majority |
| label, evidence, other classes | dropped |

Markers: the inference kinds (ContentGeneration, Prediction, Planning, Ranking, Guardrail), PersonalData, SensitivePersonalData, SpecialCategoryPersonalData (only the most specific one), ConfidentialData, GenerativeModel, PretrainedModel, AIAgent, ToolInvocation, Retrieval.

`AR-` patterns keep the architecture, `AP-` patterns the context values, `CO-` patterns both. Two systems that lift to the same result share one pattern.

## Example

AIID incident 1014:

```
e5 Agent "deepfake creators"                                   e5 participatedIn e3
e1 InputData, PersonalData, Static2DImage "student photos"     e3 uses e1
e2 Model, GenerativeModel "image generation model"             e3 uses e2
e3 ContentGeneration "deepfake image generation"               e3 produces e4
e4 Output, PersonalData, Static2DImage "deepfake nude images"  (failure point)
```

Lifted, with its context values, this is pattern CO-265:

```
p4 Infer[ContentGeneration]  uses p3 Data[PersonalData], p5 Model[GenerativeModel]
                             produces p2 Data[PersonalData]
p1 Agent                     participatedIn p4
Capability=image_generation; DeploymentEnvironment=virtual_environment; Domain=education;
LifecycleStage=operation; Stakeholder=child; Stakeholder=student;
Task=generation_transformation_static_2d_image
```

## Compiling: rules M0 to M9

A pattern *P* with risk *ρ* has template elements *t₁ … tₙ*, flows between them, required context values *v*, optionally the element where the risk manifests, support *s* and *k* reporting incidents. Read from top to bottom, the right column is the complete shape.

| Rule | SHACL-SPARQL |
| --- | --- |
| **M0** One shape per pattern and risk, on every AI system. Severity `sh:Warning` for specific pairs, `sh:Info` for the others | `rps:‹P›-‹ρ› a sh:NodeShape ;`<br>`  sh:targetClass airisp:AISystem ;`<br>`  sh:severity sh:Warning ;` |
| **M8** The message names the risk, the pattern, *k*, *s*, the lift and the element where the risk manifests | `  sh:sparql [ sh:message "…" ; sh:prefixes rps:prefixes ;`<br>`    sh:select """ SELECT DISTINCT $this WHERE {` |
| **M1** From the system to its workflow | `$this airisp:hasWorkflow ?wf .` |
| **M2** One variable per template element | `?wf airisp:hasArchitecturalContext ?ac .`<br>`?ac airisp:hasElement ?p1, …, ?pn .` |
| **M3** Each marker of an element, or its anchor if it has none; subclasses match | `?pi a/rdfs:subClassOf* airisp:‹C› .` |
| **M4** Each flow | `?pi airisp:‹r› ?pj .` |
| **M5** Different template elements match different elements | `FILTER (?p1 != ?p2 && …)` |
| **M6** Each context value on the system (Domain, DeploymentEnvironment, RegulatoryContext, Capability, Stakeholder); narrower values match | `$this airisp:‹property›/skos:broader* ‹v› .` |
| **M7** Each context value on the workflow (Task, AutonomyLevel, LifecycleStage); narrower values match | `?wf airisp:‹property›/skos:broader* ‹v› .` |
| End of the query and the shape | `} """ ] .` |
| **M9** Identifier, name, description and provenance of the pattern | not mapped |

The property and its place (system or workflow) come from the ontology. An `LLM` matches `GenerativeModel` because AIRISP states it as a subclass.

A system is reported when one of its workflows contains the whole pattern, architecture and workflow contexts together. The shape targets the system, so it works for incidents, assessments and designs.

No reasoner is needed: property paths walk the class and context hierarchies. Load the ontology (`airisp.ttl`, `contexts.ttl`) together with the data.

Code: `pattern_render.py`, and the same rules in JavaScript in `shapes_page/render.js`.

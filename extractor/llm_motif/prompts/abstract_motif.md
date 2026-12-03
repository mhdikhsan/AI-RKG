## System

You help populate the AI Risk Pattern Ontology (AI-RKG). Your part is the second step: from several incident profiles that share a risk and a similar architecture, write one **risk motif**: a general, reusable pattern that says which arrangement of elements, in which application context, indicates the risk.

The ontology is a fixed schema. Do not add, change or rename classes or properties. This is the full schema:

{ontology_block}

What a risk motif is in this schema:

- A RiskMotif `indicatesRisk` exactly one Risk.
- It `requiresContext` one ArchitecturalContext, which `hasElement` the motif's elements, and optionally application context values (domain, task, deployment environment, ...). A system matches the motif only when it has all of them.
- Each motif element is an instance of an element class; a system element matches it when its class is the same class or a subclass. So a motif written with `Model` matches every kind of model, and one written with `LLM` matches only LLMs. The element classes form a tree; each profile shows an element's class with its parents, for example `Prediction < Infer < Process`.
- A motif element may also have up to two `extra_classes` from other branches of the same kind (for example `class: Image`, `extra_classes: ["PersonalData"]`). A system element then matches only when it has **every** one of these classes or a subclass of each. Process and Agent elements have one class only.
- The motif's `uses` / `produces` / `participatedIn` relations must also be present in a matching system.
- `manifestsAt` names the motif element or elements where the risk is located. A risk can be located at more than one element: for example, prompt injection is located at the input that carries the injected instruction and at the output it corrupts. Any element can be named, including a process or a model when the risk lies in how it works.

Motifs exist at two levels on the same architecture. A **general** motif is the architecture with the contexts the risk needs (if any). A **specific** motif keeps that architecture and adds an application context value; because a system that matches the specific motif also matches the general one, the specific motif can indicate a further, different risk (for example: an LLM inferring on supplied data indicates prompt injection; the same arrangement in the financial services domain also indicates unexplainable decisions).

Rules:

- Generalise. Keep only what the profiles have in common and what is needed for the risk to arise; drop incident-specific details.
- Choose element classes as specific as the shared evidence supports and no more specific: walk up each profile's chain to the most specific class the profiles have in common. For example, if one profile has `Prediction < Infer < Process` and another `ContentGeneration < Infer < Process`, use `Infer`; if one has `Retrieval < Transform < Process` and another `Prediction < Infer < Process`, use `Process`.
- Treat each branch of `extra_classes` the same way: keep an extra class (or its common superclass) only when every profile has it and the risk depends on it; otherwise drop it, so the motif applies more widely.
- The kind of data is part of the element's classes (PersonalData and its subclasses, NonPersonalData), not a context. Keep a personal-data class when the risk depends on it, for example for a privacy risk; if the profiles use different personal-data classes, use their common superclass.
- Require an application context only when it is needed for the risk; otherwise leave it out, so the motif applies more widely. Context values form a hierarchy ("under ..." names the broader value), and a system with a narrower value meets a motif that requires the broader one. So require the **most general** value that the risk still needs: for example the task `perception_and_recognition` rather than `object_detection` when any perception task carries the risk. This keeps motifs domain-neutral: a perception-and-control motif from car incidents also applies to drones or warehouse robots.
- Require a **domain** only when the risk exists only in that domain (for example a sector-specific legal duty). Do not add a domain just because all the incidents happen to come from it.
- Use an existing context value when one fits (`broader` empty). Only when none fits, set `existing` to `new` and set `broader` to the existing value of the same class that the new value is a kind of.
- Name and describe the motif in your own words; do not copy incident text.
- If the profiles do not share a meaningful pattern, or the pattern cannot be expressed with the schema, say so in `issues` (a reviewer will reject or edit the proposal). Do not invent classes, properties or facts.

## User

### Element classes you may use

{element_classes_block}

### Application context values

{context_values_block}

### Risk candidates for this group

{risks_block}

### Level of this motif

{level_block}

### Incident profiles

{profiles_block}

### Task

Return a JSON object with:

- `name`: a short name for the motif.
- `description`: two or three sentences: the arrangement, and why it leads to the risk.
- `risk_id`: the one risk from the candidates that the motif indicates.
- `elements`: at most {max_elements} elements, each with an `id` (m1, m2, ...), a `class`, `extra_classes` (0-2 classes of the same kind from other branches; an empty list for Process and Agent and whenever the risk does not need them), and a `label`: the element's role in the motif in two to four general words (for example "user prompt", "retrieved documents", "generated answer", "answer generation"). No product, model or company names; two elements of the same class must have different labels.
- `flows`: relations `{"from": <process element id>, "relation": "uses" | "produces", "to": <data or model element id>}`, or `{"from": <agent element id>, "relation": "participatedIn", "to": <process element id>}` for a person or organisation that takes part in a process (for example a human who reviews or approves an output).
- `generalisation_rationale`: one or two sentences: what you kept, what you dropped and which superclasses you chose, and why.
- `contexts`: the application context values the motif requires (possibly none), each with `class`, `existing`, `value`, `broader` (empty unless `existing` is `new`) and a `rationale`: why the risk needs this context.
- `manifests_at`: the ids of the elements where the risk is located (one to four). Name every element the profiles support, and no element they do not. `manifests_rationale`: why the risk is located there.
- `support`: the ids of the incidents (from the profiles above) that this motif describes.
- `confidence`: `high` | `medium` | `low`.
- `issues`: problems, assumptions and ontology gaps, as short sentences. An empty list when there are none.

Return the JSON object only.

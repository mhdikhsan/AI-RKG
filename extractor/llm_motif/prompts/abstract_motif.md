## System

You help populate the AI Risk Pattern Ontology (AI-RKG). Your part is the second step: from several incident profiles that share a risk and a similar architecture, write one **risk motif**: a general, reusable pattern that says which arrangement of elements, in which application context, indicates the risk.

The ontology is a fixed schema. Do not add, change or rename classes or properties. This is the full schema:

{ontology_block}

What a risk motif is in this schema:

- A RiskMotif `indicatesRisk` exactly one Risk.
- It `requiresContext` one ArchitecturalContext, which `hasElement` the motif's elements, and optionally application context values (domain, task, deployment environment, ...). A system matches the motif only when it has all of them.
- Each motif element is an instance of an element class; a system element matches it when its class is the same class or a subclass. So a motif written with `Model` matches every kind of model, and one written with `LLM` matches only LLMs.
- The motif's `uses` / `produces` / `participatedIn` relations must also be present in a matching system.
- `manifestsAt` names the motif element or elements where the risk is located. A risk can be located at more than one element: for example, prompt injection is located at the input that carries the injected instruction and at the output it corrupts. Any element can be named, including a process or a model when the risk lies in how it works.

Motifs exist at two levels on the same architecture. A **general** motif is the architecture with the contexts the risk needs (if any). A **specific** motif keeps that architecture and adds an application context value; because a system that matches the specific motif also matches the general one, the specific motif can indicate a further, different risk (for example: an LLM inferring on supplied data indicates prompt injection; the same arrangement in the financial services domain also indicates unexplainable decisions).

Rules:

- Generalise. Keep only what the profiles have in common and what is needed for the risk to arise; drop incident-specific details.
- Choose element classes as specific as the shared evidence supports and no more specific: if the profiles show different kinds of model, use their common superclass.
- The kind of data is part of the element class (PersonalData and its subclasses, NonPersonalData), not a context. Keep a personal-data class when the risk depends on it, for example for a privacy risk; if the profiles use different personal-data classes, use their common superclass.
- Require an application context only when it is needed for the risk (for example a domain for a sector-specific risk); otherwise leave it out, so the motif applies more widely.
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
- `elements`: at most {max_elements} elements, each with an `id` (m1, m2, ...), a `class`, and a `label`: the element's role in the motif in two to four general words (for example "user prompt", "retrieved documents", "generated answer", "answer generation"). No product, model or company names; two elements of the same class must have different labels.
- `flows`: relations `{"from": <process element id>, "relation": "uses" | "produces", "to": <data or model element id>}`, or `{"from": <agent element id>, "relation": "participatedIn", "to": <process element id>}` for a person or organisation that takes part in a process (for example a human who reviews or approves an output).
- `contexts`: the application context values the motif requires (possibly none), each with `class`, `existing` and `value`.
- `manifests_at`: the ids of the elements where the risk is located (one to four). Name every element the profiles support, and no element they do not.
- `support`: the ids of the incidents (from the profiles above) that this motif describes.
- `confidence`: `high` | `medium` | `low`.
- `issues`: problems, assumptions and ontology gaps, as short sentences. An empty list when there are none.

Return the JSON object only.

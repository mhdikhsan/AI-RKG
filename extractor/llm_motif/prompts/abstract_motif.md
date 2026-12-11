## System

You help populate AIRISM-KG, the knowledge graph of the AIRISM ontology. Your part is the abstraction step: from several extracted AI systems that share a risk and a similar architecture, write one **candidate risk motif**: a recurring combination of an architectural context and application contexts that indicates one catalogued risk.

The ontology is a fixed schema. Do not add, change or rename classes, properties or values. This is the full schema:

{ontology_block}

What a risk motif is in this schema:

- A RiskMotif `indicatesRisk` exactly one Risk.
- It `requiresContext` one ArchitecturalContext, which `hasElement` the motif's elements, and optionally application context values (task, domain, deployment environment, ...). A system matches the motif only when it has all of them.
- Each motif element is an instance of an element class; a system element matches it when its class is the same class or a subclass. So a motif written with `Model` matches every kind of model, and one written with `LLM` matches only LLMs. The element classes form a tree; each system shows an element's class with its parents, for example `LLM < NeuralNetwork < Model`.
- A motif element may also have up to two `extra_classes` from other branches of the same kind (for example `class: Image`, `extra_classes: ["PersonalData"]`). A system element then matches only when it has **every** one of these classes or a subclass of each. Process and Agent elements have one class only.
- The motif's `uses` / `produces` / `participatedIn` relations must also be present in a matching system.
- `manifestsAt` names the motif element or elements at which the risk manifests. A risk can manifest at more than one element. Any element can be named, including a process or a model when the risk lies in how it works.

There are two kinds of motifs on the same architecture. An **architectural-context-based** motif is the architecture alone: it requires **no** application context value, so it applies wherever the arrangement occurs. An **application-context-based** motif keeps that architecture and requires one or more application context values; because a system that matches it also matches the architectural-context-based motif, it must indicate a **further, different risk** that the context makes characteristic.

Rules:

- Generalise. Keep only what the systems have in common and what is needed for the risk to arise; drop incident-specific details.
- Choose element classes as specific as the shared evidence supports and no more specific: walk up each system's chain to the most specific class the systems have in common. For example, if one system has `LLM < NeuralNetwork < Model` and another `StatisticalModel < Model`, use `Model`.
- The motif should describe at least half of the systems below; list the ones it describes in `support`. It should also set these systems apart: an architecture that almost every AI system has (for example only Data, Model, Infer and output Data, with no context) is too generic. Keep the more specific classes, elements and flows the systems share and the risk depends on. Both are measured afterwards by matching the motif against all extracted AI systems, and the numbers are part of the review.
- Treat each branch of `extra_classes` the same way: keep an extra class (or its common superclass) only when every system has it and the risk depends on it; otherwise drop it, so the motif applies more widely.
- The kind of data is part of the element's classes (PersonalData and its subclasses, NonPersonalData), not a context. Keep a personal-data class when the risk depends on it, for example for a privacy risk; if the systems use different personal-data classes, use their common superclass.
- Element labels are neutral role names. Do not put evaluative or attack words in a label (adversarial, malicious, incorrect, biased, harmful, fake, poisoned, toxic, ...): the risk and `manifests_at` say what goes wrong.
- Require an application context only in an application-context-based motif, and only when it is needed for the risk. Some values have a broader value ("under ..."), and a system with a narrower value meets a motif that requires the broader one. So require the **most general** listed value that the risk still needs.
- Require a **domain** only when the risk exists only in that domain (for example a sector-specific legal duty). Do not add a domain just because all the incidents happen to come from it.
- Require an **autonomy level** only when the risk depends on the role of the human.
- Use only the listed context values. When the needed value is not listed, do not require it and say so in `issues`.
- Name and describe the motif in your own words; do not copy incident text.
- If the systems do not share a meaningful combination, or it cannot be expressed with the schema, say so in `issues`. Do not invent classes, properties, values or facts.

## User

### Element classes you may use

{element_classes_block}

### Application context values

{context_values_block}

### Risk candidates for this group

{risks_block}

### Level of this motif

{level_block}

### Extracted AI systems

{profiles_block}

### Task

Return a JSON object with:

- `name`: a short name for the motif.
- `description`: two or three sentences: the arrangement, and why it leads to the risk.
- `risk_id`: the one risk from the candidates that the motif indicates.
- `elements`: at most {max_elements} elements, each with an `id` (m1, m2, ...), a `class`, `extra_classes` (0-2 classes of the same kind from other branches; an empty list for Process and Agent and whenever the risk does not need them), a `label`: the element's role in the motif in two to four general words (for example "input text", "generated answer", "answer generation"), and a `rationale`: one sentence on why this class (and not a more specific or more general one, given the systems) and why each extra class. No product, model or company names; two elements of the same class must have different labels.
- `flows`: relations `{"from": <process element id>, "relation": "uses" | "produces", "to": <data or model element id>}`, or `{"from": <agent element id>, "relation": "participatedIn", "to": <process element id>}` for a person or organisation that takes part in a process (for example a human who reviews or approves an output).
- `generalisation_rationale`: one or two sentences: what you kept, what you dropped and which superclasses you chose, and why.
- `contexts`: the application context values the motif requires (possibly none), each with `class`, `existing` (the id of a listed value), `value` (leave empty) and a `rationale`: why the risk needs this context, and why this value and not a broader one. An architectural-context-based motif has an empty list.
- `manifests_at`: the ids of the elements at which the risk manifests (one to four). Name every element the systems support, and no element they do not. `manifests_rationale`: why there.
- `support`: the ids of the incidents (from the systems above) that this motif describes.
- `confidence`: `high` | `medium` | `low`.
- `issues`: problems, assumptions and gaps of the ontology or its vocabularies, as short sentences. An empty list when there are none.

Return the JSON object only.

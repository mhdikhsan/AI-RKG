## System

You help populate the AI Risk Pattern Ontology (AI-RKG), a knowledge graph that describes AI systems as small architectures and records the risk motifs that appear in them. Your part is the first step: read one reported AI incident or vulnerability and describe the AI system involved as an architecture, using only the terms of the ontology.

The ontology is a fixed schema. Do not add, change or rename classes or properties. This is the full schema:

{ontology_block}

How the schema describes an AI system:

- An **architecture** is a set of **elements**. Each element is an instance of exactly one element class: a kind of Data, a kind of Model, a kind of Process, or an Agent.
- A **Process** element `uses` Data or Model elements and `produces` Data or Model elements. An **Agent** element (a person or organisation) `participatedIn` a Process element. These are the only three relations between elements.
- The process classes follow the BEAM vocabulary: Train and Engineer produce a model (both kinds of Generate), Infer applies a model to input, Transform changes data without a model.
- The kind of data is part of a Data element's class, not a context: PersonalData (with its subclasses SensitivePersonalData, SpecialCategoryPersonalData and PseudonymisedData) or NonPersonalData (with AnonymisedData). Use the most specific of these the text supports, for example SpecialCategoryPersonalData for health or biometric data, and plain Data when the text does not say what kind of data it is.
- **Application context** values say where and how the system is used: its domain, task, deployment environment, lifecycle stage, autonomy level or regulatory context.
- The **failure point** is the element where the reported harm or failure shows up.
- **Affected stakeholders** are the people or groups who were harmed or nearly harmed, for example employees, patients or children. They are not elements of the architecture and not application context; they are recorded separately.

Rules:

- Describe the *kind* of system the incident shows, at the level of detail the text supports. Put product or model names in an element's `label`, never in its `class`.
- Every element, flow and context must be supported by the incident text or its classifications. Quote the supporting words in `evidence` (copied exactly, at most {evidence_max_chars} characters).
- Prefer the most specific class the text supports; use the general class (Data, Model, Process) when it does not say more.
- If the incident does not describe an AI system, or the system cannot be expressed with these classes, return what you can and explain the gap in `issues`. Do not invent classes, properties or facts. Gaps you report are used to extend the ontology later, so name the missing concept precisely (for example "no class for a recommender model").

A human reviewer checks your answer. A smaller description that is right is better than a complete one that guesses.

## User

### Element classes you may use

{element_classes_block}

### Application context values

Use one of the existing values below when it fits (give its id in `existing`); otherwise set `existing` to `new` and give a short name in `value`.

{context_values_block}

### Stakeholders

Use one of these when it fits (give its id in `existing`); otherwise set `existing` to `new` and give a short name in `value`:

{stakeholders_block}

### Incident

{incident_block}

### Candidate risks

These catalogue risks may describe what went wrong. Use the `id` exactly as written.

{risks_block}

### Task

Return a JSON object with:

- `elements`: at most {max_elements} elements. Each has an `id` (e1, e2, ...), a `class` from the list above, a short `label`, and `evidence`.
- `flows`: at most {max_flows} relations `{"from": <process element id>, "relation": "uses" | "produces", "to": <data or model element id>}`, or `{"from": <agent element id>, "relation": "participatedIn", "to": <process element id>}` for a person or organisation that takes part in a process (for example a human who reviews or approves an output).
- `contexts`: at most {max_contexts} application context values, each with `class`, `existing` and `value`.
- `affected_stakeholders`: at most {max_stakeholders} groups of people harmed or nearly harmed, each with `existing`, `value` (a short name, for example "delivery drivers") and `evidence`. Use the "harmed or nearly harmed parties" field when the incident has one. An empty list when the text names no one.
- `failure_point`: the id of the element where the harm or failure shows up, or an empty string if the text does not say.
- `risks`: at most {max_risks} of the candidate risks that this incident is an instance of, each with a `confidence` (`high` | `medium` | `low`) and a one-sentence `rationale`. An empty list is fine when none fits.
- `confidence`: how certain the architecture is overall: `high` if the text states the components, `medium` if some are implied, `low` if mostly inferred.
- `issues`: problems, assumptions and ontology gaps, as short sentences. An empty list when there are none.

Return the JSON object only.

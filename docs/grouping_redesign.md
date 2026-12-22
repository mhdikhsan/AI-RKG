# Motif grouping: analysis and redesign proposal

Status: for discussion. Sections 1–7: analysis and proposals (2026-12-16). Section 8: re-run and
whole-system grouping, built as experimental code (2026-12-17); not yet part of the pipeline.
Date: 2026-12-17.
Names and paths are those of that time. Since 2026-12-22 `llm_motif` is `profile_kg/llm_profile/` (profile stage only) and the
grouping is in `profile_kg/grouping/`; `config.yaml`, `config_rerun.yaml` and the motif stages are in the tag
`paper-extraction-2026-12-17` under `extractor/llm_motif/`.
Scope: the **group** step of `profile_kg/llm_motif`, which sits between profiling and the LLM abstraction of motifs.

```
profile (1 LLM call per incident)
  → group      (no LLM; the topic of this document)
  → abstract   (1 LLM call per group → candidate motif)
  → check → evaluate → review → apply → KG
```

Data used: the 500-incident run of 2026-12-06 in `profile_kg/llm_motif/output/`, and the two
profiles of incident aiid-1014 from the report-text pilot (`docs/aiid_report_text_experiment.md`).
The run's profile answers (`profiles.jsonl`, `cache/`) are **not** in the repo. Only the logs,
`groups.csv`, `check.csv` and the review sheets are, so some points below are inferred from the
check results instead of read from the profiles directly.

---

## 1. How grouping works now

Code: `group_profiles()` (`stages.py:339`) and `shape_of()` (`stages.py:328`).

Each profile is put into a group by two keys:

1. **Top risk**: the single risk with the highest confidence. Ties are broken by list order.
2. **Shape**: the *set of element kinds*. Each element class is reduced with
   `GROUP_LEVEL = ("PersonalData", "Agent", "Model", "Process", "Data")`, where the first match wins.

There are two levels:

| Level | Key | Sent to the LLM when |
|---|---|---|
| Architectural | top risk + shape | ≥ 5 incidents (`min_support`) |
| Application | shape + one context (Domain, Task, DeploymentEnvironment, AutonomyLevel, RegulatoryContext) | ≥ 8 incidents, and different from the parent group |

Only the first `max_profiles_per_call: 8` members of a group are sent to the LLM (`stages.py:515`).

`GROUP_LEVEL` was added by Ikhsan (mhdikhsan) in commit `0ef2091` on 2026-12-03. Commit `01b5549`
on 2026-12-06 only changed the spacing. The only reasoning recorded is a docstring: PersonalData
comes first "so personal data stays apart even when PersonalData is an extra class". Nothing
explains why all process kinds are reduced to `Process`.

## 2. Problems found

### 2.1 The shape ignores flows

`shape_of` uses only the sorted set of element kinds. It ignores:
- the flows (`uses`, `produces`, `participatedIn`);
- how many elements of each kind there are;
- the finer classes: GenerativeModel and a classifier are both `Model`.

Flows are checked only *after* the motif is written, by `detect()` in `check.py:153`. It tests
classes and flow triples by containment, allowing superclasses, and then runs SHACL. So the
grouping and the check follow different rules.

### 2.2 The shape barely separates incidents

The 7 Dec run had 409 grouped profiles. There were only 11 distinct shapes, and two of them held
275 profiles:

| Shape | Profiles |
|---|---|
| Data,Model,Process | 178 |
| Agent,Data,Model,Process | 97 |
| Agent,Data,Model,PersonalData,Process | 49 |
| Data,Model,PersonalData,Process | 34 |
| (7 other shapes) | 51 |

The groups were therefore decided almost entirely by the top risk, which had 58 distinct values.
The consequences:
- 123 architectural groups, 66 of them with a single incident.
- Only 22 architectural groups (and 39 application groups) were large enough to send.
- Only **253 of the 409** profiles reached a motif.
- 5 motifs were rejected as too generic, matching 39–85% of all incidents. With a shape this
  coarse, the LLM falls back to a generic Data → Model → Process pattern.

### 2.3 All process kinds become `Process`

In the ontology, `ContentGeneration ⊑ Infer ⊑ Process` (`contexts.ttl:157`), and so are Prediction,
Ranking and Planning. `Train ⊑ Generate` and `Engineer ⊑ Generate`. `GROUP_LEVEL` has no Infer,
Generate or Transform, so the BEAM process kinds are lost in grouping. The motifs themselves keep
the full classes.

Note on BEAM terms: **Generate** in BEAM/Boxology means *producing a model* (Train, Engineer).
Producing content *from* a model is **Infer**. Content generation is therefore Infer, which is how
the ontology has it.

### 2.4 Only the first 8 members, in text order, reach the LLM

Members are sorted as strings, so `aiid-1014 … aiid-1331` come before `aiid-147`, `aiid-299` and so
on. For M-0006 (25 members) the LLM saw only `1014, 1023, 1127, 1165, 1262, 1314, 1329, 1331`. The
other 17 had no influence on the motif. This also pushes the selection toward recent (high-numbered)
incidents.

### 2.5 One risk per incident decides the group

Profiles may list up to 3 risks, but only the top one is used. Structurally identical systems end
up in different groups when their top risks differ.

## 3. Worked example: M-0006

M-0006 is both a **group** and the **motif** made from it. The ID is assigned to the group (hash
`m84580f0618`), and the motif keeps it.

```
group (25) → 8 sent to the LLM → motif support 7 → check matches 30 → accepted by the reviewer → KG
```

- **Group:** top risk `atlas-nonconsensual-use`, shape `Agent,Data,Model,PersonalData,Process`,
  25 incidents (6 aiid-gmf, 19 aiid-nogmf).
- **Motif:** "Generative synthesis from a person's likeness".
  ```
  m1 PersonalData [!] ─uses─┐
  m2 GenerativeModel ─uses──┤
                            ▼
        m3 ContentGeneration ◄─participatedIn─ m5 Agent
                            │ produces
                            ▼
        m4 GeneratedContent [!]
  ```
  `[!]` marks where the risk shows up (`manifestsAt` m1, m4). The LLM excluded aiid-1165 from the
  support: "its generation starts from a text prompt and no personal data input is modelled".
- **Application groups under it:**

  | ID | Context | Risk | Review |
  |---|---|---|---|
  | M-0024 | DeploymentEnvironment=virtual_environment | MIT 4.3 | rejected |
  | M-0025 | Domain=media | MIT 3.1 | rejected |
  | M-0026 | Task=face_recognition | MIT 1.3 | accepted |
  | M-0027 | Task=image_generation | MIT 4.3 | rejected |
  | M-0028 | Task=video_generation | MIT 4.3 | rejected |

  M-0024, M-0027 and M-0028 have the **same architecture** as M-0006 but a different risk. The
  reviewer rejected them with the comment: "Same generative architecture carries several risks;
  this risk depends on the actor's intent, which the architecture cannot express."

### 3.1 Group membership against the flow pattern

The group members were compared with the incidents the M-0006 flow pattern matched in the check:

| | Count | Incidents |
|---|---|---|
| In the group and with the flow pattern | 20 of 25 | 1014, 1023, 1127, 1262, 1314, 1329, 1331, 1405, 1429, 147, 1518, 1553, 1623, 1708, 1755, 299, 610, 664, 772, 806 |
| In the group, without the flow pattern | 5 | 1165, 1458, 198, 632, 641 |
| With the flow pattern, outside the group | 10 | 1264, 1388, 1448, 1454, 1502, 1648, 627, 658, 893, 973 |

- **The 5 without the pattern are all deepfakes too.** Examples: 1165 Grok/Taylor Swift,
  632 Taylor Swift, 641 Bobbi Althoff, 198 Zelensky. Their profiles put the real person only in
  the **output**, or model the input as a text prompt. The architecture is the same; the
  *modelling* differs.
- **The 10 outside the group have the pattern but another top risk.** Examples: 973, voice
  cloning in a grandparent scam (likely fraud, MIT 4.3); 1264, a campaign deepfake.

So the two dimensions conflict:
- **Grouping by risk** splits structurally identical systems (the 10).
- **Grouping by flows** would split identical situations that were modelled inconsistently (the 5).

## 4. Modelling a depicted person

- **aiid-1014:** a photo of a girl is uploaded, and the app generates a fake nude image of her.
  The input is a photo (PersonalData).
- **aiid-1165:** a text prompt "Taylor Swift …" goes in, and Grok generates a nude image of her.
  No photo is involved; the likeness comes from the training data.

Forcing a PersonalData *input* onto 1165 would record something false. The options:

| Option | 1014 | 1165 | Same flow? |
|---|---|---|---|
| a) The likeness is where it really comes from | photo → generation | training data → model | No |
| b) Mark the **output** as PersonalData | fake image (PersonalData) | fake image (PersonalData) | Yes |
| c) Both: the real input where there is one, and the output always marked PersonalData | photo → … → fake image (PersonalData) | prompt → … → fake image (PersonalData) | Yes, on the shared part |

**Recommendation: option C.** At the BEAM level, both inputs are `Data` (photo or prompt), so
both incidents give:

```
Data ─uses─► Infer ─produces─► Data[PersonalData]
Model[GenerativeModel] ─uses─► Infer
Agent ─participatedIn─► Infer
```

This needs a modelling rule in the profile prompt, so that every incident is extracted the same way.

## 5. Proposal: flow signatures and a hierarchy by containment

### 5.1 Each workflow as TTL

`systems_graph()` (`check.py:188`, CLI `export-systems`) already writes every profile as
AISystem → AIWorkflow → ArchitecturalContext → elements, with flows and contexts as real triples.
Example for aiid-1014 (pilot run B):

```turtle
<system/aiid-1014> a ak:AISystem ;
    ak:hasDomain ak:education ; ak:hasDeploymentEnvironment ak:virtual_environment ;
    ak:hasWorkflow <system/aiid-1014/workflow> ;
    rdfs:comment "reported risk: atlas-nonconsensual-use (high)", "reported risk: mit-ai-risk-subdomain-4.3 (high)" .
<system/aiid-1014/workflow> a ak:AIWorkflow ; ak:hasTask ak:image_generation ;
    ak:hasArchitecturalContext <system/aiid-1014/architecture> .
<…/e1> a ak:PersonalData, ak:Image, ak:UserInput ; rdfs:label "photo of a person"@en .
<…/e2> a ak:GenerativeModel .
<…/e3> a ak:ContentGeneration ; ak:uses <…/e1>, <…/e2> ; ak:produces <…/e4> .
<…/e4> a ak:GeneratedContent, ak:Image .
<…/e5> a ak:Agent ; ak:participatedIn <…/e3> .
```

What the export lacks today:
1. **Risks are only comments.** They should be real links to `ak:Risk`, with the confidence, for
   example `workflow → beamr:hasRisk → risk`.
2. **The failure point is missing.** The profile records it (e4 for 1014), but it is not exported.
3. **The export isn't part of the pipeline,** and grouping reads JSON rather than the graph.

### 5.2 Flow signature

Each element is reduced to a BEAM anchor plus a few markers (section 6), and each flow becomes
a triple. Prototype on the two 1014 profiles:

| A (summary only) | B (summary + report) |
|---|---|
| Infer uses Data[PersonalData] | Infer uses Data[PersonalData] |
| Infer uses Model[GenerativeModel] | Infer uses Model[GenerativeModel] |
| Infer produces Data | Infer produces Data |
| Agent participatedIn Infer | Agent participatedIn Infer |
| Transform uses Data | |
| Transform produces Data | |
| Agent participatedIn Transform | |

Both profiles describe the same incident, but A has an extra WhatsApp step. **Grouping on identical
signatures would be too strict**; what counts is that B's signature is *contained in* A's.

### 5.3 Group hierarchy

> **Superseded** by whole-system grouping (section 8.2): workflows are compared as a whole, not as
> mined sets of triples.

| Level | Group | Members |
|---|---|---|
| **L1 structure** | a set of flow triples | every incident whose signature contains the set |
| **L2 structure + risk** | an L1 group split by risk | members naming that risk, using **all** of their up to 3 risks |
| **L3 structure + risk + context** | an L2 group plus one application context | members who also have that context |

- **L1 groups** come from frequent pattern mining over the triple sets: every set shared by at
  least `min_support` incidents. A smaller set is the parent of a larger one, so the hierarchy
  follows from the data.
- **Same rule as the check:** containment is also how `detect()` tests motifs.
- **Too-generic sets** (> 30% of incidents) stay in the tree as internal nodes but are not sent to
  the LLM.
- **Sampling:** a random sample (with the run seed) or the most typical members, instead of text
  order.
- **Downstream compatibility:** L2 groups still have exactly one risk, so abstract, check and review
  keep working.
- **One structure, several risks:** an L1 structure carries all the risks of its members, with
  frequencies. This matches the reviewer's comments on M-0024/27/28, and BEAM's view of a structure
  as a risk source for several risks.

**Known limitation:** a set of triples loses some connectivity (two separate Infer steps look like
one). The SHACL check still verifies the exact graph afterwards.

## 6. Group level derived from the risk catalogue, anchored on BEAM

### 6.1 What the catalogue provides

**IBM Risk Atlas (99 risks).** The Nexus source (`sources/nexus/knowledge_graph/risk_atlas_data.yaml`)
has two fields that `stage.py` drops:

`risk_type`, where in the workflow the risk arises:

| `risk_type` | Count | BEAM location | Examples |
|---|---|---|---|
| `training-data` | 17 | Data –uses→ **Train** | Data poisoning, Data bias, Personal information in data, Uncertain data provenance |
| `inference` | 18 | Data –uses→ **Infer** (input/prompt side) | Prompt injection, Jailbreaking, Personal information in prompt, Extraction attack |
| `output` | 21 | **Infer** –produces→ Data | Hallucination, Nonconsensual use, Harmful code generation, Exposing personal information |
| `agentic` | 22 | **Agent** (AI) in actions or tools | Function calling hallucination, Unauthorized use, Misaligned actions |
| `non-technical` | 21 | none: governance or society | Impact on jobs, Legal accountability, Lack of transparency |

`descriptor`, which kind of AI makes the risk specific or larger:

| Descriptor | Risks |
|---|---|
| generative AI (specific or amplified) | 62 |
| agentic AI (specific or amplified) | 22 |
| synthetic data (specific or amplified) | 21 |
| traditional risk of AI | 11 |

**MIT (24 subdomains):** a description only, with no location field. The MIT causal facets
(Entity: Human/AI, Timing: pre/post deployment, Intent) exist only per incident (`mit_entity`,
`mit_timing`, `mit_intent` in `incidents.csv`). Timing roughly separates Train from Infer, and
Entity separates a human agent from an AI agent.

**OWASP LLM Top 10 (10):** the Nexus source has names only, with empty descriptions. The titles are
specific enough to place by hand.

### 6.2 Findings

1. **The position of Data is already expressed by the flows.** IBM's training-data, inference and
   output types are *flow positions* (Data –uses→ Train, Data –uses→ Infer, Infer –produces→ Data),
   not data classes. A flow signature on BEAM anchors expresses them without extra markers, so
   TrainingData, UserInput and Output are **not** needed as group-level markers.
2. **Markers are only needed for content the flow can't show:**

| BEAM anchor | Marker | Evidence from the catalogue | In the ontology? |
|---|---|---|---|
| Data | **PersonalData** (including Sensitive) | IBM privacy group (9), "personal information in data/prompt", reidentification; MIT 2.1; OWASP LLM02 | yes |
| Data | **ConfidentialData / IP data** | IBM intellectual-property group (6), "confidential data in prompt", "revealing confidential information"; OWASP LLM02 | **no**: only `Credential` exists |
| Data | **SystemPrompt** | OWASP LLM07; IBM "Prompt leaking" | yes |
| Data | **RetrievedContext / KnowledgeSource** | OWASP LLM08 | yes |
| Model | **GenerativeModel** | descriptor "generative AI" on 62 IBM risks | yes |
| Model | **PretrainedModel** (third-party) | OWASP LLM03; IBM "Uncertain data provenance" | yes |
| Agent | **AIAgent** as opposed to a human agent | IBM agentic (22); MIT 7.1, 7.6; OWASP LLM06 | **no**: `Agent` has no subclasses |
| Transform | **ToolInvocation** | IBM agentic (function calling, external resources); OWASP LLM05, LLM06 | yes |
| Transform | **Retrieval** | OWASP LLM08 | yes |

3. **Synthetic data needs no marker:** it is the flow Infer –produces→ Data –uses→ Train.
4. **Kept out of the group level:**
   - **Non-technical risks** (21 IBM, MIT 6.x, parts of 7.x): they have no architectural location,
     so they belong to the application contexts (Domain, RegulatoryContext).
   - **Attacker or adversary** (about 22 risks mention one): this is intent or a role, not
     architecture. It fits better as a stakeholder or role, or MIT `mit_intent`.

### 6.3 Proposed group level

First version. The simplified version in section 6.6 is preferred.

```
anchors (BEAM): Agent · Data · Model · Train · Engineer · Infer · Transform
markers:        Data[PersonalData | ConfidentialData* | SystemPrompt | RetrievedContext]
                Model[GenerativeModel | PretrainedModel]
                Agent[AIAgent*]
                Transform[ToolInvocation | Retrieval]
                (* = new class needed in the ontology)
```

### 6.4 The group level as a hierarchy

The proposed group level drawn over the current element classes. Legend:

- **■** a BEAM anchor, kept in the signature
- **◆** a marker, kept and shown as `Anchor[Marker]`
- **·** reduced to its anchor
- **✚** a new class, to be added to the ontology

```
Element
│
├── ■ Agent
│   └── ✚ AIAgent ◆                       (IBM agentic 22, MIT 7.1/7.6, OWASP LLM06)
│
├── ■ Data
│   ├── ◆ PersonalData                    (privacy 9, MIT 2.1, OWASP LLM02)
│   │   ├── · PseudonymisedData
│   │   └── · SensitivePersonalData
│   │       └── · SpecialCategoryPersonalData
│   ├── ✚ ConfidentialData ◆              (IBM IP group 6, confidential data; OWASP LLM02)
│   │   └── · Credential                  (moved here from Data)
│   ├── ◆ SystemPrompt                    (OWASP LLM07, IBM Prompt leaking)
│   ├── ◆ RetrievedContext                (OWASP LLM08)
│   ├── ◆ KnowledgeSource                 (OWASP LLM08)
│   ├── · TrainingData                    ┐
│   ├── · ExternalData                    │ the flow position already says this:
│   │   └── · UserInput                   │  Data ─uses→ Train   = training data
│   ├── · Output                          │  Data ─uses→ Infer   = input / prompt
│   │   ├── · GeneratedContent            │  Infer ─produces→ Data = output
│   │   └── · PredictionResult            ┘
│   ├── · NonPersonalData
│   │   └── · AnonymisedData
│   └── · Text · Image · Audio · Video · TimeSeries   (modality, not risk-relevant)
│
├── ■ Model
│   ├── ◆ GenerativeModel                 (IBM "generative AI" descriptor, 62 risks)
│   ├── ◆ PretrainedModel                 (OWASP LLM03 supply chain, IBM data provenance)
│   ├── · NeuralNetwork
│   │   └── · LLM
│   ├── · RankingModel
│   ├── · SemanticModel
│   └── · StatisticalModel
│
└── Process                                (no longer an anchor itself)
    ├── Generate                           (BEAM: producing a model)
    │   ├── ■ Train                        (IBM training-data 17)
    │   └── ■ Engineer
    ├── ■ Infer                            (IBM inference 18 + output 21)
    │   └── · ContentGeneration · Prediction · Ranking · Planning · Guardrail
    └── ■ Transform
        ├── ◆ ToolInvocation               (IBM agentic, OWASP LLM05/06)
        ├── ◆ Retrieval                    (OWASP LLM08)
        ├── · Preprocessing
        ├── · Pseudonymisation
        └── · Redaction
            └── · Anonymisation
```

aiid-1014 read at this level:

```
Data[PersonalData]      ─uses─────────►  Infer  ─produces─►  Data   (option C: Data[PersonalData])
Model[GenerativeModel]  ─uses─────────►  Infer
Agent                   ─participatedIn►  Infer
```

Points to discuss:

1. **Process is no longer an anchor.** Train, Engineer, Infer and Transform take its place, so the
   BEAM process kinds stay visible. An element typed only as `Process` still falls back to `Process`.
2. **Several markers on one element** are all kept, e.g. `Data[PersonalData,SystemPrompt]`. When a
   class and its subclass both match, only the most specific marker is kept, so
   `SpecialCategoryPersonalData` counts as `PersonalData`.
3. **Two uncertain placements:**
   - Should `Credential` move under the new `ConfidentialData`?
   - Should `Guardrail` stay a plain Infer, or become a marker? Only 2 risks mention filtering.
4. **Classes reduced to their anchor** (modality, model types, Infer subtypes) become visible again
   only when an L2 or L3 group is refined, or in the motif the LLM writes.

### 6.5 Making the markers reproducible

Keep the markers in `config.yaml`, not in code. To make them reproducible from the catalogue:
1. Stage IBM `risk_type` and `descriptor` into `risks.csv`.
2. Add a small hand-made table that places the 24 MIT and 10 OWASP risks on the same BEAM anchors.
3. Generate the markers from those columns.

Each risk then also carries its BEAM location in the KG. That makes it possible to check whether a
motif's `manifestsAt` element fits the location its risk claims.

**Limits:** the keyword evidence comes from regex matching on short risk texts (IBM median 25
words), so it is approximate. The `risk_type` and `descriptor` counts are exact.

### 6.6 Simplified group level (preferred)

The Data branch of 6.4 can be reduced to one anchor and two markers. SystemPrompt counts as
ConfidentialData, because its risks (OWASP LLM07, IBM Prompt leaking) are about confidential
instructions leaking. RetrievedContext and KnowledgeSource are covered by `Transform[Retrieval]`.
The position classes (TrainingData, UserInput, Output …) follow from the flow, and modality and
NonPersonalData are the default `Data`. That gives **7 anchors + 6 markers**:

```
Element
│
├── ■ Agent                                   ≡ beam:Agent
│   └── ◆ AIAgent ✚                           IBM agentic (22), MIT 7.1 / 7.6, OWASP LLM06
│
├── ■ Data                                    ≡ beam:Data
│   ├── ◆ PersonalData                        IBM privacy (9), MIT 2.1, OWASP LLM02
│   └── ◆ ConfidentialData ✚                  IBM IP (6), confidential data, Prompt leaking;
│                                             OWASP LLM02, LLM07   (absorbs Credential, SystemPrompt)
│
├── ■ Model                                   ≡ beam:Model
│   ├── ◆ GenerativeModel                     IBM "generative AI" descriptor (62)
│   └── ◆ PretrainedModel   (optional)        OWASP LLM03, IBM Uncertain data provenance
│
└── Process                                   ≡ beam:Process   (fallback only)
    ├── Generate                              ⊑ beam:Generate  (producing a model)
    │   ├── ■ Train                           ≡ beam:Train     IBM training-data (17)
    │   └── ■ Engineer                        ⊑ beam:Engineer
    ├── ■ Infer                               ≡ beam:Infer     IBM inference (18) + output (21)
    └── ■ Transform                           ≡ beam:Transform
        ├── ◆ ToolInvocation                  IBM agentic, OWASP LLM05 / LLM06
        └── ◆ Retrieval                       OWASP LLM08   (covers KnowledgeSource, RetrievedContext)
```

The data position comes from the flow, not from a marker:

```
Data ─uses→ Train            = training data      (IBM training-data)
Data ─uses→ Infer            = input / prompt     (IBM inference)
Infer ─produces→ Data        = output             (IBM output)
Agent[AIAgent] ─participatedIn→ Transform[ToolInvocation]   = agentic action   (IBM agentic)
```

The anchors and how they connect (Boxology pattern):

| Anchor | BEAM | What it covers |
|---|---|---|
| Agent | ≡ `beam:Agent` | people or AI agents taking part in a process |
| Data | ≡ `beam:Data` | every input, output, prompt, training set or retrieved document |
| Model | ≡ `beam:Model` | any model (statistical, semantic, neural, LLM) |
| Train | ≡ `beam:Train` | learning a model from data |
| Engineer | ⊑ `beam:Engineer` | building a model by hand (rules, ontology) |
| Infer | ≡ `beam:Infer` | applying a model to produce data (prediction, generation, ranking, planning) |
| Transform | ≡ `beam:Transform` | data-to-data steps without a model (preprocessing, retrieval, tool calls) |

The alignments (≡, ⊑) are those of `ontology_beam/airkg.ttl`, which is not the live ontology. The
same AIRKG classes exist in `ontology/new_design/`, so grouping can use them without that alignment.

Trade-off: the group no longer separates a system-prompt leak from other confidential data, or a
retrieved document from other input. Those differences come back in L2/L3 refinement and in the
motif, which keeps the fine classes. This is a grouping view only: the ontology keeps all its
classes (except for the new `ConfidentialData`, with `Credential` under it).

## 7. Application context and non-technical risks

The architectural group level does not cover risks that have no place in a workflow: IBM's 21
`non-technical` risks, and MIT 3.2, 5.1–5.2, 6.1–6.6, 7.4–7.5. These depend on the application
context.

### 7.1 The application contexts we have

All are controlled vocabularies in `ontology/new_design/contexts.ttl`:

| Dimension | Attached to | Values | Hierarchy (`skos:broader`) | Aligned to | Grouping nodes |
|---|---|---|---|---|---|
| Domain | AISystem | 29 | 27 of 29 | DPV legal/EU (9), EU AI Act Annex III, economic sectors | `ai_act_area`, `economic_sector` |
| Task | AIWorkflow | 29 | 20 of 29 | DPV / DPV-AI (23) | — |
| AutonomyLevel | AIWorkflow | 11 | 7 of 11 | DPV (7), OECD classification framework | — |
| DeploymentEnvironment | AISystem | 8 | 6 of 8 | DPV (5) | — |
| LifecycleStage | AIWorkflow | 6 | **none** (flat) | DPV (6) | — |
| RegulatoryContext | AISystem | 2 | **none** (flat) | DPV legal (2) | — |
| Stakeholder | via `Risk affects` | 15 | 13 of 15 | DPV / DPV-TECH, ISO/IEC 22989 roles | `ai_role`, `affected_group` |

Top-level values:
- **Domain:** `ai_act_area` (education, employment, justice, law_enforcement, migration_and_border_control,
  critical_infrastructure, democratic_processes, essential_services) and `economic_sector` (healthcare,
  financial_services, media, arts_and_entertainment …).
- **Task:** generation_and_transformation, perception_and_recognition, personalisation_and_profiling,
  interaction_and_dialogue, prediction_and_forecasting, decision_optimisation_and_control,
  retrieval_and_ranking, anomaly_and_event_detection, reasoning_with_knowledge_structures.
- **AutonomyLevel:** no / low / medium / high action autonomy.
- **DeploymentEnvironment:** physical_environment, virtual_environment.

### 7.2 How they are used now

| Dimension | Extracted in the profile? | Used in grouping? | 7 Dec run: groups / sent |
|---|---|---|---|
| Domain | yes | yes | 105 / 10 |
| Task | yes | yes | 88 / 13 |
| DeploymentEnvironment | yes | yes | 44 / 10 |
| AutonomyLevel | yes | yes | 29 / 6 |
| RegulatoryContext | yes | yes | 8 / 0 |
| LifecycleStage | yes (the schema offers every ApplicationContext subclass) | **no**: missing from `application_context_classes` (`config.yaml:45`) | — |
| Stakeholder | yes, as `affected_stakeholders` (up to 4) | **no**: only used afterwards, to propose "risk affects stakeholder" links (`affects: min_support 5`) | — |

- **At extraction:** the profile schema gives the values as an enum plus `"new"` (`fill_schema`,
  `core.py:247`). New values need support in at least 5 incidents and go to review. Grouping nodes
  (description starting with "Grouping node", `core.py:127–131`) may not be chosen.
- **At grouping** (`stages.py:363–387`): the key is shape + **one** exact value, e.g.
  `Task=image_generation`. Dimensions are never combined, and values are **not** rolled up through
  `skos:broader` (`profile_contexts`, `stages.py:336`). The risk is attached afterwards as the most
  common top risk of the members.
- **At checking:** broader values *are* added (`with_ancestors` in `check.py`), so grouping and the
  check again follow different rules.
- Result: 274 application groups, **235 below the minimum of 8**. The LLM did generalise upward when
  writing motifs (M-0028 was grouped on `video_generation`, and the motif requires
  `content_generation`), but the grouping did not.

**There is no grouping level for contexts.** The architectural side has `GROUP_LEVEL`; the context
side has no defined set of values at which to group. The grouping nodes do the opposite: they are
values grouping can never see.

### 7.3 Non-technical risks against the dimensions

| Risk | Catalogue | Context that makes it visible | Covered today? |
|---|---|---|---|
| Impact on education: bypassing learning, plagiarism | IBM | Domain=education + Stakeholder=student | ✓ |
| Impact on jobs (and AI agents' impact on jobs); increased inequality and decline in employment quality | IBM, MIT 6.2 | AutonomyLevel=high + Stakeholder=employee | ✓ |
| AI agents' impact on human agency; loss of agency; overreliance | IBM, MIT 5.2, 5.1 | AutonomyLevel + Stakeholder=ai_user | ✓ |
| Impact on affected communities; exclusion | IBM | Stakeholder=affected_group / vulnerable_person | ✓ |
| Impact on cultural diversity; economic and cultural devaluation of human effort | IBM, MIT 6.3 | Domain=arts_and_entertainment / media + Task=content_generation | ✓ |
| Human exploitation (e.g. underpaid data labellers) | IBM | LifecycleStage=development + a data worker stakeholder | ✗ no such stakeholder |
| Legal accountability | IBM | RegulatoryContext + Stakeholder=ai_deployer | partly |
| Model usage rights restrictions; generated content ownership and IP | IBM | RegulatoryContext = copyright / licence terms | ✗ only eu_ai_act, gdpr |
| Impact on the environment; environmental harm | IBM, MIT 6.6 | scale of training and operation | ✗ |
| Pollution of the information ecosystem; disinformation at scale; power centralization | MIT 3.2, 4.1, 6.1 | scale or reach (many users, public) | ✗ |
| Incorrect / unrepresentative risk testing; lack of testing diversity; incomplete usage definition; lack of model, data or system transparency; lack of domain expertise; temporal gap | IBM governance (10), MIT 7.4 | LifecycleStage + a missing organisational mitigation | partly (LifecycleStage not used) |
| Competitive dynamics; governance failure; AI welfare | MIT 6.4, 6.5, 7.5 | none: ecosystem-level, not one system | out of scope |

Findings:
1. **About half fit the existing dimensions** (education, jobs, agency, communities, culture),
   provided Stakeholder counts as a grouping dimension.
2. **LifecycleStage should be added to grouping.** The governance risks and human exploitation
   depend on it.
3. **Governance risks (10) are a different kind of risk.** They describe a missing practice
   (testing, documentation), not a property of the system. The natural link is to
   `OrganisationalMitigation`: the risk shows up when a mitigation is absent. Incident reports
   rarely say this outright, so few motifs are expected here.
4. **Gaps:** a **Scale / reach** dimension (e.g. `individual → organisation → public_at_scale`);
   RegulatoryContext values `copyright_law` and `licence_terms`; a `data_worker` stakeholder.
5. **Out of scope:** MIT 6.4, 6.5 and 7.5 are about the whole AI ecosystem.
6. **Task overlaps with the architecture.** `image_generation` is roughly
   Infer + Model[GenerativeModel] producing Data, so with flow signatures Task adds little at the
   top levels; its finer values are more useful as markers.

### 7.4 Proposed application group level

The same anchor-and-marker idea: group at an **anchor level** per dimension, refine with **markers**
(specific values a risk depends on). Each incident counts at its own value **and at every broader
value up to the anchor**, the same containment rule as the flow signatures.

```
ApplicationContext
├── ■ Domain            ◆ ai_act_area children (education, employment, justice, law_enforcement, …)
│                       ◆ arts_and_entertainment, media
├── ■ Task              (top level only: generation_and_transformation, perception_and_recognition, …)
├── ■ AutonomyLevel     ◆ high_action_autonomy
├── ■ DeploymentEnvironment
├── ■ LifecycleStage    ◆ development, operation                        (added to grouping)
├── ■ RegulatoryContext ◆ gdpr, eu_ai_act, copyright_law ✚, licence_terms ✚
├── ■ Stakeholder       ◆ student, employee, ai_user, affected_group, vulnerable_person,
│                         data_worker ✚                                  (made a grouping dimension)
└── ■ Scale ✚           ◆ public_at_scale ✚                              (new dimension)
```

| Dimension | Anchor level (group here) | Markers (refine here) |
|---|---|---|
| Domain | `ai_act_area` and `economic_sector` children | Annex III areas (education, employment, justice …), arts_and_entertainment, media |
| Task | top-level values | specific tasks, if needed |
| AutonomyLevel | no / low / medium / high action autonomy | high_action_autonomy |
| DeploymentEnvironment | physical / virtual | public_physical_space, public_website |
| LifecycleStage | the 6 values (flat) | development, operation |
| RegulatoryContext | the values (flat; to be extended) | copyright_law ✚, licence_terms ✚ |
| Stakeholder | `ai_role` and `affected_group` children | vulnerable_person, child, data_worker ✚ |
| Scale ✚ | individual / organisation / public_at_scale | public_at_scale |

The anchor level can be written in the ontology (e.g. a flag on the values) or in `config.yaml`.

Two cheap improvements need no new ontology terms:
1. Roll each context value up through `skos:broader` when grouping.
2. Add LifecycleStage and Stakeholder to the grouping dimensions.

## 8. Results: re-run and whole-system grouping (2026-12-17)

This section reports what was built and run after sections 1–7 were written. It replaces the
triple-set proposal of section 5.3 with **whole-system grouping**: each incident's workflow is
lifted and compared as a whole, and nothing is mined from inside a workflow.

### 8.1 Re-run of the profile stage

All 500 incidents of the 7 Dec sample were profiled again with Claude Haiku 5.5
(`profile_kg/llm_motif/config_rerun.yaml`, output in `output_rerun_20261217/`).

Changes to the profile step:

| Change | Where |
|---|---|
| **Every Infer uses at least one Data and one Model**; a missing one is added as an implied element (`input (unspecified)`, `model (unspecified)`) with empty evidence. A step without a model is a Transform. | prompt + validator (`check_structure`, profiles only) |
| **Depicted people are personal data** (option C, section 4): generated content showing a real, identifiable person is marked PersonalData. | prompt |
| **MIT classification shown** for the 353 MIT-labelled incidents: domain, subdomain, causal entity, intent and timing, with a note on what they imply (Human/Intentional → an Agent; Pre-deployment → a Train or Engineer step). | prompt + `stages.py` (`mit_rows`) |
| **Candidates:** 20 IBM/OWASP risks by TF-IDF, plus the incident's MIT subdomain, or the top 4 MIT subdomains when it has none. | `stages.py` (`build_risk_shortlist`) |
| **Up to 5 risks per profile** (was 3). | config |
| **Task optional** (at most one), as in `shapes.ttl`. The prompt still asks for one. | validator |
| **Domain fix:** a value under two branches (e.g. `education`) may be listed once per branch. | validator |

Results:

| | 7 Dec | 17 Dec |
|---|---|---|
| Incidents profiled | 493 | **500** (11 skipped on the first pass, all passed on a retry) |
| Cost | about $1.78 | **about $2.02** (9.8M input, 2.1M output tokens) |
| Catalogue risks named at least once | 68 | **100** (IBM 73, MIT 22, OWASP 5) |
| Catalogue risks never named | 65 | 33 (IBM 26, OWASP 5, MIT 2) |
| Risks named in 2 or more profiles | | 80 |

- **Risks per profile:** 0 → 5, 1 → 58, 2 → 175, 3 → 198, 4 → 60, 5 → 4.
- **Implied elements:** 245 elements in 204 profiles.
- **The MIT label is always accepted:** all 353 labelled profiles name it. The model repeats the
  label rather than checking it. **This run can't be used for `llm-motif evaluate`**: the test
  incidents also saw their MIT label (`mit_hold_out_test: false`).
- **Gaps:** 6 profiles have no Task. 2 profiles have **no elements at all** (aiid-1318,
  aiid-1709), and the validator accepts them.

- **Reproducibility fix (2026-12-17):** names of existing context and stakeholder values were
  filled only for fresh API answers, so a cached answer kept an empty `value`. The filling now runs in
  the normalise step for every answer (`normalise_answer` in `core.py`). `profiles.jsonl` was rebuilt
  by a cache-only replay (400 names filled in 117 profiles; the old file is
  `profiles_before_name_fix.jsonl`); the grouping output is unchanged. To reproduce the run without
  API calls: `llm-motif --config config_rerun.yaml --per-source aiid-gmf=200 --per-source
  aiid-nogmf=200 --per-source avid=100 --replay run --stage profile` (the sample is set by the flags).

### 8.2 Whole-system grouping

Code: `profile_kg/grouping/whole_system.py` (with `graph_pattern.py` and
`application.py`). It is not wired into `llm-motif run`; it runs from
`docs/experiments/group_whole_system_example.py`. No LLM calls.

1. **Lift each profile as a whole.**
   - *Architecture:* the full workflow graph, each element reduced to its BEAM anchor plus markers
     (`Data[PersonalData]`, `Model[GenerativeModel]`, `Transform[ToolInvocation]` …).
   - *Application:* the set of stated context values over all dimensions, stakeholders included.
   - *Combination:* both.
2. **Merge twins.** Elements with the same label and exactly the same connections (two
   `Data[PersonalData]` inputs of one Infer) become one. How many inputs a profile lists is
   wording, not structure. Elements with different labels, or used by different steps, stay
   separate. This affects 51 profiles.
3. **Each distinct lifted system is a pattern.** The profiles that lift to it are its **explicit**
   incidents.
4. **Members:** every profile that contains the pattern whole.
   - *Architecture:* the pattern's graph maps one-to-one into the profile's graph, with the same or
     a more specific label (`Data` fits `Data[PersonalData]`), and every edge present.
   - *Application:* every value of the pattern is in the profile, as the same value or a narrower one.
   - Members that are not explicit are **contained**: bigger workflows that include the pattern.
5. **A pattern qualifies with at least 2 members.** Empty descriptions define no pattern.
6. **Risks: every risk an explicit incident names, even a single one.** Each risk is shown with
   its explicit and contained counts. A risk that only contained members name is not attached,
   so a pattern's risk always comes from an incident that shows the pattern itself (the AR-008
   problem of the first trial).
7. **Hierarchy:** a pattern's parents are the more general patterns contained in it.

Settings tried and set aside:
- *Minimum 3 incidents per risk:* 52 risks in groups.
- *Explicit-only groups* (only defining profiles count): 49 risks, and strong patterns with one
  defining profile disappear.
- *No "too generic" cut-off:* the generic patterns stay, and the explicit/contained split shows
  which of their risks are their own.

### 8.3 Results

| Branch | Patterns (≥ 2 members) | Pattern–risk rows | Risks covered | Rows with ≥ 2 explicit incidents | Rows with a single incident |
|---|---|---|---|---|---|
| Architecture | 85 | 558 | **98** (IBM 71, MIT 22, OWASP 5) | 192 | 209 |
| Application | 153 | 466 | 75 | 57 | 228 |
| Combination | 109 | 313 | 61 | 36 | 153 |

- **Coverage:** 98 of the 100 risks the profiles name, and 40 risks with a *specific* group
  (lift ≥ 3 with at least 3 incidents; lift = the risk's share among members against its share
  in all 500 profiles).
- **The architecture branch carries almost all coverage.** Application and combination add
  little; their patterns are mostly single incidents.
- **aiid-1014** lifts to AR-030 `Data[Pers], Model[Gen] → Infer⟨Agent⟩ → Data[Pers]`: 9
  explicit and 8 contained incidents; nonconsensual-use 8 explicit / 8 contained.

Main architecture patterns (explicit / contained incidents per risk; * = specific):

| Family | Pattern | Explicit / members | Risks (explicit / contained) |
|---|---|---|---|
| Generic | AR-001 `Data, Model → Infer → Data` | 47 / 470 | **MIT 7.3 25 / 71**, MIT 1.1 6 / 33, decision-bias 6 / 41 |
| Generic, generative | AR-002 `Data, Model[Gen] → Infer → Data` | 73 / 257 | **MIT 2.2 24 / 17, OWASP LLM01 20 / 6, prompt-injection 17 / 10**, direct-instructions 11 / 7 |
| Generative + human | AR-004 `… Model[Gen] → Infer⟨Agent⟩ → Data` | 37 / 110 | harmful-output 10 / 1, non-disclosure 8 / 14, MIT 4.3 7 / 37* |
| Deepfakes | AR-013 `Data, Model[Gen] → Infer⟨Agent⟩ → Data[Pers]` | 29 / 58 | **nonconsensual-use 26 / 28***, MIT 4.3 13 / 21*, non-disclosure 8 / 5*, MIT 4.1 8 / 3* |
| Deepfakes | AR-030 (1014) `Data[Pers], Model[Gen] → Infer⟨Agent⟩ → Data[Pers]` | 9 / 17 | nonconsensual-use 8 / 8*, MIT 4.3 5 / 6*, privacy-rights 3 / 1* |
| Deepfakes | AR-048 deepfake ▸ distributed by a second Agent | 5 / 6 | nonconsensual-use 5 / 1*, MIT 4.3 5 / 1* |
| Disinformation | AR-021 Infer[Gen] ▸ Process⟨Agent⟩ | 11 / 31 | non-disclosure 3 / 5*, disinformation 3 / 5*, MIT 4.3 2 / 13* |
| Biased decisions | AR-006 `Data[Pers], Model → Infer → Data` | 15 / 103 | **decision-bias 8 / 28***, MIT 1.1 6 / 19*, model-transparency 4 / 7*, MIT 1.3 3 / 8* |
| Biased decisions | AR-034 Infer(Data[Pers]) ▸ Process⟨Agent⟩ | 5 / 16 | decision-bias 5 / 5*, data-bias 3 / 2* |
| Privacy | AR-016 `Data[Pers], Model → Infer → Data[Pers]` | 10 / 50 | decision-bias 4 / 6, MIT 1.1 4 / 3, privacy-rights 2 / 11* |
| Privacy | AR-019 `Data[Pers], Model → Infer⟨Agent⟩ → Data` | 9 / 38 | decision-bias 5 / 4, system-transparency 3 / 2*, privacy-rights 2 / 9* |
| Model pipelines | AR-018 Infer → Infer | 16 / 38 | **MIT 7.3 13 / 2**, unrepresentative-risk-testing 5 / 1* |
| Attacks | AR-039 Infer[Gen] chained with a second Infer | 8 / 12 | **jailbreaking 5 / 3***, MIT 1.2 4 / 3*, social-hacking 3 / 1* |
| Attacks | AR-043 Transform → Infer[Gen] | 5 / 9 | encoded-interactions-attack 4 / 0*, MIT 2.2 3 / 1* |
| Attacks | AR-051 Infer[Gen] → Infer | 4 / 6 | harmful-output 3 / 1* |
| Agentic | AR-033 `Transform[Tool]: Data → Data` | 1 / 17 | unauthorized-use-agentic 1 / 6* |
| Agentic | AR-047 Infer[Gen] ▸ Transform[Tool]⟨Agent⟩ | 1 / 7 | unauthorized-use-agentic 1 / 2*, MIT 2.2 1 / 2* |
| Training | AR-052 `Data → Train⟨Agent⟩ → Model` | 2 / 5 | unrepresentative-data 1 / 2* |

What the results show:
- **Structure predicts the risk for five families:** deepfakes, biased decisions about people,
  privacy, attacks on generative models, and agentic tool use.
- **Generic patterns have their own risk once only explicit incidents count:** robustness
  (MIT 7.3) for the bare `Data, Model → Infer → Data` (27 of its 51 explicit incidents), and
  attacks and prompt injection for the bare generative model.
- **Contained counts show a risk passing through.** AR-001 / MIT 2.2 has 1 explicit and 45
  contained incidents: the risk belongs to bigger workflows, not to the pattern.
- **Many rows rest on one incident.** 209 architecture rows have a single incident; 17 patterns
  have only single-incident risks (one explicit incident whose risk no containing workflow shares).
- **Markers missing in profiles blur the families.** Bias incidents such as aiid-102 (voice
  assistants and Black voices) and aiid-104 (ZIP codes in vaccine allocation) lift to the bare
  AR-001 because their inputs were not marked PersonalData.

### 8.4 Outputs

| What | Where |
|---|---|
| Patterns page (diagram per pattern, explicit/contained counts, confidence, links to the source incidents) | `docs/experiments/group_whole_system_rerun_min2/index.html`; shared at https://claude.ai/artifact/6yUvRzWzCekjdbHfiz1fMR |
| Prompt and three example answers of the re-run | `docs/experiments/rerun_20261217_examples/` |
| Grouping output (current setting) | `docs/experiments/group_whole_system_rerun_min2/` (`systems.csv`, `groups.csv`, `patterns.json`) |
| Set-aside settings | `group_whole_system_rerun/` (minimum 3), `group_whole_system_rerun_explicit_min{2,3}/` (explicit only) |
| Scripts | `group_whole_system_example.py`, `group_patterns_data.py`, `group_patterns_page.py`, `rerun_examples_page.py` (all in `docs/experiments/`, usage in each header) |

Rebuild the page from the repo root:

```
.venv/bin/python -I docs/experiments/group_whole_system_example.py \
    profile_kg/llm_motif/output_rerun_20261217/profiles/profiles.jsonl \
    docs/experiments/group_whole_system_rerun_min2 2 --all-explicit-risks
.venv/bin/python -I docs/experiments/group_patterns_data.py docs/experiments/group_whole_system_rerun_min2 \
    docs/experiments/group_whole_system_rerun_min2/patterns.json
.venv/bin/python -I docs/experiments/group_patterns_page.py docs/experiments/group_whole_system_rerun_min2
```

## 9. Decisions needed

Settled on 2026-12-17 (section 8):
- **Depicted person:** option C is in the profile prompt (was item 1).
- **Hierarchy:** whole-system grouping with explicit and contained incidents replaces the triple
  sets of section 5.3 (was item 5).
- **Profile source:** re-profiled all 500 incidents with the new rules (was item 7).
- **Architectural level:** BEAM anchors plus markers; twins merged (was item 8). `LLM` is an
  alias of the GenerativeModel marker (it sits under NeuralNetwork in the ontology); this moved
  7 LLM-only elements into the generative patterns.
- **AI agents** (2026-12-17, interim until the ontology has `AIAgent`): Haiku classified all 254
  Agent elements as human or AI (`profile_kg/classify_agents.py`, $0.034; result in
  `output_rerun_20261217/profiles/agent_kinds.csv`). 7 are AI agents (1424, 1642, 1784, 1799, 1804,
  44, 7); they lift to `Agent[AIAgent]`. The structural rule of the prompt (Agent in Planning and
  ToolInvocation) found 5, one wrongly (1794, a threat-actor group). New pattern AR-075, the AI agent
  that runs a generative model and calls tools (1424 Claude Code, 1642 booking agent).
- **Dimensions:** all context dimensions, Stakeholder and LifecycleStage included (was item 10).
- **Task** is optional in profiles (at most one).

Still open:
1. **New ontology classes:** add `AIAgent` (under Agent) and `ConfidentialData` (under Data)? (`AIAgent` is now filled from the agent classification above; the class would let profiles state it directly.)
2. **Staging IBM `risk_type` and `descriptor`** into the risk data, and adding a hand-made BEAM
   location for MIT and OWASP?
3. **Marker list:** confirm or adjust the list in sections 6.3–6.4, including the two uncertain
   placements (Credential, Guardrail).
4. **Workflow→risk link** in the incident TTL: `beamr:hasRisk`, or an AIRKG property with confidence?
5. **Context grouping level:** an anchor level per dimension (section 7.4)? Application patterns are
   now mostly single incidents.
6. **New context terms:** a Scale dimension; RegulatoryContext `copyright_law`, `licence_terms`;
   stakeholder `data_worker`?
7. **Governance risks:** model them through absent `OrganisationalMitigation` rather than motifs?
8. **Which pattern–risk rows go to the abstract step:** all rows, rows with at least 2 explicit
   incidents (192 architecture rows), or specific rows only (lift ≥ 3)?
9. **Single-incident patterns** (17 architecture patterns): show, mark, or hide?
10. **Validator and Task:** tried on 2026-12-17 and withdrawn. "At most one Task", a required process, a
    `no_ai_system` flag and an "only what the text names" rule were tested on 10 incidents (3 runs each,
    $0.26); the flag worked, but the rules did not reduce run-to-run variation and once dropped a
    GenerativeModel marker. Decision: keep the 17 Dec prompt (changes 1-3) and add only the personal-data
    rule (item 12). Empty profiles stay as before (they define no pattern).
11. **MIT guidance:** the model always accepts the MIT label. Keep it as guidance, or hold it back
    and use the label only to check the profile?
12. ~~**Missing PersonalData markers**~~ Done 2026-12-17: new prompt rule "Data about people is
    personal data": voice, face, writing, messages, location, records, history and decisions or scores
    about a specific person; aggregates (per-ZIP statistics) are not, unless used to decide about
    individuals (the SpecialCategoryPersonalData sentence was dropped). With it, the profile run uses
    `config_prompt_v2.yaml`: MIT fallback raised from the top 4 to the top 10 MIT risks for incidents
    without an MIT label. So aiid-102
    (speech input) should gain the marker and aiid-104 (ZIP-level data) should not. Takes effect at
    the next profiling run.
13. **Pipeline integration:** wire `whole_system.py` into `llm-motif run` in place of the current
    group step.
14. **Coordination:** `GROUP_LEVEL`, grouping, sampling, the profile prompt and the validator are
    Ikhsan's code. The prompt and validator changes of section 8.1 were made for this run and
    need his review.

## 9a. Markers for AIRISP (design, 2026-12-17; not yet coded)

The upstream ontology AIRISP (`profile_kg/ontology/airisp/`) removes several classes the markers used. The anchors stay
the same (Train, Engineer, Generate, Infer, Transform, Process, Model, Agent, Data); the markers become:

| Anchor | Marker | Source under AIRISP |
|---|---|---|
| Data | PersonalData > SensitivePersonalData > SpecialCategoryPersonalData | AIRISP classes; an element gets only its most specific one |
| Data | ConfidentialData | derived from the old classes SystemPrompt and Credential (not in AIRISP) |
| Model | GenerativeModel | derived: the model is an LLM, or the system has a generation Capability or `generation_*` Task and the model is used by an Infer that produces data |
| Model | PretrainedModel | derived from the old class PretrainedModel (not in AIRISP; TrainedModel means "results from training", which fits almost every learned model) |
| Transform | ToolInvocation, Retrieval | derived from the old classes (not in AIRISP) |
| Agent | AIAgent | agent classification (not in AIRISP) |

PretrainedModel stays (decided 2026-12-17), derived from the old class. AIRISP's Model classes are used as they
are; no restructuring of the Model branch is proposed.

**Subsumption (decided 2026-12-17).** A more specific marker also matches a broader one in containment:
a workflow with `Data[SpecialCategoryPersonalData]` contains the patterns with `Data[SensitivePersonalData]`,
`Data[PersonalData]` and `Data`. Code change: `signature._general` must also replace a marker by each of its
broader markers (from a `marker_parents` setting), in addition to dropping markers.

On the integrated profiles, with the old contexts as a stand-in for the AIRISP ones, 2,310 of 2,501 lifted workflows
would stay identical with PretrainedModel dropped; with it kept, the remaining differences come from the derived
GenerativeModel only. About 205
profiles hold a sensitive or special-category element and form more specific patterns.

## 10. Files referred to

| What | Where |
|---|---|
| Grouping code | `profile_kg/llm_motif/llm_motif/stages.py:310–400`, sampling at `:515` |
| Flow matching (check) | `extractor/llm_motif/llm_motif/check.py:82–185` in the tag `paper-extraction-2026-12-17` (removed since) |
| TTL export of incident workflows | `extractor/llm_motif/llm_motif/check.py:188` (`systems_graph`) in the tag `paper-extraction-2026-12-17` (removed since; now `profile_kg/flatten.py` and `map.py`) |
| Process and data classes | `ontology/new_design/contexts.ttl`, `ontology/new_design/airkg.ttl` |
| 7 Dec run results | `profile_kg/llm_motif/output/` (`groups/groups.csv`, `check/check.csv`, `review/`) |
| Accepted motifs | `staging/motifs/accepted_motifs.ttl` |
| IBM `risk_type` and `descriptor` | `sources/nexus/knowledge_graph/risk_atlas_data.yaml` |
| Related notes | `docs/risk_hierarchy.md`, `docs/aiid_report_text_experiment.md`, `ontology_beam/` |
| Prototype scripts (usage in each file's header) | `docs/experiments/sig_proto.py` (flow signature), `docs/experiments/export_1014.py` (TTL export), `docs/experiments/riskterms.py` (catalogue keyword count) |
| Pilot inputs and output for aiid-1014 | `docs/experiments/aiid_1014/` (`A_summary.json`, `B_summary_plus_report.json`, `aiid-1014.ttl`) |
| Re-run config and output (17 Dec) | `profile_kg/llm_motif/config_rerun.yaml`, `profile_kg/llm_motif/output_rerun_20261217/` (`profiles/profiles.jsonl`, `profile_log.csv`) |
| Whole-system grouping | `profile_kg/grouping/whole_system.py`, `graph_pattern.py` (graphs, embedding, `merge_twins`), `application.py` (context lifting) |
| Grouping outputs and pages | `docs/experiments/group_whole_system_rerun_min2/` and the other `group_whole_system_rerun*/` folders; `docs/experiments/rerun_20261217_examples/` |

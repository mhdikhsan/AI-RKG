# Workflow extraction from AIID: does the report text help?

Notes for discussion, 2026-12-16. One-incident pilot (AIID 1014); not yet a result.

## Question

The profile step of `llm-motif` describes each incident as an AI system (elements, flows, contexts) from the AIID **summary** only: title, a 2–5 sentence description, deployer, developer, harmed parties, and the GMF/CSET labels where they exist. Most incidents have no GMF or CSET labels, so the architecture is largely inferred from a few sentences and the model's background knowledge. The prompt asks for quoted evidence per element, but nothing records whether an element is stated in the text or inferred.

Would giving the LLM the full text of the incident's reports (the news articles AIID cites) give better-grounded architectures?

## How the summary-only setup infers architecture today

- **Input:** `incident_block()` (`profile_kg/llm_motif/llm_motif/stages.py:89`): title, description, date, deployer, developer, harmed parties, GMF goal/technology/failure, CSET sector/autonomy/task/data inputs, AVID fields. Empty fields are left out.
- **Constraints:** fixed ontology (only allowed classes), boxology rule (every Process uses and produces, every Data/Model touches a Process, every Agent participates), exactly one Task, evidence quote of at most 200 characters per item, "the most specific class the text supports", "a smaller description that is right is better than a complete one that guesses".
- **Coverage of the extra labels** (staged AIID incidents): 1834 incidents; 1497 with MIT labels, 326 with GMF, 214 with CSET.

Two consequences:

1. Elements inferred from background knowledge (e.g. "nudify app" → a generative model) get an evidence quote that only names the product; reviewers cannot tell stated from inferred.
2. Short summaries produce generic architectures (Data → Infer → Output), which group poorly and lead to motifs that are too generic.

## Sources of more information

| Source | Adds | Reproducible | Caveats |
|---|---|---|---|
| **AIID report texts (in the snapshot)** | Full text of the cited news reports | Yes: same pinned snapshot | Copyrighted: LLM input and short quotes only; reports can describe other cases |
| Live fetch of cited URLs | Same, for reports missing in the snapshot | No (dead links, paywalls) | Archive what is fetched |
| System documentation (model and system cards, Wikidata) | Product architecture | Partly | Describes the product, not the incident; needs entity matching |
| AVID structured fields | Artifact names and types | Yes (already staged) | AVID only |
| Web search per incident | Anything | No | Cost, uncontrolled sources |

The report texts are the obvious first choice.

## What the pinned snapshot contains

`backup-20261123100712.tar.bz2` (124 MB, SHA-256 `bee2fd7a…b3776`, matches `config/pipeline.yaml`). Besides the five files the pipeline extracts, it holds:

- `reports.csv` (45 MB): one row per report with `report_number, title, url, source_domain, authors, date_published, date_downloaded, language, tags, description, text, …`. **`text` is the full article text.**
- `incidents.csv` links incidents to reports in the column `reports` (e.g. `[5036]`).
- The full MongoDB dump (`aiidprod/*.bson`: entities, entity relationships, incident embeddings, …), CSET annotator files, submissions, duplicates.
- `license.txt`: "Report contents are subject to their own intellectual property rights. Unless otherwise noted, the database is shared under (CC BY-SA 4.0)."

## The example: AIID 1014

"Students in Maltese Schools Reportedly Being Targeted by Deepfake Nudes", https://incidentdatabase.ai/cite/1014/

| Field | Value |
|---|---|
| date | 2024-10-01 |
| reports | `[5036]` (one report) |
| deployer | `deepfake-creators`, `deepfake-creators-in-malta` |
| developer | `deepfake-technology-developers` |
| harmed parties | `students-in-malta`, `students`, `minors-in-malta`, `minors`, `general-public-of-malta`, `educational-communities` |
| description | 72 words |
| MIT (CSV) | domain 4 Malicious Actors & Misuse, subdomain 4.3, Entity Human, Timing Post-deployment, Intent Intentional, Published True |
| GMF / CSET | none |

Report 5036: Times of Malta, "Children as young as 12 targeted by deepfake nudes" (published 2025-04-01), 578 words, tags Deepfake, CSAM, Sextortion, Blackmail, School-related deepfakes, Malta.

What the report adds over the summary: how the apps work ("use AI-powered image generation to analyse a person's photo"), where an input photo came from (a girl addressing her schoolmates at an assembly), the distribution channels (messaging apps, a fake profile for blackmail), the victims' ages, a call to treat such images as CSAM. It names no app or model. It also describes a different case (Almendralejo, Spain), which the LLM has to ignore.

## Experiment

Same prompt (`profile_kg/llm_motif/prompts/extract_profile.md`), schema, validation and model as the pipeline: `claude-haiku-5-5`, effort `medium`, Anthropic API. Candidate risks from the usual TF-IDF shortlist (8 risks, including MIT 4.3, IBM Nonconsensual use, MIT 4.1).

- **A:** incident block as the pipeline builds it (summary only).
- **B:** A plus a `### Reports` section with the report text and this rule: *"The reports below are news articles about this incident. Use them, together with the summary above, to describe the AI system. Describe only this incident: ignore other cases a report mentions. Evidence may quote the summary or a report."*

One API call per version. Both passed the repo's ontology checks on the first attempt.

## Results

| | A: summary only | B: summary + report |
|---|---|---|
| Input photo | `Image + PersonalData + UserInput` "student photos"; evidence: "superimposing the faces of some of the students over the bodies of naked girls" | same classes, "photo of a person"; evidence (report): "a photo of a girl addressing her schoolmates at an assembly was used to create a naked image of her" |
| Model | `GenerativeModel` "nudify image model"; evidence: `or using "nudify" apps to "undress" the photos` | `GenerativeModel` "image generation model"; evidence (report): "The apps use AI-powered image generation to analyse a person's photo" |
| Process | `ContentGeneration` "image manipulation"; evidence repeats the superimposing sentence | `ContentGeneration` "fake image generation"; evidence (report): "create a realistic, fake naked image by digitally reconstructing" |
| Output | `GeneratedContent + Image` | `GeneratedContent + Image` |
| Sending over WhatsApp | `ToolInvocation` "message sending" → `Output` "delivered messages" | not modelled; reported as an ontology gap |
| Agent | "deepfake creators", in generation **and** sending | "app users creating images", in generation only |
| Elements / flows | 7 / 7 | 5 / 4 |
| Contexts | image_generation, education, virtual_environment, **gdpr** | image_generation, education, virtual_environment |
| Stakeholders | student, child | child, student |
| Failure point | e4 (generated image) | e4 (generated image) |
| Risks | IBM Nonconsensual use (high), MIT 4.3 (high) | same |
| Risk chain | none | Nonconsensual use → MIT 4.3 |
| Evidence quotes found in source text | 9 / 9 | 8 / 8 |
| Overall confidence | medium | medium |
| Tokens in / out | 16,872 / 4,784 | 18,004 / 4,455 |

Issues the LLM reported:

- **A:** generative model type not described; no class for a nudify application, so it is a GenerativeModel; deployer and developer named only as groups; no class for a sexual image of a real person.
- **B:** app or model not named, so the generative model is inferred; no class for sharing generated content through messaging apps; no class for a face-swap or deepfake model as distinct from a generic generative model; deployer and developer roles not mapped to elements.

## Findings

1. **The core architecture is the same.** Photo + generative model → content generation → generated image, failure point at the image, the same two risks. The motif this incident supports (M-0006) would not change.
2. **With the report, the profile is smaller and better grounded, not richer.** The model, the process and the input are backed by sentences that say what the system does, instead of being inferred from the word "nudify".
3. **The report stopped two unsupported additions.**
   - A used `ToolInvocation` for "sent over WhatsApp". In the ontology that class means an AI agent calling a tool, so this is a misuse forced by a thin summary. B left the step out and named it as a gap.
   - A's `gdpr` context has no support in either text. B dropped it.
4. **A risk chain appeared with the report** (nonconsensual image → blackmail and manipulation), although the evidence quoted for it comes from the summary that A also had.
5. **Cost:** +7% input tokens for one 578-word report. Incidents with several long reports need a selection and length limit.

## Limits

- One incident, one run per version: part of the difference may be run-to-run variation.
- The report is short and non-technical (no product or model named). Incidents about a specific product (vehicles, chatbots, scoring systems) probably gain more.
- Both versions class the victim's photo as `UserInput`. The photo is uploaded by the app user but shows a third party. That is valid in the ontology (`UserInput` ⊑ `ExternalData`) but loses who is depicted.

## Side observations

- **AIID's MIT labels are machine-classified** (the incident page says "machine-classified … not human corrected"). The pipeline uses them to seed the shortlist and as ground truth in `llm-motif evaluate`. This needs to be stated, or the evaluation restricted to human-checked labels if AIID marks them.
- The incident page shows an additional MIT subdomain (1.2) that the CSV export does not contain, so the pipeline cannot use it.
- The incidents table gives deployer, developer and harmed parties as slug lists (`["deepfake-creators", …]`). The prompt passes them on as slugs.

## Proposed next steps

1. **Larger pilot:** 10–20 incidents (GMF and non-GMF), A and B each, 3 runs per version. Compare:
   - number of elements
   - share of evidence quoted from reports
   - contexts with no support in the text
   - stability of the grouping signature (element-kind shape), which decides whether motifs change.
2. **If B holds up, change the pipeline:**
   - extract `reports.csv` in `scripts/fetch.py` and `scripts/stage.py`
   - select 2–3 reports per incident with a character limit
   - add the report rule to the prompt
   - record the source of each evidence quote (`summary` or `report:<n>`) and check it against the combined text
   - add a `basis` field per element (`stated` / `inferred`).
3. **Licence:** report texts as LLM input and short evidence quotes only. Never in the KG or on the site.
4. **Ontology gaps raised by both runs:** distribution of generated content (messaging), face-swap or deepfake models, the depicted person versus the user who supplies an input.

## Files

Pilot files are in the session scratchpad. They are temporary and should be moved to the repo if the experiment is continued.

| File | Content |
|---|---|
| `…/scratchpad/rerun_1014.py` | Script: builds both prompts with the repo code, calls the API, validates, writes results |
| `docs/experiments/aiid_1014/A_summary.json`, `B_summary_plus_report.json` (copied into the repo) | Answers with evidence counts, model version, token usage |
| `…/scratchpad/rerun_1014/*.prompt.md` | The exact prompts sent |
| `…/scratchpad/aiid/mongodump_full_snapshot/` | Extracted snapshot tables (`incidents.csv`, `reports.csv`, MIT, GMF, CSET) |

`…/scratchpad` = `/private/tmp/claude-501/s/013525301620/scratchpad`.

# From an AI-system description to a SHACL risk-pattern shape

A risk pattern is a general description of AI systems that share a risk. It is compiled into a SHACL shape. The
shape warns about any system under investigation, whether an incident, an assessment or a design, that contains
the pattern. The whole chain is deterministic: no model is called after the profile step.

```
system description (AIRISP KG, per case)                 profile_kg/flatten.py + mappings/profiles.rml.ttl
   │  lift: element class → anchor + markers               profile_kg/llm_profile (signature.py, whole_system.py)
   ▼
general pattern (one system, or several sharing it)        grouping, with airisp_grouping.SETTINGS
   │  compile: one SPARQL constraint per pattern + risk     profile_kg/pattern_shapes.py
   ▼
SHACL shape (sh:Warning)  ──validate──▶  any AISystem (of an incident, assessment or design)
```

## 1. Lifting: from a system description to a general pattern

The description of one system is specific: an element is a `Static2DImage` of `PersonalData` labelled
"student photos". The pattern keeps only what the grouping keeps, so that other systems can match it.

| Component of the system KG | In the general pattern | Rule |
|---|---|---|
| Element with an AIRISP class | node with an **anchor** | the class's nearest anchor: Train, Engineer, Generate, Infer, Transform, Process, Model, Agent, Data. A more specific class (Static2DImage, InputData, Output) is dropped |
| Element class that is a **marker** | the anchor's mark, `Data[PersonalData]` | markers: inference kinds (ContentGeneration, Prediction, Planning, Ranking, Guardrail), personal data (only the most specific of PersonalData > SensitivePersonalData > SpecialCategoryPersonalData), ConfidentialData, GenerativeModel (alias LLM, stated as the axiom LLM ⊑ GenerativeModel), PretrainedModel, AIAgent, ToolInvocation, Retrieval |
| Flow `uses`, `produces`, `participatedIn` | edge, same relation | kept as is |
| Element label, evidence, ids | dropped | |
| Context on the workflow or system (Task, Domain, DeploymentEnvironment, LifecycleStage, AutonomyLevel, RegulatoryContext, Capability, Stakeholder) | `Class=value` item | kept with its value. The combination branch keeps all of them, the application branch only these, the architecture branch none |
| Failure point (`manifestsAt` of the findings) | the pattern node it maps to | most frequent over the incidents that name the risk; ties go to the lowest node |
| Findings (`ofRisk`) | the pattern's risks | one shape per pattern and risk, with the incidents' counts |

Two systems that lift to the same pattern are one pattern with two members. A pattern with one member is
simply that system's own lifted description, since the grouping now has a minimum of 1.

## 2. Compiling: from a pattern to SHACL

Every shape has the same skeleton. The rows of the next table fill the `WHERE` clause.

```turtle
rps:<pattern>-<risk> a sh:NodeShape ;
    sh:targetClass airisp:AISystem ;            # the system under investigation
    sh:severity sh:Warning ;                    # "potentially has the risk", not an error
    sh:sparql [
        sh:message "Potential risk \"<risk name>\" (<risk id>): the system contains risk pattern <pattern> (<k> of <n> incidents with this pattern name the risk). In the pattern it manifests at <node> (<label>)." ;
        sh:prefixes rps:prefixes ;
        sh:select """ SELECT DISTINCT $this WHERE { … } """ ] .
```

| Pattern component | SPARQL in the shape | Why |
|---|---|---|
| the workflow | `$this airisp:hasWorkflow ?wf .` | the architecture and workflow-level contexts hang off the workflow |
| the architecture | `?wf airisp:hasArchitecturalContext ?ac . ?ac airisp:hasElement ?p1, …, ?pN .` | one variable per pattern node |
| node with anchor only, `Agent` | `?p1 a/rdfs:subClassOf* airisp:Agent .` | same or a more specific class matches |
| node with marks, `Data[PersonalData]` | `?p2 a/rdfs:subClassOf* airisp:PersonalData .` | the mark implies the anchor, so only the mark is tested. A narrower mark (SensitivePersonalData) matches through its subclass chain |
| mark with an alias, `Model[GenerativeModel]` | `?p5 a/rdfs:subClassOf* airisp:GenerativeModel .` | the grouping's alias LLM → GenerativeModel is the ontology axiom `LLM ⊑ GenerativeModel`, so an LLM matches through its subclass chain; the shape has no special case |
| several marks, `Infer[ContentGeneration,Guardrail]` | one line per mark | all are needed |
| edge `(a, uses, b)` | `?pa airisp:uses ?pb .` | the flows must all be present |
| distinct nodes | `FILTER (?p1 != ?p2 && …)` | each pattern node maps to a different element (the grouping's embedding) |
| context `Domain=education` (on the system) | `$this airisp:hasDomain/skos:broader* airisp:education .` | the same or a narrower value matches. The property comes from AIRISP (`context_property`) |
| context `Task=…`, `LifecycleStage=…` (on the workflow) | `?wf airisp:hasTask/skos:broader* airisp:… .` | |
| `Capability=…`, `Stakeholder=…` | `$this airisp:hasCapability` / `airisp:hasStakeholder` | local patches: both ⊑ ApplicationContext |
| failure node | named in `sh:message` ("In the pattern it manifests at p2 (Data[PersonalData])") | text only, not a query variable, so a flagged workflow gets one warning; the matching system element is the one bound to that variable |
| risk, counts | `sh:message`, comments | evidence for the warning |

The shape asks nothing of a reasoner. Subclass and narrower-value matching use property paths over the
ontology, which is loaded with the data, so plain pyshacl or any SHACL-SPARQL engine gives the same answer.

## 3. Worked example: aiid-1014 → CO-265 → shape

**System description** (mapped KG, `data/rdf_all/cases.nt`):

```
e5 Agent                                   "deepfake creators"     e5 participatedIn e3
e1 InputData, PersonalData, Static2DImage  "student photos"        e3 uses e1
e2 Model, GenerativeModel                  "image generation model" e3 uses e2
e3 ContentGeneration                       "deepfake image generation"
e4 Output, PersonalData, Static2DImage     "deepfake nude images"  e3 produces e4   (failure point)
system:   hasCapability image_generation; hasDomain education; hasDeploymentEnvironment virtual_environment;
          hasStakeholder child, student
workflow: hasTask generation_transformation_static_2d_image; hasLifecycleStage operation
findings: atlas-nonconsensual-use, mit-ai-risk-subdomain-4.3 (incident)
```

**Lifted pattern CO-265** (combination): `p4 Infer[ContentGeneration]: uses p3 Data[PersonalData],
p5 Model[GenerativeModel]; produces p2 Data[PersonalData]; by p1 Agent || Capability=image_generation;
DeploymentEnvironment=virtual_environment; Domain=education; LifecycleStage=operation; Stakeholder=child;
Stakeholder=student; Task=generation_transformation_static_2d_image`. Eight incidents share it, and all 8 name
Nonconsensual use (5 explicitly).

Static2DImage, InputData and Output are gone, because they aren't anchors or markers. PersonalData,
GenerativeModel and ContentGeneration stay, because they are markers.

**Shape:** `data/pattern_shapes/CO-265_atlas-nonconsensual-use.shacl.ttl`.

## 4. Checks

```
.venv/bin/python -I profile_kg/pattern_shapes.py --pattern=CO-265 --risk=atlas-nonconsensual-use --check
```

- **Population.** The shape's query on each of the 2,497 mapped systems flags exactly the pattern's 8 members, no
  more and no fewer. So the shape and the grouping's containment rule agree.
- **One incident.** SHACL on aiid-1014's 75 triples alone gives one warning; it says that in the pattern the
  risk manifests at p2 (Data[PersonalData]), which in aiid-1014 is e4 (deepfake nude images).
- **One design.** For `ontology/examples/design_yearbook_app.ttl`, a hypothetical yearbook photo-restyling app, the
  school version is warned at its restyled photo. The university version, without children among its
  stakeholders, isn't warned, because the pattern requires both stakeholders. The design types its model only
  `airisp:LLM`: it is warned with the axiom LLM ⊑ GenerativeModel and not warned without it.
- **Determinism.** Generating under three different Python hash seeds gave byte-identical shapes. Flatten and
  RML also give byte-identical `cases.nt` between runs.

## 5. Generic mapping: RiskPattern to SHACL

**Notation.** A risk pattern $P$ (`airisp:RiskPattern`) has:
- a risk $\rho$ (`airisp:indicatesRisk`);
- one architectural context $a$ (`airisp:requiresContext`, $a$ `a airisp:ArchitecturalContext`) with template elements $t_1,\dots,t_n$ (`airisp:hasElement`);
- the types $\mathrm{types}(t_i)$ of each template element;
- flows $(t_i, r, t_j)$ with $r \in \{$`uses`, `produces`, `participatedIn`$\}$;
- required context values $v_1,\dots,v_m$ (the other objects of `airisp:requiresContext`);
- optionally the element $t_\ell$ where the risk manifests (`airisp:manifestsAt`);
- support $s$ and the number of incidents naming the risk $k$.

For a context value $v$:
- $K(v)$ is its context class (`v a K`, `K ⊑ airisp:ApplicationContext`);
- $\pi(K)$ is the AIRISP property for that class (Domain ↦ `hasDomain`, Task ↦ `hasTask`, Capability ↦ `hasCapability`, Stakeholder ↦ `hasStakeholder`, …);
- $\sigma(K) \in \{$system, workflow$\}$ is the domain of $\pi(K)$ (`AISystem` or `AIWorkflow`).

The shape targets every `airisp:AISystem` (`$this`); `?wf` is its workflow. Read from top to bottom, the right
column is the complete shape of a pattern $P$ with risk $\rho$.

| Rule and explanation | Generic SHACL-SPARQL |
|---|---|
| **R0** One node shape per pattern $P$ and risk $\rho$. It applies to every AI system; a match is a warning (a potential risk), not an error. | `rps:‹P›-‹ρ› a sh:NodeShape ;`<br>`  sh:targetClass airisp:AISystem ;`<br>`  sh:severity sh:Warning ;` |
| **R8** The message carries the evidence: the risk's label, the pattern, $k$ of its $s$ incidents naming the risk, and the pattern element $t_\ell$ (`airisp:manifestsAt`) where the risk manifests, as text only. | `  sh:sparql [`<br>`    sh:message "Potential risk ‹label(ρ)› (‹ρ›): the system contains risk pattern ‹P› (‹k› of ‹s› incidents with this pattern name the risk). In the pattern it manifests at ‹t_ℓ›." ;`<br>`    sh:prefixes rps:prefixes ;` |
| The query returns the system once if the pattern is found: one warning per system. | `    sh:select """`<br>`    SELECT DISTINCT $this WHERE {` |
| **R1** From the system to its workflow, which holds the architecture and the workflow-level contexts. | `      $this airisp:hasWorkflow ?wf .` |
| **R2** `P airisp:requiresContext a`, `a a airisp:ArchitecturalContext ; airisp:hasElement t_1, …, t_n`: one variable per template element, all elements of the workflow's architectural context. | `      ?wf airisp:hasArchitecturalContext ?ac .`<br>`      ?ac airisp:hasElement ?t_1, …, ?t_n .` |
| **R3** For each template element $t_i$ and each class $C$ with `t_i a C`: the system's element has class $C$ or a subclass. Aliases are subclass axioms (`LLM ⊑ GenerativeModel`). | `      ?t_i a/rdfs:subClassOf* ‹C› .` *(once per $t_i$ and $C$)* |
| **R4** For each flow `t_i r t_j` of the pattern, $r \in \{$`uses`, `produces`, `participatedIn`$\}$: the same flow between the matched elements. | `      ?t_i airisp:‹r› ?t_j .` *(once per flow)* |
| **R5** Different template elements match different elements of the system. | `      FILTER (?t_1 != ?t_2 && … && ?t_n-1 != ?t_n)` *(all pairs $i<j$)* |
| **R6** For each `P airisp:requiresContext v` whose context class sits on the system ($\sigma(K(v))$ = system: Domain, DeploymentEnvironment, Capability, Stakeholder, …): the system has $v$ or a narrower value. | `      $this airisp:‹π(K(v))›/skos:broader* ‹v› .` *(once per $v$)* |
| **R7** For each `P airisp:requiresContext v` whose context class sits on the workflow ($\sigma(K(v))$ = workflow: Task, LifecycleStage, …): the same, on the workflow. | `      ?wf airisp:‹π(K(v))›/skos:broader* ‹v› .` *(once per $v$)* |
| End of the query and the shape. | `    }`<br>`    """`<br>`  ] .` |
| Prefixes used by the query, declared once for all shapes. | `rps:prefixes sh:declare`<br>`  [ sh:prefix "airisp" ; sh:namespace "https://w3id.org/airisp#"^^xsd:anyURI ] ,`<br>`  [ sh:prefix "rdfs" ; sh:namespace "http://www.w3.org/2000/01/rdf-schema#"^^xsd:anyURI ] ,`<br>`  [ sh:prefix "skos" ; sh:namespace "http://www.w3.org/2004/02/skos/core#"^^xsd:anyURI ] .` |
| **R9** `airisp:identifier`, `airisp:name`, `airisp:description` and `prov:wasDerivedFrom` of the pattern are documentation and provenance. | *(not mapped)* |

Placeholders ‹…› come from the RiskPattern; ‹π(K(v))› is the AIRISP property for the context class of $v$, and its
domain decides between R6 and R7. Lines marked "once per" repeat for every item; with $n = 1$ there is no `FILTER`,
and a pattern without context values has no R6 or R7 lines. `skos:broader*` and `rdfs:subClassOf*` include zero
steps, so the value or class itself matches too.

**Semantics.** The shape gives a warning for system $S$ exactly when, for some workflow $w$ of $S$, two conditions hold.

1. There is an injective map $h$ from the template elements to the elements of $w$'s architectural context with:
   - $\mathrm{types}(h(t_i)) \sqsubseteq C$ for every $C \in \mathrm{types}(t_i)$;
   - $(h(t_i), r, h(t_j))$ in the data for every flow $(t_i, r, t_j)$.
2. Every required value $v$ has a value $v' \preceq v$ (via `skos:broader*`) on $S$ or $w$, through $\pi(K(v))$.

That is the containment rule of the grouping: a subgraph embedding up to class subsumption, plus contextual subsumption.

**Properties.**
- The mapping is a fixed function of the pattern's triples and the ontology (π, σ): no model call and no free choice. Variable order follows the template elements' order and context values are sorted, so the output is byte-identical between runs.
- No reasoner is needed. Subsumption is walked with property paths over the ontology loaded with the data, so any SHACL-SPARQL engine gives the same result.
- The same shape applies to any `AISystemCase`, whether an incident, an assessment or a design, because it targets the AI system the case concerns, not the case. With several workflows, the system is warned when one of them contains the pattern; architecture and workflow contexts must come from that same workflow.
- AIRISP's own `PatternDetectionShape` targets `AIWorkflow`; the generated shapes target `AISystem` (user decision, 2026-12-18).

## 6. Choosing which shapes to run

`pattern_shapes.py --all` writes the pattern layer and all shapes. Each shape links to its RiskPattern, and the
pattern carries the statistics, so shapes are chosen by querying the patterns, as the patterns page filters them.

- `data/pattern_shapes/patterns.ttl`: one `airisp:RiskPattern` per pattern and risk (12,064; 290,340 triples). Each
  has its template (shared by the risks of a pattern), required context values, `manifestsAt`, `support`,
  `explicitSupport`, `share`, `lift`, `prov:wasDerivedFrom` the findings of the incidents that name the risk (k
  = their number), and the risk typed `airisp:Risk` with its catalogue (`dct:source`). Conforms to AIRISP's
  shapes.
- `data/pattern_shapes/shapes.ttl`: one shape per RiskPattern, `dct:source` the pattern. Specific patterns
  (lift ≥ 3, k ≥ 3; 2,327) are `sh:Warning`, the others `sh:Info`, so the report itself separates strong and
  weak signals.
- `select_shapes.py`: filters `--specific`, `--kind=architecture|application|combination`, `--min-support`,
  `--min-reporting`, `--min-lift`, `--risk`, `--catalogue=ibm|mit|owasp`. One SPARQL `SELECT` over the patterns
  picks them (`--query` prints it); their shapes go to a new shapes file, and `--validate=DATA` runs them.
  `--deactivate-query` prints the same selection as a SPARQL `UPDATE` that sets `sh:deactivated true` on every
  other shape, for patterns and shapes kept in a triple store.

Checks: the selection counts equal those computed directly from the grouping output for six filter combinations;
the deactivation query leaves exactly the 2,327 specific shapes active; generation is byte-identical under
different hash seeds. With the specific shapes, aiid-1014 (75 triples) gets 62 warnings for 9 risks in 27 s, the
two most frequent being the two risks it reports. The school yearbook design is warned for 21 patterns of
nonconsensual use, and the university version for 7, the architectural ones.

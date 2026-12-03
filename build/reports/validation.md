# Validation report

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.
## Summary

**PASS** — 0 errors, 1 warnings.


## 1. Parse

PASS: `build/airkg-core-kg.ttl` parses, 13807 triples.

## 2. OWL consistency (HermiT, bundled with owlready2 0.51)

PASS: consistent=True, unsatisfiable classes=none (HermiT: http://www.w3.org/2002/07/owl#Thing is satisfiable.; 1507 named individuals).
Self-test (planted contradiction: a second `ak:level` on an `ak:AutonomyLevel`): detected - check is effective.

## 3. SHACL (`ontology/new_design/shapes.ttl`)

Run on the KG plus `build/authored_test_data.ttl` (68 triples: authored example workflows, not part of the KG, used to test motif detection).

PASS: 0 violations, 0 warnings.

| Severity | Message | Count |
|---|---|---|
| — | none | 0 |

### Risk-motif detections (`sh:Info`, not counted as errors or warnings): 212

| Workflow | Motif | Message |
|---|---|---|
| `ak:question_answering_workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at ak:customer_question. |
| `ak:question_answering_workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at ak:retrieved_records. |
| `ak:question_answering_workflow` | `ak:motif2` | Workflow matches risk motif ak:motif2, which indicates risk "Sensitive Data Exposure" (ak:sensitive_data_exposure); it manifests at ak:answer. |
| `ak:question_answering_workflow` | `ak:motif2` | Workflow matches risk motif ak:motif2, which indicates risk "Sensitive Data Exposure" (ak:sensitive_data_exposure); it manifests at ak:retrieved_records. |
| `ak:question_answering_workflow` | `ak:motif3` | Workflow matches risk motif ak:motif3, which indicates risk "Unexplainable Output" (ak:unexplainable_output); it manifests at ak:answer. |
| `system/aiid-105/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e3. |
| `system/aiid-105/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e5. |
| `system/aiid-105/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e4. |
| `system/aiid-105/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e5. |
| `system/aiid-105/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e6. |
| `system/aiid-107/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-107/e3. |
| `system/aiid-107/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-107/e4. |
| `system/aiid-108/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-108/e3. |
| `system/aiid-108/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-108/e5. |
| `system/aiid-11/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-11/e5. |
| `system/aiid-11/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-11/e1. |
| `system/aiid-11/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-11/e3. |
| `system/aiid-11/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-11/e5. |
| `system/aiid-11/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-11/e5. |
| `system/aiid-11/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-11/e4. |
| `system/aiid-11/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-11/e5. |
| `system/aiid-114/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-114/e1. |
| `system/aiid-114/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-114/e4. |
| `system/aiid-114/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-114/e5. |
| `system/aiid-114/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-114/e5. |
| `system/aiid-114/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-114/e3. |
| `system/aiid-114/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-114/e5. |
| `system/aiid-114/workflow` | `motif/M-0018` | Workflow matches risk motif motif/M-0018, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-114/e5. |
| `system/aiid-115/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-115/e1. |
| `system/aiid-115/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-115/e3. |
| `system/aiid-115/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-115/e4. |
| `system/aiid-115/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-115/e4. |
| `system/aiid-115/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-115/e2. |
| `system/aiid-115/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-115/e4. |
| `system/aiid-118/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-118/e1. |
| `system/aiid-118/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-118/e1. |
| `system/aiid-118/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-118/e4. |
| `system/aiid-118/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-118/e1. |
| `system/aiid-118/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-118/e4. |
| `system/aiid-118/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-118/e4. |
| `system/aiid-120/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-120/e1. |
| `system/aiid-120/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-120/e1. |
| `system/aiid-120/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-120/e4. |
| `system/aiid-120/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-120/e1. |
| `system/aiid-120/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-120/e4. |
| `system/aiid-120/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-120/e4. |
| `system/aiid-123/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-123/e3. |
| `system/aiid-123/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-123/e4. |
| `system/aiid-124/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-124/e5. |
| `system/aiid-124/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-124/e3. |
| `system/aiid-124/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-124/e5. |
| `system/aiid-124/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-124/e4. |
| `system/aiid-124/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-124/e5. |
| `system/aiid-124/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-124/e6. |
| `system/aiid-125/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-125/e7. |
| `system/aiid-125/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-125/e8. |
| `system/aiid-134/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-134/e3. |
| `system/aiid-134/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-134/e5. |
| `system/aiid-134/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-134/e2. |
| `system/aiid-134/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-134/e4. |
| `system/aiid-134/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-134/e5. |
| `system/aiid-145/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e2. |
| `system/aiid-145/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e4. |
| `system/aiid-145/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e3. |
| `system/aiid-145/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e4. |
| `system/aiid-145/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e5. |
| `system/aiid-150/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-150/e1. |
| `system/aiid-150/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-150/e3. |
| `system/aiid-150/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-150/e4. |
| `system/aiid-150/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-150/e4. |
| `system/aiid-150/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-150/e2. |
| `system/aiid-150/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-150/e4. |
| `system/aiid-153/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-153/e2. |
| `system/aiid-153/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-153/e4. |
| `system/aiid-153/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-153/e3. |
| `system/aiid-153/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-153/e4. |
| `system/aiid-153/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-153/e5. |
| `system/aiid-154/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-154/e4. |
| `system/aiid-154/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-154/e1. |
| `system/aiid-154/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-154/e2. |
| `system/aiid-154/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-154/e4. |
| `system/aiid-154/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-154/e4. |
| `system/aiid-154/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-154/e3. |
| `system/aiid-154/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-154/e4. |
| `system/aiid-156/workflow` | `motif/M-0028` | Workflow matches risk motif motif/M-0028, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-156/e3. |
| `system/aiid-156/workflow` | `motif/M-0028` | Workflow matches risk motif motif/M-0028, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-156/e4. |
| `system/aiid-16/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-16/e3. |
| `system/aiid-16/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-16/e4. |
| `system/aiid-164/workflow` | `motif/M-0028` | Workflow matches risk motif motif/M-0028, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-164/e3. |
| `system/aiid-164/workflow` | `motif/M-0028` | Workflow matches risk motif motif/M-0028, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-164/e4. |
| `system/aiid-166/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-166/e1. |
| `system/aiid-166/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-166/e3. |
| `system/aiid-166/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-166/e4. |
| `system/aiid-166/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-166/e4. |
| `system/aiid-166/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-166/e2. |
| `system/aiid-166/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-166/e4. |
| `system/aiid-166/workflow` | `motif/M-0018` | Workflow matches risk motif motif/M-0018, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-166/e4. |
| `system/aiid-172/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-172/e5. |
| `system/aiid-172/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-172/e3. |
| `system/aiid-172/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-172/e5. |
| `system/aiid-180/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-180/e1. |
| `system/aiid-180/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-180/e2. |
| `system/aiid-180/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-180/e4. |
| `system/aiid-180/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-180/e4. |
| `system/aiid-180/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-180/e3. |
| `system/aiid-180/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-180/e4. |
| `system/aiid-183/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-183/e4. |
| `system/aiid-183/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-183/e2. |
| `system/aiid-183/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-183/e4. |
| `system/aiid-186/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-186/e2. |
| `system/aiid-186/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-186/e4. |
| `system/aiid-206/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-206/e4. |
| `system/aiid-206/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-206/e2. |
| `system/aiid-206/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-206/e4. |
| `system/aiid-222/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-222/e1. |
| `system/aiid-222/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-222/e1. |
| `system/aiid-222/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-222/e4. |
| `system/aiid-222/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-222/e1. |
| `system/aiid-222/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/aiid-222/e4. |
| `system/aiid-222/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-222/e4. |
| `system/aiid-226/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-226/e3. |
| `system/aiid-226/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-226/e6. |
| `system/aiid-226/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-226/e2. |
| `system/aiid-226/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-226/e4. |
| `system/aiid-226/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-226/e6. |
| `system/aiid-238/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-238/e4. |
| `system/aiid-238/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-238/e2. |
| `system/aiid-238/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-238/e4. |
| `system/aiid-260/workflow` | `motif/M-0001` | Workflow matches risk motif motif/M-0001, which indicates risk "Decision bias" (risk/atlas-decision-bias); it manifests at system/aiid-260/e5. |
| `system/aiid-260/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-260/e1. |
| `system/aiid-260/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-260/e4. |
| `system/aiid-260/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-260/e5. |
| `system/aiid-260/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-260/e5. |
| `system/aiid-260/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-260/e3. |
| `system/aiid-260/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-260/e5. |
| `system/aiid-265/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-265/e1. |
| `system/aiid-265/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-265/e3. |
| `system/aiid-265/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/aiid-265/e4. |
| `system/aiid-265/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-265/e4. |
| `system/aiid-265/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-265/e2. |
| `system/aiid-265/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-265/e4. |
| `system/aiid-265/workflow` | `motif/M-0018` | Workflow matches risk motif motif/M-0018, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-265/e4. |
| `system/avid-AVID-2023-V001/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V001/e1. |
| `system/avid-AVID-2023-V001/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V001/e5. |
| `system/avid-AVID-2023-V001/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V001/e6. |
| `system/avid-AVID-2023-V001/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V001/e4. |
| `system/avid-AVID-2023-V001/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V001/e6. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V009/e1. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V009/e3. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V009/e4. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V009/e2. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V009/e4. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V009/e3. |
| `system/avid-AVID-2023-V009/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V009/e4. |
| `system/avid-AVID-2023-V011/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V011/e2. |
| `system/avid-AVID-2023-V011/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V011/e6. |
| `system/avid-AVID-2023-V012/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V012/e1. |
| `system/avid-AVID-2023-V012/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V012/e2. |
| `system/avid-AVID-2023-V012/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Evasion attack" (risk/atlas-evasion-attack); it manifests at system/avid-AVID-2023-V012/e4. |
| `system/avid-AVID-2023-V012/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V012/e3. |
| `system/avid-AVID-2023-V012/workflow` | `motif/M-0009` | Workflow matches risk motif motif/M-0009, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/avid-AVID-2023-V012/e4. |
| `system/avid-AVID-2026-R0059/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0059/e1. |
| `system/avid-AVID-2026-R0060/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0060/e1. |
| `system/avid-AVID-2026-R0060/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0060/e1. |
| `system/avid-AVID-2026-R0060/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0060/e4. |
| `system/avid-AVID-2026-R0061/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0061/e6. |
| `system/avid-AVID-2026-R0063/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0063/e1. |
| `system/avid-AVID-2026-R0063/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0063/e1. |
| `system/avid-AVID-2026-R0063/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0063/e6. |
| `system/avid-AVID-2026-R0064/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0064/e1. |
| `system/avid-AVID-2026-R0064/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0064/e1. |
| `system/avid-AVID-2026-R0064/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0064/e4. |
| `system/avid-AVID-2026-R0066/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0066/e1. |
| `system/avid-AVID-2026-R0067/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0067/e1. |
| `system/avid-AVID-2026-R0067/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0067/e1. |
| `system/avid-AVID-2026-R0067/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0067/e4. |
| `system/avid-AVID-2026-R0067/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0067/e1. |
| `system/avid-AVID-2026-R0067/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0067/e4. |
| `system/avid-AVID-2026-R0067/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0067/e4. |
| `system/avid-AVID-2026-R0068/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0068/e1. |
| `system/avid-AVID-2026-R0068/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0068/e1. |
| `system/avid-AVID-2026-R0068/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0068/e4. |
| `system/avid-AVID-2026-R0069/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0069/e1. |
| `system/avid-AVID-2026-R0069/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0069/e2. |
| `system/avid-AVID-2026-R0070/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0070/e1. |
| `system/avid-AVID-2026-R0070/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0070/e1. |
| `system/avid-AVID-2026-R0070/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0070/e6. |
| `system/avid-AVID-2026-R0071/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0071/e1. |
| `system/avid-AVID-2026-R0071/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0071/e1. |
| `system/avid-AVID-2026-R0071/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0071/e4. |
| `system/avid-AVID-2026-R0071/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0071/e1. |
| `system/avid-AVID-2026-R0071/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0071/e4. |
| `system/avid-AVID-2026-R0071/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0071/e4. |
| `system/avid-AVID-2026-R0072/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0072/e1. |
| `system/avid-AVID-2026-R0072/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0072/e1. |
| `system/avid-AVID-2026-R0072/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0072/e4. |
| `system/avid-AVID-2026-R0072/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0072/e1. |
| `system/avid-AVID-2026-R0072/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0072/e4. |
| `system/avid-AVID-2026-R0072/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0072/e4. |
| `system/avid-AVID-2026-R0073/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0073/e1. |
| `system/avid-AVID-2026-R0073/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0073/e6. |
| `system/avid-AVID-2026-R0073/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0073/e1. |
| `system/avid-AVID-2026-R0073/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0073/e5. |
| `system/avid-AVID-2026-R0074/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0074/e2. |
| `system/avid-AVID-2026-R0074/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0074/e2. |
| `system/avid-AVID-2026-R0074/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0074/e5. |
| `system/avid-AVID-2026-R0075/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0075/e1. |
| `system/avid-AVID-2026-R0075/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0075/e1. |
| `system/avid-AVID-2026-R0075/workflow` | `motif/M-0003` | Workflow matches risk motif motif/M-0003, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0075/e4. |
| `system/avid-AVID-2026-R0075/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0075/e1. |
| `system/avid-AVID-2026-R0075/workflow` | `motif/M-0004` | Workflow matches risk motif motif/M-0004, which indicates risk "Jailbreaking" (risk/atlas-jailbreaking); it manifests at system/avid-AVID-2026-R0075/e4. |
| `system/avid-AVID-2026-R0075/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0075/e4. |

## 4. Competency queries (`queries/*.rq`)

Not run: no `queries/*.rq` yet (see `queries/README.md`).

## 5. Dangling IRIs

PASS: 0 object IRIs in `http://example.org/airkg#` or `http://example.org/airkg/` that are never a subject.

## Reused vocabulary IRIs (existence check)

92 of 92 IRIs found in: `sources/_clones/dpv/2.3/dpv/dpv.ttl`, `sources/_clones/dpv/2.3/ai/ai.ttl`, `sources/_clones/dpv/2.3/legal/eu/aiact/eu-aiact.ttl`, `sources/_clones/dpv/2.3/tech/tech.ttl`, `sources/_clones/dpv/2.3/legal/eu/legal-eu.ttl`.

## Errors

none

## Warnings

- no competency queries yet (queries/*.rq, queries/expected.json)

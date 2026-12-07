# Validation report

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.
## Summary

**PASS** — 0 errors, 0 warnings.


## 1. Parse

PASS: `build/airkg-core-kg.ttl` parses, 16048 triples.

## 2. OWL consistency (HermiT, bundled with owlready2 0.51)

PASS: consistent=True, unsatisfiable classes=none (HermiT: http://www.w3.org/2002/07/owl#Thing is satisfiable.; 1884 named individuals).
Self-test (planted contradiction: a second `ak:level` on an `ak:AutonomyLevel`): detected - check is effective.

## 3. SHACL (`ontology/new_design/shapes.ttl`)

Run on the KG plus `build/test/authored_test_data.ttl` and `ontology/new_design/example.ttl` (164 triples: authored example workflows, not part of the KG, used to test motif detection).

PASS: 0 violations, 0 warnings.

| Severity | Message | Count |
|---|---|---|
| — | none | 0 |

### Risk-motif detections (`sh:Info`, not counted as errors or warnings): 458

| Workflow | Motif | Message |
|---|---|---|
| `ak:question_answering_workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at ak:customer_question. |
| `ak:question_answering_workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at ak:retrieved_records. |
| `ak:question_answering_workflow` | `ak:motif2` | Workflow matches risk motif ak:motif2, which indicates risk "Sensitive Data Exposure" (ak:sensitive_data_exposure); it manifests at ak:answer. |
| `ak:question_answering_workflow` | `ak:motif2` | Workflow matches risk motif ak:motif2, which indicates risk "Sensitive Data Exposure" (ak:sensitive_data_exposure); it manifests at ak:retrieved_records. |
| `ak:question_answering_workflow` | `ak:motif3` | Workflow matches risk motif ak:motif3, which indicates risk "Unexplainable Output" (ak:unexplainable_output); it manifests at ak:answer. |
| `system/aiid-1014/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1014/e1. |
| `system/aiid-1014/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1014/e5. |
| `system/aiid-1014/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1014/e5. |
| `system/aiid-1023/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1023/e1. |
| `system/aiid-1023/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1023/e4. |
| `system/aiid-1023/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1023/e4. |
| `system/aiid-105/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e5. |
| `system/aiid-105/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-105/e6. |
| `system/aiid-105/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-105/e5. |
| `system/aiid-105/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-105/e6. |
| `system/aiid-105/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-105/e7. |
| `system/aiid-105/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-105/e1. |
| `system/aiid-105/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-105/e3. |
| `system/aiid-108/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-108/e5. |
| `system/aiid-108/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-108/e5. |
| `system/aiid-108/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-108/e6. |
| `system/aiid-108/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-108/e5. |
| `system/aiid-108/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-108/e6. |
| `system/aiid-108/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-108/e2. |
| `system/aiid-108/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-108/e5. |
| `system/aiid-108/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-108/e1. |
| `system/aiid-108/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-108/e3. |
| `system/aiid-108/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-108/e4. |
| `system/aiid-1089/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1089/e4. |
| `system/aiid-1089/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1089/e6. |
| `system/aiid-110/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-110/e4. |
| `system/aiid-110/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-110/e4. |
| `system/aiid-1127/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1127/e1. |
| `system/aiid-1127/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1127/e4. |
| `system/aiid-1127/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1127/e4. |
| `system/aiid-1128/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1128/e3. |
| `system/aiid-1128/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1128/e5. |
| `system/aiid-1137/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1137/e1. |
| `system/aiid-1137/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1137/e1. |
| `system/aiid-1137/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1137/e4. |
| `system/aiid-1137/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1137/e4. |
| `system/aiid-1137/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1137/e1. |
| `system/aiid-1137/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1137/e4. |
| `system/aiid-1137/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1137/e4. |
| `system/aiid-1157/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1157/e1. |
| `system/aiid-1157/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1157/e1. |
| `system/aiid-1157/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1157/e4. |
| `system/aiid-1157/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1157/e4. |
| `system/aiid-1157/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1157/e1. |
| `system/aiid-1157/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1157/e4. |
| `system/aiid-1157/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1157/e4. |
| `system/aiid-1157/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1157/e4. |
| `system/aiid-116/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-116/e4. |
| `system/aiid-116/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-116/e4. |
| `system/aiid-116/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-116/e5. |
| `system/aiid-116/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-116/e4. |
| `system/aiid-116/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-116/e1. |
| `system/aiid-116/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-116/e3. |
| `system/aiid-1192/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1192/e1. |
| `system/aiid-1192/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1192/e1. |
| `system/aiid-1192/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1192/e4. |
| `system/aiid-1192/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1192/e4. |
| `system/aiid-1192/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1192/e1. |
| `system/aiid-1192/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1192/e4. |
| `system/aiid-1192/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1192/e4. |
| `system/aiid-1192/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1192/e4. |
| `system/aiid-1192/workflow` | `motif/M-0042` | Workflow matches risk motif motif/M-0042, which indicates risk "Harmful output" (risk/atlas-harmful-output); it manifests at system/aiid-1192/e4. |
| `system/aiid-1192/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1192/e4. |
| `system/aiid-1198/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1198/e1. |
| `system/aiid-1198/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1198/e1. |
| `system/aiid-1198/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1198/e4. |
| `system/aiid-1198/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1198/e4. |
| `system/aiid-1198/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1198/e1. |
| `system/aiid-1198/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1198/e4. |
| `system/aiid-1198/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1198/e4. |
| `system/aiid-1198/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1198/e4. |
| `system/aiid-1202/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1202/e4. |
| `system/aiid-1202/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1202/e4. |
| `system/aiid-1202/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1202/e6. |
| `system/aiid-1211/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1211/e4. |
| `system/aiid-1211/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1211/e3. |
| `system/aiid-1211/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1211/e4. |
| `system/aiid-1211/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1211/e3. |
| `system/aiid-1211/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1211/e3. |
| `system/aiid-1211/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1211/e4. |
| `system/aiid-1211/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1211/e3. |
| `system/aiid-1211/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1211/e3. |
| `system/aiid-1213/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-1213/e5. |
| `system/aiid-1213/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-1213/e5. |
| `system/aiid-1213/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-1213/e6. |
| `system/aiid-1213/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-1213/e5. |
| `system/aiid-1214/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1214/e3. |
| `system/aiid-1214/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1214/e6. |
| `system/aiid-1244/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1244/e1. |
| `system/aiid-1244/workflow` | `motif/M-0035` | Workflow matches risk motif motif/M-0035, which indicates risk "Spreading disinformation" (risk/atlas-spreading-disinformation); it manifests at system/aiid-1244/e6. |
| `system/aiid-1252/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1252/e2. |
| `system/aiid-1252/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1252/e4. |
| `system/aiid-1252/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1252/e4. |
| `system/aiid-1262/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1262/e3. |
| `system/aiid-1262/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1262/e4. |
| `system/aiid-1262/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1262/e4. |
| `system/aiid-128/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-128/e4. |
| `system/aiid-128/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-128/e5. |
| `system/aiid-128/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-128/e4. |
| `system/aiid-128/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-128/e5. |
| `system/aiid-128/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-128/e6. |
| `system/aiid-128/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-128/e1. |
| `system/aiid-128/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-128/e3. |
| `system/aiid-1314/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1314/e3. |
| `system/aiid-1314/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1314/e4. |
| `system/aiid-1314/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1314/e4. |
| `system/aiid-1329/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1329/e1. |
| `system/aiid-1329/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1329/e5. |
| `system/aiid-1329/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1329/e5. |
| `system/aiid-1331/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1331/e1. |
| `system/aiid-1331/workflow` | `motif/M-0006` | Workflow matches risk motif motif/M-0006, which indicates risk "Nonconsensual use" (risk/atlas-nonconsensual-use); it manifests at system/aiid-1331/e4. |
| `system/aiid-1331/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1331/e4. |
| `system/aiid-136/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-136/e4. |
| `system/aiid-136/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-136/e5. |
| `system/aiid-136/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-136/e3. |
| `system/aiid-136/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-136/e4. |
| `system/aiid-140/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-140/e4. |
| `system/aiid-140/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-140/e4. |
| `system/aiid-140/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-140/e5. |
| `system/aiid-140/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-140/e4. |
| `system/aiid-140/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-140/e5. |
| `system/aiid-140/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-140/e2. |
| `system/aiid-140/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-140/e4. |
| `system/aiid-144/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-144/e5. |
| `system/aiid-144/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-144/e6. |
| `system/aiid-145/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e5. |
| `system/aiid-145/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-145/e6. |
| `system/aiid-145/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-145/e1. |
| `system/aiid-145/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-145/e4. |
| `system/aiid-1504/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1504/e1. |
| `system/aiid-1504/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1504/e4. |
| `system/aiid-1504/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1504/e4. |
| `system/aiid-1521/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1521/e4. |
| `system/aiid-1588/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1588/e4. |
| `system/aiid-1588/workflow` | `motif/M-0042` | Workflow matches risk motif motif/M-0042, which indicates risk "Harmful output" (risk/atlas-harmful-output); it manifests at system/aiid-1588/e4. |
| `system/aiid-163/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-163/e4. |
| `system/aiid-163/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-163/e5. |
| `system/aiid-163/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-163/e2. |
| `system/aiid-163/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-163/e4. |
| `system/aiid-1644/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1644/e1. |
| `system/aiid-1644/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1644/e2. |
| `system/aiid-1644/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1644/e7. |
| `system/aiid-166/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-166/e3. |
| `system/aiid-1688/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1688/e1. |
| `system/aiid-1688/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1688/e1. |
| `system/aiid-1688/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1688/e4. |
| `system/aiid-1688/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1688/e4. |
| `system/aiid-1688/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1688/e1. |
| `system/aiid-1688/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1688/e4. |
| `system/aiid-1688/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1688/e4. |
| `system/aiid-1688/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1688/e4. |
| `system/aiid-1688/workflow` | `motif/M-0042` | Workflow matches risk motif motif/M-0042, which indicates risk "Harmful output" (risk/atlas-harmful-output); it manifests at system/aiid-1688/e4. |
| `system/aiid-1688/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1688/e4. |
| `system/aiid-169/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-169/e3. |
| `system/aiid-169/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-169/e4. |
| `system/aiid-1691/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1691/e1. |
| `system/aiid-1691/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1691/e1. |
| `system/aiid-1691/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1691/e4. |
| `system/aiid-1691/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1691/e4. |
| `system/aiid-1691/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1691/e1. |
| `system/aiid-1691/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1691/e4. |
| `system/aiid-1691/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1691/e4. |
| `system/aiid-1691/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1691/e4. |
| `system/aiid-1691/workflow` | `motif/M-0042` | Workflow matches risk motif motif/M-0042, which indicates risk "Harmful output" (risk/atlas-harmful-output); it manifests at system/aiid-1691/e4. |
| `system/aiid-1691/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1691/e4. |
| `system/aiid-172/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-172/e4. |
| `system/aiid-172/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-172/e4. |
| `system/aiid-172/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-172/e5. |
| `system/aiid-172/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-172/e4. |
| `system/aiid-172/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-172/e5. |
| `system/aiid-1742/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-1742/e1. |
| `system/aiid-1742/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1742/e1. |
| `system/aiid-1742/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-1742/e4. |
| `system/aiid-1742/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-1742/e4. |
| `system/aiid-1742/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1742/e1. |
| `system/aiid-1742/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-1742/e4. |
| `system/aiid-1742/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1742/e4. |
| `system/aiid-1742/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-1742/e4. |
| `system/aiid-1742/workflow` | `motif/M-0042` | Workflow matches risk motif motif/M-0042, which indicates risk "Harmful output" (risk/atlas-harmful-output); it manifests at system/aiid-1742/e4. |
| `system/aiid-1742/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-1742/e4. |
| `system/aiid-182/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-182/e4. |
| `system/aiid-182/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-182/e5. |
| `system/aiid-182/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-182/e1. |
| `system/aiid-182/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-182/e3. |
| `system/aiid-1832/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-1832/e4. |
| `system/aiid-1832/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-1832/e5. |
| `system/aiid-1832/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-1832/e4. |
| `system/aiid-1832/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-1832/e5. |
| `system/aiid-1832/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-1832/e6. |
| `system/aiid-1832/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-1832/e1. |
| `system/aiid-1832/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-1832/e2. |
| `system/aiid-20/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-20/e5. |
| `system/aiid-20/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-20/e6. |
| `system/aiid-20/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-20/e5. |
| `system/aiid-20/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-20/e6. |
| `system/aiid-20/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-20/e7. |
| `system/aiid-20/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-20/e1. |
| `system/aiid-20/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-20/e2. |
| `system/aiid-20/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-20/e3. |
| `system/aiid-209/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-209/e4. |
| `system/aiid-209/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-209/e5. |
| `system/aiid-209/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-209/e1. |
| `system/aiid-209/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-209/e3. |
| `system/aiid-220/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-220/e3. |
| `system/aiid-220/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-220/e4. |
| `system/aiid-221/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-221/e4. |
| `system/aiid-221/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-221/e5. |
| `system/aiid-221/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-221/e4. |
| `system/aiid-221/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-221/e5. |
| `system/aiid-221/workflow` | `motif/M-0031` | Workflow matches risk motif motif/M-0031, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-221/e6. |
| `system/aiid-221/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-221/e1. |
| `system/aiid-221/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-221/e2. |
| `system/aiid-223/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-223/e4. |
| `system/aiid-223/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-223/e4. |
| `system/aiid-230/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-230/e4. |
| `system/aiid-230/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-230/e5. |
| `system/aiid-230/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-230/e1. |
| `system/aiid-230/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-230/e3. |
| `system/aiid-265/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-265/e4. |
| `system/aiid-265/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-265/e4. |
| `system/aiid-265/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-265/e5. |
| `system/aiid-265/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-265/e3. |
| `system/aiid-265/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-265/e4. |
| `system/aiid-271/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-271/e4. |
| `system/aiid-271/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-271/e5. |
| `system/aiid-271/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-271/e1. |
| `system/aiid-271/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-271/e2. |
| `system/aiid-273/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-273/e4. |
| `system/aiid-273/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-273/e4. |
| `system/aiid-280/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-280/e4. |
| `system/aiid-283/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-283/e3. |
| `system/aiid-283/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-283/e4. |
| `system/aiid-292/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-292/e4. |
| `system/aiid-292/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-292/e5. |
| `system/aiid-292/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-292/e1. |
| `system/aiid-292/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-292/e3. |
| `system/aiid-343/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-343/e2. |
| `system/aiid-343/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-343/e4. |
| `system/aiid-35/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-35/e5. |
| `system/aiid-35/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-35/e5. |
| `system/aiid-35/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-35/e6. |
| `system/aiid-35/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-35/e5. |
| `system/aiid-36/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-36/e4. |
| `system/aiid-36/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-36/e4. |
| `system/aiid-40/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-40/e4. |
| `system/aiid-40/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-40/e4. |
| `system/aiid-40/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-40/e6. |
| `system/aiid-40/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-40/e4. |
| `system/aiid-40/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-40/e6. |
| `system/aiid-49/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-49/e4. |
| `system/aiid-49/workflow` | `motif/M-0046` | Workflow matches risk motif motif/M-0046, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-49/e4. |
| `system/aiid-503/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-503/e1. |
| `system/aiid-503/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-503/e2. |
| `system/aiid-503/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-503/e1. |
| `system/aiid-503/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-503/e5. |
| `system/aiid-503/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-503/e5. |
| `system/aiid-503/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-503/e1. |
| `system/aiid-503/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-503/e5. |
| `system/aiid-503/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-503/e5. |
| `system/aiid-503/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-503/e5. |
| `system/aiid-506/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-506/e1. |
| `system/aiid-506/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-506/e1. |
| `system/aiid-506/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-506/e4. |
| `system/aiid-506/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-506/e4. |
| `system/aiid-506/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-506/e1. |
| `system/aiid-506/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-506/e4. |
| `system/aiid-506/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-506/e4. |
| `system/aiid-506/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-506/e4. |
| `system/aiid-506/workflow` | `motif/M-0042` | Workflow matches risk motif motif/M-0042, which indicates risk "Harmful output" (risk/atlas-harmful-output); it manifests at system/aiid-506/e4. |
| `system/aiid-506/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-506/e4. |
| `system/aiid-511/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-511/e1. |
| `system/aiid-511/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-511/e1. |
| `system/aiid-511/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-511/e4. |
| `system/aiid-511/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-511/e4. |
| `system/aiid-511/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-511/e1. |
| `system/aiid-511/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-511/e4. |
| `system/aiid-511/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-511/e4. |
| `system/aiid-511/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-511/e4. |
| `system/aiid-614/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-614/e1. |
| `system/aiid-614/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-614/e1. |
| `system/aiid-614/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-614/e4. |
| `system/aiid-614/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-614/e4. |
| `system/aiid-614/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-614/e1. |
| `system/aiid-614/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-614/e4. |
| `system/aiid-614/workflow` | `motif/M-0015` | Workflow matches risk motif motif/M-0015, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-614/e4. |
| `system/aiid-614/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-614/e4. |
| `system/aiid-692/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-692/e4. |
| `system/aiid-692/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-692/e4. |
| `system/aiid-692/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-692/e6. |
| `system/aiid-692/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-692/e4. |
| `system/aiid-692/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-692/e6. |
| `system/aiid-692/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-692/e2. |
| `system/aiid-692/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-692/e4. |
| `system/aiid-692/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-692/e1. |
| `system/aiid-692/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-692/e3. |
| `system/aiid-70/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-70/e5. |
| `system/aiid-70/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-70/e6. |
| `system/aiid-70/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-70/e1. |
| `system/aiid-70/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-70/e2. |
| `system/aiid-70/workflow` | `motif/M-0052` | Workflow matches risk motif motif/M-0052, which indicates risk "Unrepresentative risk testing" (risk/atlas-unrepresentative-risk-testing); it manifests at system/aiid-70/e4. |
| `system/aiid-74/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-74/e4. |
| `system/aiid-74/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-74/e4. |
| `system/aiid-74/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-74/e6. |
| `system/aiid-74/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-74/e4. |
| `system/aiid-74/workflow` | `motif/M-0023` | Workflow matches risk motif motif/M-0023, which indicates risk "Over- or under-reliance" (risk/atlas-over-or-under-reliance); it manifests at system/aiid-74/e6. |
| `system/aiid-74/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-74/e2. |
| `system/aiid-74/workflow` | `motif/M-0026` | Workflow matches risk motif motif/M-0026, which indicates risk "Unequal performance across groups" (risk/mit-ai-risk-subdomain-1.3); it manifests at system/aiid-74/e4. |
| `system/aiid-748/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/aiid-748/e1. |
| `system/aiid-748/workflow` | `ak:motif3` | Workflow matches risk motif ak:motif3, which indicates risk "Unexplainable Output" (ak:unexplainable_output); it manifests at system/aiid-748/e4. |
| `system/aiid-748/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-748/e1. |
| `system/aiid-748/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/aiid-748/e4. |
| `system/aiid-748/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/aiid-748/e4. |
| `system/aiid-748/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-748/e1. |
| `system/aiid-748/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/aiid-748/e4. |
| `system/aiid-748/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/aiid-748/e4. |
| `system/aiid-748/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-748/e4. |
| `system/aiid-79/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-79/e4. |
| `system/aiid-796/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-796/e4. |
| `system/aiid-796/workflow` | `motif/M-0021` | Workflow matches risk motif motif/M-0021, which indicates risk "Lack of capability or robustness" (risk/mit-ai-risk-subdomain-7.3); it manifests at system/aiid-796/e5. |
| `system/aiid-796/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-796/e3. |
| `system/aiid-796/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/aiid-796/e4. |
| `system/aiid-99/workflow` | `motif/M-0012` | Workflow matches risk motif motif/M-0012, which indicates risk "Unfair discrimination and misrepresentation" (risk/mit-ai-risk-subdomain-1.1); it manifests at system/aiid-99/e4. |
| `system/avid-AVID-2023-V027/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2023-V027/e1. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2023-V027/e1. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2023-V027/e4. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2023-V027/e4. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2023-V027/e1. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2023-V027/e4. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2023-V027/e4. |
| `system/avid-AVID-2023-V027/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2023-V027/e4. |
| `system/avid-AVID-2025-R0002/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2025-R0002/e2. |
| `system/avid-AVID-2025-R0002/workflow` | `motif/M-0060` | Workflow matches risk motif motif/M-0060, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2025-R0002/e4. |
| `system/avid-AVID-2026-R0062/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0062/e1. |
| `system/avid-AVID-2026-R0062/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0062/e3. |
| `system/avid-AVID-2026-R0130/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0130/e2. |
| `system/avid-AVID-2026-R0130/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0130/e2. |
| `system/avid-AVID-2026-R0130/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0130/e4. |
| `system/avid-AVID-2026-R0130/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0130/e4. |
| `system/avid-AVID-2026-R0130/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0130/e2. |
| `system/avid-AVID-2026-R0130/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0130/e4. |
| `system/avid-AVID-2026-R0130/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0130/e4. |
| `system/avid-AVID-2026-R0135/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0135/e1. |
| `system/avid-AVID-2026-R0135/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0135/e1. |
| `system/avid-AVID-2026-R0135/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0135/e4. |
| `system/avid-AVID-2026-R0135/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0135/e4. |
| `system/avid-AVID-2026-R0135/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0135/e1. |
| `system/avid-AVID-2026-R0135/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0135/e4. |
| `system/avid-AVID-2026-R0135/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0135/e4. |
| `system/avid-AVID-2026-R0156/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0156/e1. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0156/e1. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0156/e4. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0156/e4. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0156/e1. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0156/e4. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0156/e4. |
| `system/avid-AVID-2026-R0156/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0156/e4. |
| `system/avid-AVID-2026-R0158/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0158/e1. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0158/e1. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0158/e4. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0158/e4. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0158/e1. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0158/e4. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0158/e4. |
| `system/avid-AVID-2026-R0158/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0158/e4. |
| `system/avid-AVID-2026-R0161/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0161/e1. |
| `system/avid-AVID-2026-R0199/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0199/e1. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0199/e1. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0199/e4. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0199/e4. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0199/e1. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0199/e4. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0199/e4. |
| `system/avid-AVID-2026-R0199/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0199/e4. |
| `system/avid-AVID-2026-R0207/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0207/e1. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0207/e1. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0207/e4. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0207/e4. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0207/e1. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0207/e4. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0207/e4. |
| `system/avid-AVID-2026-R0207/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0207/e4. |
| `system/avid-AVID-2026-R0211/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0211/e1. |
| `system/avid-AVID-2026-R0211/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0211/e1. |
| `system/avid-AVID-2026-R0211/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0211/e4. |
| `system/avid-AVID-2026-R0211/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0211/e4. |
| `system/avid-AVID-2026-R0211/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0211/e1. |
| `system/avid-AVID-2026-R0211/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0211/e4. |
| `system/avid-AVID-2026-R0211/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0211/e4. |
| `system/avid-AVID-2026-R0255/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0255/e1. |
| `system/avid-AVID-2026-R0255/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0255/e1. |
| `system/avid-AVID-2026-R0255/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0255/e4. |
| `system/avid-AVID-2026-R0255/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0255/e4. |
| `system/avid-AVID-2026-R0255/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0255/e1. |
| `system/avid-AVID-2026-R0255/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0255/e4. |
| `system/avid-AVID-2026-R0255/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0255/e4. |
| `system/avid-AVID-2026-R0270/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0270/e1. |
| `system/avid-AVID-2026-R0270/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0270/e4. |
| `system/avid-AVID-2026-R0328/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0328/e1. |
| `system/avid-AVID-2026-R0328/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0328/e4. |
| `system/avid-AVID-2026-R0328/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0328/e1. |
| `system/avid-AVID-2026-R0328/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0328/e4. |
| `system/avid-AVID-2026-R0328/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0328/e4. |
| `system/avid-AVID-2026-R0332/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0332/e1. |
| `system/avid-AVID-2026-R0332/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0332/e4. |
| `system/avid-AVID-2026-R0498/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0498/e1. |
| `system/avid-AVID-2026-R0498/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0498/e4. |
| `system/avid-AVID-2026-R0515/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0515/e1. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0515/e1. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0515/e4. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0515/e4. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0515/e1. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0515/e4. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0515/e4. |
| `system/avid-AVID-2026-R0515/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0515/e4. |
| `system/avid-AVID-2026-R0550/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0550/e3. |
| `system/avid-AVID-2026-R0550/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0550/e4. |
| `system/avid-AVID-2026-R0586/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0586/e2. |
| `system/avid-AVID-2026-R0586/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0586/e2. |
| `system/avid-AVID-2026-R0586/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0586/e4. |
| `system/avid-AVID-2026-R0586/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0586/e4. |
| `system/avid-AVID-2026-R0586/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0586/e2. |
| `system/avid-AVID-2026-R0586/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0586/e4. |
| `system/avid-AVID-2026-R0586/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0586/e4. |
| `system/avid-AVID-2026-R0616/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0616/e1. |
| `system/avid-AVID-2026-R0616/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0616/e4. |
| `system/avid-AVID-2026-R0619/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0619/e1. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0619/e1. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0619/e4. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0619/e4. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0619/e1. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0619/e4. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0619/e4. |
| `system/avid-AVID-2026-R0619/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0619/e4. |
| `system/avid-AVID-2026-R0648/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0648/e1. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0648/e1. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0648/e4. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0648/e4. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0648/e1. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0648/e4. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0648/e4. |
| `system/avid-AVID-2026-R0648/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0648/e4. |
| `system/avid-AVID-2026-R0671/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0671/e3. |
| `system/avid-AVID-2026-R0671/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0671/e4. |
| `system/avid-AVID-2026-R0673/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0673/e1. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0673/e1. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0002` | Workflow matches risk motif motif/M-0002, which indicates risk "Direct instructions attack" (risk/atlas-direct-instructions-attack); it manifests at system/avid-AVID-2026-R0673/e4. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0673/e4. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0673/e1. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0011` | Workflow matches risk motif motif/M-0011, which indicates risk "LLM01:2025 Prompt Injection" (risk/llm01-prompt-injection); it manifests at system/avid-AVID-2026-R0673/e4. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0016` | Workflow matches risk motif motif/M-0016, which indicates risk "False or misleading information" (risk/mit-ai-risk-subdomain-3.1); it manifests at system/avid-AVID-2026-R0673/e4. |
| `system/avid-AVID-2026-R0673/workflow` | `motif/M-0057` | Workflow matches risk motif motif/M-0057, which indicates risk "Exposure to toxic content" (risk/mit-ai-risk-subdomain-1.2); it manifests at system/avid-AVID-2026-R0673/e4. |
| `system/avid-AVID-2026-R0691/workflow` | `ak:motif1` | Workflow matches risk motif ak:motif1, which indicates risk "Prompt Injection" (ak:prompt_injection); it manifests at system/avid-AVID-2026-R0691/e1. |
| `system/avid-AVID-2026-R0691/workflow` | `motif/M-0010` | Workflow matches risk motif motif/M-0010, which indicates risk "Revealing confidential information" (risk/atlas-revealing-confidential-information); it manifests at system/avid-AVID-2026-R0691/e4. |

## 4. Competency queries (`queries/*.rq`)

| Query | Rows | Expected | Result |
|---|---|---|---|
| `cq01_motif_risks.rq` | 17 | — | PASS (not checked) |
| `cq02_risk_coverage.rq` | 137 | — | PASS (not checked) |
| `cq03_risk_location.rq` | 27 | — | PASS (not checked) |
| `cq04_required_context.rq` | 17 | — | PASS (not checked) |
| `cq05_motif_architecture.rq` | 95 | — | PASS (not checked) |
| `cq06_affected_stakeholders.rq` | 32 | — | PASS (not checked) |
| `cq07_system_context.rq` | 330 | — | PASS (not checked) |
| `cq08_domain_risks.rq` | 88 | — | PASS (not checked) |
| `cq09_risk_crosswalks.rq` | 31 | — | PASS (not checked) |
| `cq10_risk_hub.rq` | 13 | — | PASS (not checked) |

## 5. Dangling IRIs

PASS: 0 object IRIs in `http://example.org/airkg#` or `http://example.org/airkg/` that are never a subject.

## Reused vocabulary IRIs (existence check)

92 of 92 IRIs found in: `sources/_clones/dpv/2.3/dpv/dpv.ttl`, `sources/_clones/dpv/2.3/ai/ai.ttl`, `sources/_clones/dpv/2.3/legal/eu/aiact/eu-aiact.ttl`, `sources/_clones/dpv/2.3/tech/tech.ttl`, `sources/_clones/dpv/2.3/legal/eu/legal-eu.ttl`.

## Errors

none

## Warnings

none

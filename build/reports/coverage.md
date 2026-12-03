# Risk coverage: risk motifs and mitigations

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.

Nothing here is asserted in the graph. *Motif* = at least one `ak:RiskMotif` indicates the risk, or a risk linked to it by `skos:exactMatch`/`skos:closeMatch`. *Mitigation* = at least one `ak:mitigates` link. Machine-readable: `build/reports/coverage.csv`.

## Summary per catalogue

| Catalogue | Risks | With a risk motif | With a mitigation |
|---|---|---|---|
| authored | 3 | 3 | 2 |
| ibm | 99 | 0 | 30 |
| mit | 24 | 0 | 0 |
| owasp | 10 | 0 | 7 |
| **all** | 136 | 3 | 39 |

## Risks with a motif or a mitigation

| Risk | Catalogue | Motif coverage | Motifs | Mitigations |
|---|---|---|---|---|
| Prompt Injection (`ak:prompt_injection`) | authored | direct | ak:motif1 | 1 |
| Sensitive Data Exposure (`ak:sensitive_data_exposure`) | authored | direct | ak:motif2 | 0 |
| Unexplainable Output (`ak:unexplainable_output`) | authored | direct | ak:motif3 | 1 |
| Attribute inference attack (`risk/atlas-attribute-inference-attack`) | ibm | none | — | 3 |
| Confidential data in prompt (`risk/atlas-confidential-data-in-prompt`) | ibm | none | — | 3 |
| Confidential information in data (`risk/atlas-confidential-information-in-data`) | ibm | none | — | 3 |
| Data acquisition restrictions (`risk/atlas-data-acquisition`) | ibm | none | — | 3 |
| Data contamination (`risk/atlas-data-contamination`) | ibm | none | — | 3 |
| Improper data curation (`risk/atlas-data-curation`) | ibm | none | — | 3 |
| Data poisoning (`risk/atlas-data-poisoning`) | ibm | none | — | 3 |
| Uncertain data provenance (`risk/atlas-data-provenance`) | ibm | none | — | 3 |
| Data usage rights restrictions (`risk/atlas-data-usage-rights`) | ibm | none | — | 3 |
| Exposing personal information (`risk/atlas-exposing-personal-information`) | ibm | none | — | 3 |
| Hallucination (`risk/atlas-hallucination`) | ibm | none | — | 3 |
| Harmful code generation (`risk/atlas-harmful-code-generation`) | ibm | none | — | 3 |
| Improper retraining (`risk/atlas-improper-retraining`) | ibm | none | — | 3 |
| Inaccessible training data (`risk/atlas-inaccessible-training-data`) | ibm | none | — | 3 |
| Incomplete advice (`risk/atlas-incomplete-advice`) | ibm | none | — | 3 |
| IP information in prompt (`risk/atlas-ip-information-in-prompt`) | ibm | none | — | 3 |
| Jailbreaking (`risk/atlas-jailbreaking`) | ibm | none | — | 3 |
| Lack of data transparency (`risk/atlas-lack-of-data-transparency`) | ibm | none | — | 3 |
| Membership inference attack (`risk/atlas-membership-inference-attack`) | ibm | none | — | 3 |
| Model usage rights restrictions (`risk/atlas-model-usage-rights`) | ibm | none | — | 3 |
| Over- or under-reliance (`risk/atlas-over-or-under-reliance`) | ibm | none | — | 3 |
| Personal information in data (`risk/atlas-personal-information-in-data`) | ibm | none | — | 3 |
| Personal information in prompt (`risk/atlas-personal-information-in-prompt`) | ibm | none | — | 3 |
| Prompt injection attack (`risk/atlas-prompt-injection`) | ibm | none | — | 3 |
| Prompt leaking (`risk/atlas-prompt-leaking`) | ibm | none | — | 3 |
| Prompt priming (`risk/atlas-prompt-priming`) | ibm | none | — | 3 |
| Reidentification (`risk/atlas-reidentification`) | ibm | none | — | 3 |
| Revealing confidential information (`risk/atlas-revealing-confidential-information`) | ibm | none | — | 3 |
| Spreading disinformation (`risk/atlas-spreading-disinformation`) | ibm | none | — | 3 |
| Untraceable attribution (`risk/atlas-untraceable-attribution`) | ibm | none | — | 3 |
| LLM01:2025 Prompt Injection (`risk/llm01-prompt-injection`) | owasp | none | — | 8 |
| LLM02:2025 Sensitive Information Disclosure (`risk/llm022025-sensitive-information-disclosure`) | owasp | none | — | 16 |
| LLM03:2025 Supply Chain (`risk/llm032025-supply-chain`) | owasp | none | — | 21 |
| LLM04: Data and Model Poisoning (`risk/llm042025-data-and-model-poisoning`) | owasp | none | — | 3 |
| LLM05:2025 Improper Output Handling (`risk/llm052025-improper-output-handling`) | owasp | none | — | 3 |
| LLM06:2025 Excessive Agency (`risk/llm062025-excessive-agency`) | owasp | none | — | 3 |
| LLM09:2025 Misinformation (`risk/llm092025-misinformation`) | owasp | none | — | 12 |

Risks with neither: 96 (listed in `coverage.csv`).

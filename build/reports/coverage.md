# Risk coverage: risk motifs and mitigations

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.

Nothing here is asserted in the graph. *Motif* = at least one `ak:RiskMotif` indicates the risk, or a risk linked to it by `skos:exactMatch`/`skos:closeMatch`, or a narrower risk (`skos:broadMatch`). *Mitigation* = at least one `ak:mitigates` link. Machine-readable: `build/reports/coverage.csv`.

## Summary per catalogue

| Catalogue | Risks | With a risk motif | With a mitigation |
|---|---|---|---|
| ibm | 99 | 10 | 30 |
| mit | 24 | 8 | 0 |
| owasp | 10 | 3 | 7 |
| **all** | 133 | 21 | 37 |

## Risks with a motif or a mitigation

| Risk | Catalogue | Motif coverage | Motifs | Mitigations |
|---|---|---|---|---|
| Attribute inference attack (`risk/atlas-attribute-inference-attack`) | ibm | none | — | 3 |
| Confidential data in prompt (`risk/atlas-confidential-data-in-prompt`) | ibm | none | — | 3 |
| Confidential information in data (`risk/atlas-confidential-information-in-data`) | ibm | none | — | 3 |
| Data acquisition restrictions (`risk/atlas-data-acquisition`) | ibm | none | — | 3 |
| Data contamination (`risk/atlas-data-contamination`) | ibm | none | — | 3 |
| Improper data curation (`risk/atlas-data-curation`) | ibm | none | — | 3 |
| Data poisoning (`risk/atlas-data-poisoning`) | ibm | none | — | 3 |
| Uncertain data provenance (`risk/atlas-data-provenance`) | ibm | none | — | 3 |
| Data usage rights restrictions (`risk/atlas-data-usage-rights`) | ibm | none | — | 3 |
| Decision bias (`risk/atlas-decision-bias`) | ibm | direct | motif/M-0006 | 0 |
| Direct instructions attack (`risk/atlas-direct-instructions-attack`) | ibm | direct | motif/M-0007 | 0 |
| Encoded interactions attack (`risk/atlas-encoded-interactions-attack`) | ibm | direct | motif/M-0009 | 0 |
| Exposing personal information (`risk/atlas-exposing-personal-information`) | ibm | none | — | 3 |
| Hallucination (`risk/atlas-hallucination`) | ibm | none | — | 3 |
| Harmful code generation (`risk/atlas-harmful-code-generation`) | ibm | none | — | 3 |
| Improper retraining (`risk/atlas-improper-retraining`) | ibm | none | — | 3 |
| Inaccessible training data (`risk/atlas-inaccessible-training-data`) | ibm | none | — | 3 |
| Incomplete advice (`risk/atlas-incomplete-advice`) | ibm | direct | motif/M-0109 | 3 |
| IP information in prompt (`risk/atlas-ip-information-in-prompt`) | ibm | none | — | 3 |
| Jailbreaking (`risk/atlas-jailbreaking`) | ibm | direct | motif/M-0024 | 3 |
| Lack of data transparency (`risk/atlas-lack-of-data-transparency`) | ibm | none | — | 3 |
| Membership inference attack (`risk/atlas-membership-inference-attack`) | ibm | direct | motif/M-0027 | 3 |
| Model usage rights restrictions (`risk/atlas-model-usage-rights`) | ibm | none | — | 3 |
| Nonconsensual use (`risk/atlas-nonconsensual-use`) | ibm | direct | motif/M-0029 motif/M-0032 motif/M-0033 | 0 |
| Over- or under-reliance (`risk/atlas-over-or-under-reliance`) | ibm | direct | motif/M-0035 | 3 |
| Personal information in data (`risk/atlas-personal-information-in-data`) | ibm | none | — | 3 |
| Personal information in prompt (`risk/atlas-personal-information-in-prompt`) | ibm | none | — | 3 |
| Poor model accuracy (`risk/atlas-poor-model-accuracy`) | ibm | direct | motif/M-0037 motif/M-0139 motif/M-0173 | 0 |
| Prompt injection attack (`risk/atlas-prompt-injection`) | ibm | via narrower risk | motif/M-0007 motif/M-0009 | 3 |
| Prompt leaking (`risk/atlas-prompt-leaking`) | ibm | none | — | 3 |
| Prompt priming (`risk/atlas-prompt-priming`) | ibm | none | — | 3 |
| Reidentification (`risk/atlas-reidentification`) | ibm | none | — | 3 |
| Revealing confidential information (`risk/atlas-revealing-confidential-information`) | ibm | none | — | 3 |
| Spreading disinformation (`risk/atlas-spreading-disinformation`) | ibm | none | — | 3 |
| Untraceable attribution (`risk/atlas-untraceable-attribution`) | ibm | none | — | 3 |
| Unfair discrimination and misrepresentation (`risk/mit-ai-risk-subdomain-1.1`) | mit | direct | motif/M-0061 motif/M-0062 | 0 |
| Exposure to toxic content (`risk/mit-ai-risk-subdomain-1.2`) | mit | direct | motif/M-0067 motif/M-0068 | 0 |
| Unequal performance across groups (`risk/mit-ai-risk-subdomain-1.3`) | mit | direct | motif/M-0072 | 0 |
| Compromise of privacy by obtaining, leaking or correctly inferring sensitive information (`risk/mit-ai-risk-subdomain-2.1`) | mit | direct | motif/M-0078 motif/M-0115 | 0 |
| False or misleading information (`risk/mit-ai-risk-subdomain-3.1`) | mit | direct | motif/M-0084 motif/M-0087 | 0 |
| Disinformation, surveillance, and influence at scale (`risk/mit-ai-risk-subdomain-4.1`) | mit | direct | motif/M-0090 | 0 |
| Fraud, scams, and targeted manipulation (`risk/mit-ai-risk-subdomain-4.3`) | mit | direct | motif/M-0094 | 0 |
| Lack of capability or robustness (`risk/mit-ai-risk-subdomain-7.3`) | mit | direct | motif/M-0101 | 0 |
| LLM01:2025 Prompt Injection (`risk/llm01-prompt-injection`) | owasp | via narrower risk | motif/M-0024 | 8 |
| LLM02:2025 Sensitive Information Disclosure (`risk/llm022025-sensitive-information-disclosure`) | owasp | none | — | 16 |
| LLM03:2025 Supply Chain (`risk/llm032025-supply-chain`) | owasp | none | — | 21 |
| LLM04: Data and Model Poisoning (`risk/llm042025-data-and-model-poisoning`) | owasp | none | — | 3 |
| LLM05:2025 Improper Output Handling (`risk/llm052025-improper-output-handling`) | owasp | none | — | 3 |
| LLM06:2025 Excessive Agency (`risk/llm062025-excessive-agency`) | owasp | direct | motif/M-0058 | 3 |
| LLM09:2025 Misinformation (`risk/llm092025-misinformation`) | owasp | direct | motif/M-0059 motif/M-0109 | 12 |

Risks with neither: 83 (listed in `coverage.csv`).

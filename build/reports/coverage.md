# Risk coverage: risk patterns and mitigations

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.

Nothing here is asserted in the graph. *Pattern* = at least one risk pattern of the KG of the paper (`build/risk-patterns.ttl`) indicates the risk, or a risk linked to it by `skos:exactMatch`/`skos:closeMatch`, or a narrower risk (`skos:broadMatch`). *Mitigation* = at least one `airisp:mitigates` link. Machine-readable: `build/reports/coverage.csv`.

## Summary per catalogue

| Catalogue | Risks | With a risk pattern | With a mitigation |
|---|---|---|---|
| ibm | 99 | 92 | 30 |
| mit | 24 | 23 | 0 |
| owasp | 10 | 8 | 7 |
| **all** | 133 | 123 | 37 |

## Risks with a pattern or a mitigation

| Risk | Catalogue | Pattern coverage | Patterns | Mitigations |
|---|---|---|---|---|
| Accountability of AI agent actions (`risk/atlas-accountability-agentic`) | ibm | direct | 57 | 0 |
| Attribute inference attack (`risk/atlas-attribute-inference-attack`) | ibm | direct | 3 | 3 |
| Impact on education: bypassing learning (`risk/atlas-bypassing-learning`) | ibm | direct | 20 | 0 |
| Confidential data in prompt (`risk/atlas-confidential-data-in-prompt`) | ibm | direct | 6 | 3 |
| Confidential information in data (`risk/atlas-confidential-information-in-data`) | ibm | direct | 21 | 3 |
| Context overload attack (`risk/atlas-context-overload-attack`) | ibm | direct | 5 | 0 |
| Copyright infringement (`risk/atlas-copyright-infringement`) | ibm | direct | 44 | 0 |
| Dangerous use (`risk/atlas-dangerous-use`) | ibm | direct | 209 | 0 |
| Data acquisition restrictions (`risk/atlas-data-acquisition`) | ibm | direct | 39 | 3 |
| Data bias (`risk/atlas-data-bias`) | ibm | direct | 125 | 0 |
| Data contamination (`risk/atlas-data-contamination`) | ibm | direct | 9 | 3 |
| Improper data curation (`risk/atlas-data-curation`) | ibm | direct | 50 | 3 |
| Data poisoning (`risk/atlas-data-poisoning`) | ibm | direct | 12 | 3 |
| Data privacy rights alignment (`risk/atlas-data-privacy-rights`) | ibm | direct | 348 | 0 |
| Uncertain data provenance (`risk/atlas-data-provenance`) | ibm | direct | 25 | 3 |
| Data transfer restrictions (`risk/atlas-data-transfer`) | ibm | direct | 3 | 0 |
| Lack of training data transparency (`risk/atlas-data-transparency`) | ibm | direct | 9 | 0 |
| Data usage restrictions (`risk/atlas-data-usage`) | ibm | direct | 37 | 0 |
| Data usage rights restrictions (`risk/atlas-data-usage-rights`) | ibm | direct | 19 | 3 |
| Decision bias (`risk/atlas-decision-bias`) | ibm | direct | 220 | 0 |
| Direct instructions attack (`risk/atlas-direct-instructions-attack`) | ibm | direct | 108 | 0 |
| Discriminatory actions (`risk/atlas-discriminatory-actions-agentic`) | ibm | direct | 3 | 0 |
| Encoded interactions attack (`risk/atlas-encoded-interactions-attack`) | ibm | direct | 45 | 0 |
| Evasion attack (`risk/atlas-evasion-attack`) | ibm | direct | 64 | 0 |
| Exclusion (`risk/atlas-exclusion`) | ibm | direct | 6 | 0 |
| Exploit trust mismatch (`risk/atlas-exploit-trust-mismatch-agentic`) | ibm | direct | 46 | 0 |
| Exposing personal information (`risk/atlas-exposing-personal-information`) | ibm | direct | 93 | 3 |
| Attack on AI agents' external resources (`risk/atlas-external-resources-attack-agentic`) | ibm | direct | 93 | 0 |
| Extraction attack (`risk/atlas-extraction-attack`) | ibm | direct | 6 | 0 |
| Function calling hallucination (`risk/atlas-function-calling-hallucination-agentic`) | ibm | direct | 3 | 0 |
| Generated content ownership and IP (`risk/atlas-generated-content-ownership`) | ibm | direct | 20 | 0 |
| Hallucination (`risk/atlas-hallucination`) | ibm | direct | 311 | 3 |
| Harmful code generation (`risk/atlas-harmful-code-generation`) | ibm | direct | 62 | 3 |
| Harmful output (`risk/atlas-harmful-output`) | ibm | direct | 263 | 0 |
| Human exploitation (`risk/atlas-human-exploitation`) | ibm | direct | 15 | 0 |
| AI agents' impact on human agency (`risk/atlas-impact-human-agency-agentic`) | ibm | direct | 6 | 0 |
| AI agents' impact on jobs (`risk/atlas-impact-jobs-agentic`) | ibm | direct | 3 | 0 |
| Impact on affected communities (`risk/atlas-impact-on-affected-communities`) | ibm | direct | 210 | 0 |
| Impact on cultural diversity (`risk/atlas-impact-on-cultural-diversity`) | ibm | direct | 6 | 0 |
| AI agents' Impact on human agency (`risk/atlas-impact-on-human-agency`) | ibm | direct | 44 | 0 |
| Impact on Jobs (`risk/atlas-impact-on-jobs`) | ibm | direct | 18 | 0 |
| Impact on the environment (`risk/atlas-impact-on-the-environment`) | ibm | direct | 4 | 0 |
| Improper retraining (`risk/atlas-improper-retraining`) | ibm | direct | 9 | 3 |
| Improper usage (`risk/atlas-improper-usage`) | ibm | direct | 26 | 0 |
| Inaccessible training data (`risk/atlas-inaccessible-training-data`) | ibm | none | 0 | 3 |
| Incomplete advice (`risk/atlas-incomplete-advice`) | ibm | direct | 93 | 3 |
| Incomplete AI agent evaluation (`risk/atlas-incomplete-ai-agent-evaluation-agentic`) | ibm | direct | 20 | 0 |
| Incomplete usage definition (`risk/atlas-incomplete-usage-definition`) | ibm | direct | 6 | 0 |
| Incorrect risk testing (`risk/atlas-incorrect-risk-testing`) | ibm | direct | 24 | 0 |
| Indirect instructions attack (`risk/atlas-indirect-instructions-attack`) | ibm | direct | 47 | 0 |
| IP information in prompt (`risk/atlas-ip-information-in-prompt`) | ibm | none | 0 | 3 |
| Jailbreaking (`risk/atlas-jailbreaking`) | ibm | direct | 101 | 3 |
| Lack of domain expertise (`risk/atlas-lack-domain-expertise`) | ibm | direct | 6 | 0 |
| Lack of AI agent transparency (`risk/atlas-lack-of-ai-agent-transparency-agentic`) | ibm | direct | 3 | 0 |
| Lack of data transparency (`risk/atlas-lack-of-data-transparency`) | ibm | direct | 21 | 3 |
| Lack of model transparency (`risk/atlas-lack-of-model-transparency`) | ibm | direct | 84 | 0 |
| Lack of system transparency (`risk/atlas-lack-of-system-transparency`) | ibm | direct | 80 | 0 |
| Lack of testing diversity (`risk/atlas-lack-of-testing-diversity`) | ibm | direct | 3 | 0 |
| Legal accountability (`risk/atlas-legal-accountability`) | ibm | direct | 119 | 0 |
| Membership inference attack (`risk/atlas-membership-inference-attack`) | ibm | direct | 18 | 3 |
| Misaligned actions (`risk/atlas-misaligned-actions-agentic`) | ibm | direct | 72 | 0 |
| Mitigation and maintenance (`risk/atlas-mitigation-maintenance-agentic`) | ibm | direct | 3 | 0 |
| Model usage rights restrictions (`risk/atlas-model-usage-rights`) | ibm | direct | 3 | 3 |
| Non-disclosure (`risk/atlas-non-disclosure`) | ibm | direct | 479 | 0 |
| Nonconsensual use (`risk/atlas-nonconsensual-use`) | ibm | direct | 964 | 0 |
| Output bias (`risk/atlas-output-bias`) | ibm | direct | 203 | 0 |
| Over- or under-reliance (`risk/atlas-over-or-under-reliance`) | ibm | direct | 227 | 3 |
| Over- or under-reliance on AI agents (`risk/atlas-over-or-under-reliance-on-ai-agents-agentic`) | ibm | direct | 75 | 0 |
| Overfitting (`risk/atlas-overfitting`) | ibm | direct | 47 | 0 |
| Personal information in data (`risk/atlas-personal-information-in-data`) | ibm | direct | 33 | 3 |
| Personal information in prompt (`risk/atlas-personal-information-in-prompt`) | ibm | direct | 21 | 3 |
| Impact on education: plagiarism (`risk/atlas-plagiarism`) | ibm | direct | 27 | 0 |
| Poor model accuracy (`risk/atlas-poor-model-accuracy`) | ibm | direct | 162 | 0 |
| Prompt injection attack (`risk/atlas-prompt-injection`) | ibm | direct | 301 | 3 |
| Prompt leaking (`risk/atlas-prompt-leaking`) | ibm | direct | 6 | 3 |
| Prompt priming (`risk/atlas-prompt-priming`) | ibm | direct | 3 | 3 |
| Redundant actions (`risk/atlas-redundant-actions-agentic`) | ibm | direct | 3 | 0 |
| Reidentification (`risk/atlas-reidentification`) | ibm | direct | 3 | 3 |
| Revealing confidential information (`risk/atlas-revealing-confidential-information`) | ibm | direct | 51 | 3 |
| Sharing IP/PI/confidential information with tools (`risk/atlas-sharing-info-tools-agentic`) | ibm | direct | 24 | 0 |
| Sharing IP/PI/confidential information with user (`risk/atlas-sharing-info-user-agentic`) | ibm | direct | 6 | 0 |
| Social hacking attack (`risk/atlas-social-hacking-attack`) | ibm | direct | 95 | 0 |
| Specialized tokens attack (`risk/atlas-specialized-tokens-attack`) | ibm | direct | 25 | 0 |
| Spreading disinformation (`risk/atlas-spreading-disinformation`) | ibm | direct | 402 | 3 |
| Spreading toxicity (`risk/atlas-spreading-toxicity`) | ibm | direct | 119 | 0 |
| Temporal gap (`risk/atlas-temporal-gap`) | ibm | direct | 9 | 0 |
| Toxic output (`risk/atlas-toxic-output`) | ibm | direct | 130 | 0 |
| Unauthorized use (`risk/atlas-unauthorized-use-agentic`) | ibm | direct | 175 | 0 |
| Unexplainable output (`risk/atlas-unexplainable-output`) | ibm | direct | 12 | 0 |
| Unexplainable and untraceable actions (`risk/atlas-unexplainable-untraceable-actions-agentic`) | ibm | direct | 9 | 0 |
| Unreliable source attribution (`risk/atlas-unreliable-source-attribution`) | ibm | direct | 39 | 0 |
| Unrepresentative data (`risk/atlas-unrepresentative-data`) | ibm | direct | 71 | 0 |
| Unrepresentative risk testing (`risk/atlas-unrepresentative-risk-testing`) | ibm | direct | 71 | 0 |
| Untraceable attribution (`risk/atlas-untraceable-attribution`) | ibm | direct | 3 | 3 |
| Unfair discrimination and misrepresentation (`risk/mit-ai-risk-subdomain-1.1`) | mit | direct | 310 | 0 |
| Exposure to toxic content (`risk/mit-ai-risk-subdomain-1.2`) | mit | direct | 348 | 0 |
| Unequal performance across groups (`risk/mit-ai-risk-subdomain-1.3`) | mit | direct | 104 | 0 |
| Compromise of privacy by obtaining, leaking or correctly inferring sensitive information (`risk/mit-ai-risk-subdomain-2.1`) | mit | direct | 450 | 0 |
| AI system security vulnerabilities and attacks (`risk/mit-ai-risk-subdomain-2.2`) | mit | direct | 367 | 0 |
| False or misleading information (`risk/mit-ai-risk-subdomain-3.1`) | mit | direct | 598 | 0 |
| Pollution of information ecosystem and loss of consensus reality (`risk/mit-ai-risk-subdomain-3.2`) | mit | direct | 57 | 0 |
| Disinformation, surveillance, and influence at scale (`risk/mit-ai-risk-subdomain-4.1`) | mit | direct | 349 | 0 |
| Cyberattacks, weapon development or use, and mass harm (`risk/mit-ai-risk-subdomain-4.2`) | mit | direct | 67 | 0 |
| Fraud, scams, and targeted manipulation (`risk/mit-ai-risk-subdomain-4.3`) | mit | direct | 943 | 0 |
| Overreliance and unsafe use (`risk/mit-ai-risk-subdomain-5.1`) | mit | direct | 144 | 0 |
| Loss of human agency and autonomy (`risk/mit-ai-risk-subdomain-5.2`) | mit | direct | 21 | 0 |
| Power centralization and unfair distribution of benefits (`risk/mit-ai-risk-subdomain-6.1`) | mit | direct | 22 | 0 |
| Increased inequality and decline in employment quality (`risk/mit-ai-risk-subdomain-6.2`) | mit | direct | 27 | 0 |
| Economic and cultural devaluation of human effort (`risk/mit-ai-risk-subdomain-6.3`) | mit | direct | 27 | 0 |
| Competitive dynamics (`risk/mit-ai-risk-subdomain-6.4`) | mit | direct | 11 | 0 |
| Governance failure (`risk/mit-ai-risk-subdomain-6.5`) | mit | direct | 9 | 0 |
| Environmental harm (`risk/mit-ai-risk-subdomain-6.6`) | mit | direct | 6 | 0 |
| AI pursuing its own goals in conflict with human goals or values (`risk/mit-ai-risk-subdomain-7.1`) | mit | direct | 34 | 0 |
| AI possessing dangerous capabilities (`risk/mit-ai-risk-subdomain-7.2`) | mit | direct | 20 | 0 |
| Lack of capability or robustness (`risk/mit-ai-risk-subdomain-7.3`) | mit | direct | 722 | 0 |
| Lack of transparency or interpretability (`risk/mit-ai-risk-subdomain-7.4`) | mit | direct | 21 | 0 |
| Multi-agent risks (`risk/mit-ai-risk-subdomain-7.6`) | mit | direct | 15 | 0 |
| LLM01:2025 Prompt Injection (`risk/llm01-prompt-injection`) | owasp | direct | 207 | 8 |
| LLM02:2025 Sensitive Information Disclosure (`risk/llm022025-sensitive-information-disclosure`) | owasp | direct | 176 | 16 |
| LLM03:2025 Supply Chain (`risk/llm032025-supply-chain`) | owasp | direct | 153 | 21 |
| LLM04: Data and Model Poisoning (`risk/llm042025-data-and-model-poisoning`) | owasp | direct | 12 | 3 |
| LLM05:2025 Improper Output Handling (`risk/llm052025-improper-output-handling`) | owasp | direct | 9 | 3 |
| LLM06:2025 Excessive Agency (`risk/llm062025-excessive-agency`) | owasp | direct | 21 | 3 |
| LLM07:2025 System Prompt Leakage (`risk/llm072025-system-prompt-leakage`) | owasp | direct | 3 | 0 |
| LLM09:2025 Misinformation (`risk/llm092025-misinformation`) | owasp | direct | 558 | 12 |

Risks with neither: 8 (listed in `coverage.csv`).

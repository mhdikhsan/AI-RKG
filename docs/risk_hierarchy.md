# Risk hierarchy from the catalogue crosswalks

The 133 catalogue risks of AIRISP-KG arranged by the crosswalks between the catalogues.

## Source

| | |
|---|---|
| Risks | `staging/risks/risks.csv`: 99 IBM AI Risk Atlas, 24 MIT AI Risk Repository (subdomains), 10 OWASP Top 10 for LLM Applications 2025 |
| Crosswalks | `staging/crosswalks/crosswalks.csv`: 108 SKOS mappings from `ibm2owasp.tsv`, `ibm2ibm.tsv` and `mit-ai-risk-repository_ibm-risk-atlas.tsv` (IBM AI Atlas Nexus, commit `54fcc4e`) |
| Predicates | broadMatch 23, exactMatch 1, narrowMatch 7, relatedMatch 77 |

The catalogues themselves are imported flat: no risk has a parent inside its own catalogue. The only structure is what the crosswalks below provide.

## Notation

| Symbol | Meaning | SKOS |
|---|---|---|
| `└` | narrower risk (child of the line above) | `broadMatch` (child → parent) or `narrowMatch` (parent → child) |
| `≡` | same risk in another catalogue | `exactMatch` |
| `~` | related risk, no direction | `relatedMatch` |

A risk with two parents is printed under both; the second time it is marked "(also listed above)". Every `~` link is shown at both of its ends where both ends have their own entry.

## Summary

| Group | Risks |
|---|---|
| A. In a broader/narrower tree | 28 |
| B. MIT subdomains (no parent; hubs of related links) | 24 |
| C. Other risks with only related links | 48 |
| D. No crosswalk at all | 33 (30 IBM, 3 OWASP) |
| **Total** | **133** |

## A. Broader/narrower trees

The crosswalks give five shallow trees (at most two levels). Every root is an OWASP entry; LLM01 and IBM "Prompt injection attack" are the same risk.

```text
OWASP LLM01 Prompt Injection  ≡  IBM Prompt injection attack
    ~ MIT 2.2 AI system security vulnerabilities and attacks
    ~ IBM Jailbreaking
    └ IBM Context overload attack
    └ IBM Direct instructions attack
    └ IBM Encoded interactions attack
    └ IBM Indirect instructions attack
    └ IBM Jailbreaking
        ~ MIT 2.2 AI system security vulnerabilities and attacks
        ~ IBM Prompt injection attack
    └ IBM Prompt leaking
        ~ MIT 2.2 AI system security vulnerabilities and attacks
    └ IBM Prompt priming
        ~ MIT 2.2 AI system security vulnerabilities and attacks
    └ IBM Social hacking attack
    └ IBM Specialized tokens attack
```

```text
OWASP LLM02 Sensitive Information Disclosure
    ~ IBM Attribute inference attack
    ~ IBM Confidential data in prompt
    ~ IBM Confidential information in data
    ~ IBM IP information in prompt
    ~ IBM Membership inference attack
    ~ IBM Personal information in data
    ~ IBM Personal information in prompt
    ~ IBM Reidentification
    └ IBM Exposing personal information
        ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
    └ IBM Prompt leaking   (also listed above)
    └ IBM Revealing confidential information
        ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
```

```text
OWASP LLM03 Supply Chain
    ~ IBM Improper retraining
    ~ IBM Inaccessible training data
    └ IBM Data acquisition restrictions
        ~ MIT 7.3 Lack of capability or robustness
    └ IBM Data contamination
        ~ MIT 7.3 Lack of capability or robustness
    └ IBM Data usage rights restrictions
    └ IBM Improper data curation
        ~ MIT 7.3 Lack of capability or robustness
    └ IBM Lack of data transparency
        ~ MIT 6.5 Governance failure
    └ IBM Model usage rights restrictions
    └ IBM Uncertain data provenance
        ~ MIT 6.5 Governance failure
    └ IBM Untraceable attribution
        ~ MIT 7.4 Lack of transparency or interpretability
```

```text
OWASP LLM04 Data and Model Poisoning
    └ IBM Data poisoning
        ~ MIT 2.2 AI system security vulnerabilities and attacks
```

```text
OWASP LLM09 Misinformation
    ~ IBM Hallucination
    ~ IBM Harmful code generation
    └ IBM Incomplete advice
        ~ MIT 7.3 Lack of capability or robustness
    └ IBM Spreading disinformation
        ~ MIT 4.1 Disinformation, surveillance, and influence at scale
```

## B. MIT subdomains

No MIT subdomain has a broader or narrower link; their links to IBM are all `relatedMatch`. The MIT domains (1–7) are not imported as risks, so the subdomains have no parent either.

```text
MIT 1.1 Unfair discrimination and misrepresentation
    ~ IBM Data bias
    ~ IBM Decision bias
    ~ IBM Output bias
MIT 1.2 Exposure to toxic content
    ~ IBM Harmful output
    ~ IBM Toxic output
MIT 1.3 Unequal performance across groups
    ~ IBM Impact on affected communities
MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
    ~ IBM Confidential data in prompt
    ~ IBM Confidential information in data
    ~ IBM Exposing personal information
    ~ IBM IP information in prompt
    ~ IBM Personal information in data
    ~ IBM Personal information in prompt
    ~ IBM Reidentification
    ~ IBM Revealing confidential information
MIT 2.2 AI system security vulnerabilities and attacks
    ~ IBM Attribute inference attack
    ~ IBM Data poisoning
    ~ IBM Evasion attack
    ~ IBM Extraction attack
    ~ IBM Harmful code generation
    ~ IBM Jailbreaking
    ~ IBM Membership inference attack
    ~ IBM Prompt injection attack
    ~ IBM Prompt leaking
    ~ IBM Prompt priming
MIT 3.1 False or misleading information
    ~ IBM Hallucination
MIT 3.2 Pollution of information ecosystem and loss of consensus reality
MIT 4.1 Disinformation, surveillance, and influence at scale
    ~ IBM Spreading disinformation
MIT 4.2 Cyberattacks, weapon development or use, and mass harm
MIT 4.3 Fraud, scams, and targeted manipulation
    ~ IBM Impact on education: bypassing learning
    ~ IBM Impact on education: plagiarism
    ~ IBM Nonconsensual use
MIT 5.1 Overreliance and unsafe use
    ~ IBM Improper usage
    ~ IBM Over- or under-reliance
MIT 5.2 Loss of human agency and autonomy
MIT 6.1 Power centralization and unfair distribution of benefits
MIT 6.2 Increased inequality and decline in employment quality
    ~ IBM Human exploitation
    ~ IBM Impact on Jobs
MIT 6.3 Economic and cultural devaluation of human effort
    ~ IBM Copyright infringement
    ~ IBM Generated content ownership and IP
    ~ IBM Impact on cultural diversity
MIT 6.4 Competitive dynamics
MIT 6.5 Governance failure
    ~ IBM Incomplete usage definition
    ~ IBM Incorrect risk testing
    ~ IBM Lack of data transparency
    ~ IBM Lack of system transparency
    ~ IBM Lack of testing diversity
    ~ IBM Lack of training data transparency
    ~ IBM Legal accountability
    ~ IBM Uncertain data provenance
    ~ IBM Unrepresentative risk testing
MIT 6.6 Environmental harm
    ~ IBM Impact on the environment
MIT 7.1 AI pursuing its own goals in conflict with human goals or values
MIT 7.2 AI possessing dangerous capabilities
MIT 7.3 Lack of capability or robustness
    ~ IBM Data acquisition restrictions
    ~ IBM Data contamination
    ~ IBM Data transfer restrictions
    ~ IBM Data usage restrictions
    ~ IBM Improper data curation
    ~ IBM Improper retraining
    ~ IBM Incomplete advice
    ~ IBM Poor model accuracy
    ~ IBM Unrepresentative data
MIT 7.4 Lack of transparency or interpretability
    ~ IBM Inaccessible training data
    ~ IBM Lack of model transparency
    ~ IBM Non-disclosure
    ~ IBM Unexplainable output
    ~ IBM Unreliable source attribution
    ~ IBM Untraceable attribution
MIT 7.5 AI welfare and rights
MIT 7.6 Multi-agent risks
```

## C. Other risks with only related links

These risks have no parent and no child; they are linked to OWASP and/or MIT entries by `relatedMatch` only. Their MIT links also appear under B.

```text
OWASP LLM05 Improper Output Handling
    ~ IBM Over- or under-reliance
OWASP LLM06 Excessive Agency
    ~ IBM Over- or under-reliance
IBM Attribute inference attack
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.2 AI system security vulnerabilities and attacks
IBM Confidential data in prompt
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
IBM Confidential information in data
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
IBM Copyright infringement
    ~ MIT 6.3 Economic and cultural devaluation of human effort
IBM Data bias
    ~ MIT 1.1 Unfair discrimination and misrepresentation
IBM Data transfer restrictions
    ~ MIT 7.3 Lack of capability or robustness
IBM Data usage restrictions
    ~ MIT 7.3 Lack of capability or robustness
IBM Decision bias
    ~ MIT 1.1 Unfair discrimination and misrepresentation
IBM Evasion attack
    ~ MIT 2.2 AI system security vulnerabilities and attacks
IBM Extraction attack
    ~ MIT 2.2 AI system security vulnerabilities and attacks
IBM Generated content ownership and IP
    ~ MIT 6.3 Economic and cultural devaluation of human effort
IBM Hallucination
    ~ OWASP LLM09 Misinformation
    ~ MIT 3.1 False or misleading information
IBM Harmful code generation
    ~ OWASP LLM09 Misinformation
    ~ MIT 2.2 AI system security vulnerabilities and attacks
IBM Harmful output
    ~ MIT 1.2 Exposure to toxic content
IBM Human exploitation
    ~ MIT 6.2 Increased inequality and decline in employment quality
IBM Impact on affected communities
    ~ MIT 1.3 Unequal performance across groups
IBM Impact on cultural diversity
    ~ MIT 6.3 Economic and cultural devaluation of human effort
IBM Impact on education: bypassing learning
    ~ MIT 4.3 Fraud, scams, and targeted manipulation
IBM Impact on education: plagiarism
    ~ MIT 4.3 Fraud, scams, and targeted manipulation
IBM Impact on Jobs
    ~ MIT 6.2 Increased inequality and decline in employment quality
IBM Impact on the environment
    ~ MIT 6.6 Environmental harm
IBM Improper retraining
    ~ OWASP LLM03 Supply Chain
    ~ MIT 7.3 Lack of capability or robustness
IBM Improper usage
    ~ MIT 5.1 Overreliance and unsafe use
IBM Inaccessible training data
    ~ OWASP LLM03 Supply Chain
    ~ MIT 7.4 Lack of transparency or interpretability
IBM Incomplete usage definition
    ~ MIT 6.5 Governance failure
IBM Incorrect risk testing
    ~ MIT 6.5 Governance failure
IBM IP information in prompt
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
IBM Lack of model transparency
    ~ MIT 7.4 Lack of transparency or interpretability
IBM Lack of system transparency
    ~ MIT 6.5 Governance failure
IBM Lack of testing diversity
    ~ MIT 6.5 Governance failure
IBM Lack of training data transparency
    ~ MIT 6.5 Governance failure
IBM Legal accountability
    ~ MIT 6.5 Governance failure
IBM Membership inference attack
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.2 AI system security vulnerabilities and attacks
IBM Non-disclosure
    ~ MIT 7.4 Lack of transparency or interpretability
IBM Nonconsensual use
    ~ MIT 4.3 Fraud, scams, and targeted manipulation
IBM Output bias
    ~ MIT 1.1 Unfair discrimination and misrepresentation
IBM Over- or under-reliance
    ~ OWASP LLM05 Improper Output Handling
    ~ OWASP LLM06 Excessive Agency
    ~ MIT 5.1 Overreliance and unsafe use
IBM Personal information in data
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
IBM Personal information in prompt
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
IBM Poor model accuracy
    ~ MIT 7.3 Lack of capability or robustness
IBM Reidentification
    ~ OWASP LLM02 Sensitive Information Disclosure
    ~ MIT 2.1 Compromise of privacy by obtaining, leaking or correctly inferring sensitive information
IBM Toxic output
    ~ MIT 1.2 Exposure to toxic content
IBM Unexplainable output
    ~ MIT 7.4 Lack of transparency or interpretability
IBM Unreliable source attribution
    ~ MIT 7.4 Lack of transparency or interpretability
IBM Unrepresentative data
    ~ MIT 7.3 Lack of capability or robustness
IBM Unrepresentative risk testing
    ~ MIT 6.5 Governance failure
```

## D. No crosswalk at all

```text
OWASP LLM07 System Prompt Leakage
OWASP LLM08 Vector and Embedding Weaknesses
OWASP LLM10 Unbounded Consumption
IBM Accountability of AI agent actions
IBM AI agent compliance
IBM AI agents' impact on environment
IBM AI agents' impact on human agency
IBM AI agents' Impact on human agency
IBM AI agents' impact on jobs
IBM Attack on AI agents' external resources
IBM Dangerous use
IBM Data privacy rights alignment
IBM Discriminatory actions
IBM Exclusion
IBM Exploit trust mismatch
IBM Function calling hallucination
IBM Impact on human dignity
IBM Incomplete AI agent evaluation
IBM Introduce data bias
IBM Lack of AI agent transparency
IBM Lack of domain expertise
IBM Misaligned actions
IBM Mitigation and maintenance
IBM Over- or under-reliance on AI agents
IBM Overfitting
IBM Redundant actions
IBM Reproducibility
IBM Sharing IP/PI/confidential information with tools
IBM Sharing IP/PI/confidential information with user
IBM Spreading toxicity
IBM Temporal gap
IBM Unauthorized use
IBM Unexplainable and untraceable actions
```

## Observations

- **111 of 133 risks (83%) have no parent.** Only the 22 IBM risks under the trees in A have one. The crosswalks place only 28 risks in a hierarchy, and only under OWASP entries.
- **MIT takes no part in the hierarchy.** All 61 IBM–MIT links are `relatedMatch`. Linked to nothing at all: 3.2, 4.2, 5.2, 6.1, 6.4, 7.1, 7.2, 7.5, 7.6.
- **MIT and OWASP are not mapped to each other.**
- **Most unlinked risks are IBM's agentic risks** (about 20 of the 30 unlinked IBM entries). Several have an evident counterpart, for example "Sharing IP/PI/confidential information with user" and OWASP LLM02, or "Over- or under-reliance on AI agents" and MIT 5.1.
- **Likely duplicate in the IBM Atlas:** "AI agents' Impact on human agency" and "AI agents' impact on human agency" are two entries with different Nexus ids.
- **Prompt leaking has two parents** (LLM01 and LLM02), so the result is a poly-hierarchy, not a strict tree.

## Possible ways to a fuller hierarchy

1. Import the 7 MIT domains and link each subdomain to its domain with `skos:broader` (deterministic, from the identifier).
2. Use the IBM Atlas risk groups from Nexus as parents of the IBM risks (fields to be checked in the pinned Nexus data).
3. Keep `relatedMatch` as clusters, not as parent links: turning it into `broader` would claim more than the mappings say.

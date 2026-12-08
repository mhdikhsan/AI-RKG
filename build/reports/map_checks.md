# Mapping checks

Computed from sources fetched 2026-11-30, Nexus commit `54fcc4e935150004dfec483d32387a58225e09ba`.

| Mapping | Triples |
|---|---|
| `risks.rml.ttl` | 1330 |
| `crosswalks.rml.ttl` | 108 |
| `mitigations.rml.ttl` | 8299 |
| `manual_mitigation_links.rml.ttl` | 156 |
| `staging/motifs/accepted_motifs.ttl (RDF from llm-motif apply)` | 11875 |

| Output file | Triples | Licence |
|---|---|---|
| `build/parts/accepted_motifs.nt` | 11875 | https://creativecommons.org/licenses/by-sa/4.0/ |
| `build/parts/imported_crosswalks.nt` | 108 | https://www.apache.org/licenses/LICENSE-2.0 |
| `build/parts/imported_mitigations.nt` | 8299 | https://creativecommons.org/licenses/by/4.0/ |
| `build/parts/imported_risks_ibm.nt` | 990 | https://www.apache.org/licenses/LICENSE-2.0 |
| `build/parts/imported_risks_mit.nt` | 240 | https://creativecommons.org/licenses/by/4.0/ |
| `build/parts/imported_risks_owasp.nt` | 100 | https://creativecommons.org/licenses/by-sa/4.0/ |
| `build/parts/manual_mitigation_links.nt` | 156 | https://creativecommons.org/licenses/by/4.0/ |

Imported risks per catalogue: {'ibm': 99, 'mit': 24, 'owasp': 10}; mitigations: 831.

## Checks

- subject IRIs follow `{base_iri}risk/{nexus_id}` / `{base_iri}mitigation/{nexus_id}`
- no literal-valued `skos:*Match`
- crosswalk triples = staged rows; typed risks = staged rows

Result: **PASS**

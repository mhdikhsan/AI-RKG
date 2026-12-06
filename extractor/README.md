# Extractor

LLM proposals that people review; only accepted items enter the KG.

| Tool | Proposes | Accepted output |
|---|---|---|
| [llm_mitigation](llm_mitigation/README.md) | `mitigates` links | `staging/mitigations/accepted_mitigation_links.csv` (RML) |
| [llm_motif](llm_motif/README.md) | risk motifs from AIID and AVID | `staging/motifs/accepted_motifs.ttl` (merged directly) |

- The ontology is given to the model as a fixed schema; answers are validated against a JSON schema.
- Answers are cached by prompt, model and settings; `--dry-run`, `estimate` and `--replay` make no API calls.
- Providers: `anthropic` or `openai` (also OpenAI-compatible servers), set in `config.yaml`.

Install from the repository root: `.venv/Scripts/python -m pip install -e extractor/llm_mitigation -e extractor/llm_motif`. Set the API key in the environment or a git-ignored `.env`.

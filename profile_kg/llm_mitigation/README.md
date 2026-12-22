# llm-mitigation

Proposes `airisp:mitigates` links between MIT controls and catalog risks. Only links that a reviewer accepts enter the catalog graph. On hold.

Install: `.venv/Scripts/python -m pip install -e profile_kg/llm_mitigation`. Set the API key; `provider` and the `openai:` block work as in llm-profile.

| Command | Does | API calls |
|---|---|---|
| `shortlist` | Top-k controls per risk by TF-IDF | none |
| `estimate [--exact]` | Calls, tokens, cost | none |
| `run [--dry-run] [--limit N]` | One call per risk; writes `output/candidates.csv` | one per uncached risk |
| `review-export [--xlsx]` | `output/review_sheet.csv` | none |
| `apply --review FILE` | Keeps accepted rows | none |

Options: `--config`, `--model`, `--replay`.

Review: fill `reviewer` and `decision` (`accept`/`reject`); accept only if the control prevents, detects or reduces the risk. Then `apply` and `python -m scripts.run map merge validate`.

Answers are cached in `cache/`. OWASP risks have only a name, so their shortlists are shorter.

Tests: `.venv/Scripts/python -m pytest -q profile_kg/llm_mitigation/tests`

"""Classify every Agent element of the profiles as a human agent (a person or organisation) or an AI
agent, so that grouping can give AI agents the AIAgent marker (Agent[AIAgent]).

The ontology has no AIAgent class yet and the profile prompt defines an AI agent only by structure,
so all Agent elements are plain Agent. One Haiku call per profile with at least one Agent; answers
are cached in the run's cache folder, so a re-run costs nothing.

Usage (repo root):
    .venv/bin/python -I docs/experiments/classify_agents.py [--dry-run] [--config=CONFIG] [profiles.jsonl] [out.csv]
Defaults: profile_kg/llm_motif/output_rerun_20261217/profiles/profiles.jsonl and agent_kinds.csv
next to it. --config names the llm_motif config whose provider, profile model and cache are used
(default profile_kg/llm_motif/config_rerun.yaml). --dry-run prints the prompt for the first profile and
the call count, without API calls.
"""
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.cwd()
sys.path[:0] = [str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

from llm_mitigation.env import load_env  # noqa: E402
from llm_mitigation.providers import get_provider  # noqa: E402
from llm_mitigation.run import Cache  # noqa: E402
from llm_motif.core import load_cfg, stage_cfg, structure_text  # noqa: E402
from llm_motif.stages import call  # noqa: E402

args = [a for a in sys.argv[1:] if not a.startswith("--")]
DRY = "--dry-run" in sys.argv
PROFILES = Path(args[0]) if args else ROOT / "profile_kg/llm_motif/output_rerun_20261217/profiles/profiles.jsonl"
OUT = Path(args[1]) if len(args) > 1 else PROFILES.parent / "agent_kinds.csv"
CONFIG = next((ROOT / a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--config=")),
              ROOT / "profile_kg/llm_motif/config_rerun.yaml")

SYSTEM = """You classify the agents in a description of an AI incident.

An agent is an element of the incident's workflow that takes part in a process. Decide for each agent whether it is:
- "human": a person, a group of people or an organisation (a company, an authority, attackers, users, reviewers), even when it uses or deploys an AI system;
- "ai": an AI system that acts on its own as an agent: it plans steps, calls tools or takes actions (an AI agent, an autonomous assistant, a chatbot acting for a user, an agentic coding tool).

If an AI system was listed as an agent, answer "ai" (it is not a person or organisation); say in the rationale whether the text shows it acting on its own.
Judge from the incident text and the agent's label, evidence and role in the workflow. Answer every agent listed, in the given order, with a one-sentence rationale."""

USER = """Incident: {title}

{description}

Workflow (processes with their inputs, outputs and the agents taking part):
{structure}

Agents to classify:
{agents}"""

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["agents"],
    "properties": {"agents": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "kind", "rationale"],
        "properties": {"id": {"type": "string"}, "kind": {"type": "string", "enum": ["human", "ai"]},
                       "rationale": {"type": "string"}}}}},
}

incidents = {r["incident_id"]: r for r in csv.DictReader((ROOT / "staging/incidents/incidents.csv").open(encoding="utf-8"))}
plan = []
for line in PROFILES.open(encoding="utf-8"):
    p = json.loads(line)
    a = p["answer"]
    agents = [e for e in a.get("elements", []) if e["class"] == "Agent"]
    if not agents:
        continue
    inc = incidents.get(p["incident_id"], {})
    user = USER.format(
        title=p.get("title") or inc.get("title", ""), description=inc.get("description", ""),
        structure=structure_text(a, mark=False),
        agents="\n".join(f'- {e["id"]}: {e["label"]} (evidence: "{e["evidence"]}"; role: {e["rationale"]})' for e in agents))
    plan.append((p["incident_id"], agents, user))

n_agents = sum(len(x[1]) for x in plan)
print(f"{len(plan)} profiles with agents, {n_agents} agents")
if DRY:
    print("---- system ----\n" + SYSTEM + "\n---- user (first) ----\n" + plan[0][2])
    sys.exit()

load_env()
cfg = load_cfg(CONFIG)
scfg = stage_cfg(cfg, "profile")
scfg["effort"], scfg["max_tokens"] = "low", 4000
provider, cache = get_provider(scfg), Cache(cfg.path("cache_dir"))


def check(agents):
    want = [e["id"] for e in agents]
    return lambda d: [] if [x["id"] for x in d["agents"]] == want else [f"answer ids {[x['id'] for x in d['agents']]} != {want}"]


def one(item):
    iid, agents, user = item
    return iid, agents, call(scfg, provider, cache, SYSTEM, user, SCHEMA, check(agents), f"agents/{iid}")


with ThreadPoolExecutor(int(cfg.get("concurrency") or 4)) as ex:
    results = list(ex.map(one, plan))

rows, tin, tout, api = [], 0, 0, 0
for iid, agents, (data, entry, log) in results:
    u = entry.get("usage", {}) if log["answer_source"] == "api" else {}
    tin, tout, api = tin + (u.get("input_tokens") or 0), tout + (u.get("output_tokens") or 0), api + (log["answer_source"] == "api")
    got = {x["id"]: x for x in (data or {}).get("agents", [])}
    for e in agents:
        x = got.get(e["id"], {})
        rows.append({"incident_id": iid, "element_id": e["id"], "label": e["label"], "kind": x.get("kind", ""),
                     "rationale": x.get("rationale", ""), "status": log["status"]})
with OUT.open("w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
kinds = {}
for r in rows:
    kinds[r["kind"] or "missing"] = kinds.get(r["kind"] or "missing", 0) + 1
print(f"wrote {OUT}: {kinds}; {api} API calls, {tin} input / {tout} output tokens, "
      f"${tin / 1e6 * 0.10 + tout / 1e6 * 0.50:.3f} at the config's Haiku prices")

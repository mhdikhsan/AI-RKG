
from __future__ import annotations
import json
import re
from llm_mitigation.providers import Provider, ProviderResult, get_provider as _get_provider


class FakeMotifProvider(Provider):
    name = "fake"
    def __init__(self, cfg: dict | None = None, responses: list[str] | None = None):
        self.responses, self.calls = list(responses or []), 0

    @staticmethod
    def _pick(enum: list[str], preferred: list[str]) -> str:
        return next((p for p in preferred if p in enum), enum[0])

    def complete(self, system: str, user: str, schema: dict) -> ProviderResult:
        self.calls += 1
        if self.responses:
            text = self.responses.pop(0)
        elif "C1_evidence" in schema["properties"]:
            text = json.dumps({c: {k: "pass" if k == "verdict" else "Fake verdict." if k == "rationale" else ""
                                   for k in p["properties"]} for c, p in schema["properties"].items()})
        elif "verdict" in schema["properties"]["elements"]["items"]["properties"]:
            ids = lambda k: schema["properties"][k]["items"]["properties"]["id"].get("enum", [])
            text = json.dumps({k: [{"id": i, "verdict": "supported", "rationale": "Fake verdict.", "quote": ""}
                                   for i in ids(k)] for k in schema["properties"]})
        else:
            p = schema["properties"]
            classes = p["elements"]["items"]["properties"]["class"]["enum"]
            data, model, proc = (self._pick(classes, ["Data"]), self._pick(classes, ["LLM", "Model"]),
                                 self._pick(classes, ["Infer", "Process"]))
            motif = "support" in p
            ids = ["m1", "m2", "m3", "m4"] if motif else ["e1", "e2", "e3", "e4"]
            elements = [{"id": ids[0], "class": data, "extra_classes": []},
                        {"id": ids[1], "class": model, "extra_classes": []},
                        {"id": ids[2], "class": proc, "extra_classes": []},
                        {"id": ids[3], "class": data, "extra_classes": []}]
            flows = [{"from": ids[2], "relation": "uses", "to": ids[0]}, {"from": ids[2], "relation": "uses", "to": ids[1]},
                     {"from": ids[2], "relation": "produces", "to": ids[3]}]
            if "Agent" in classes:
                ids.append("m5" if motif else "e5")
                elements.append({"id": ids[4], "class": "Agent", "extra_classes": []})
                flows.append({"from": ids[4], "relation": "participatedIn", "to": ids[2]})
            if motif:
                for e, label in zip(elements, ["input data", "model", "inference", "output data", "human operator"]):
                    e.update({"label": label, "rationale": "Fake class reason."})
                risks, contexts = p["risk_id"]["enum"], []
                need = re.search(r"class `(\w+)`, existing `([^`]+)`", user)
                if "Level: **application-context-based**" in user and need:
                    contexts = [{"class": need[1], "existing": need[2], "value": need[2],
                                 "rationale": "Fake context reason."}]
                    used = re.search(r"- risk: (\S+) \(choose a different risk\)", user)
                    risks = [r for r in risks if not used or r != used[1]] or risks
                ans = {"name": "Fake motif", "description": "Fake description.", "risk_id": risks[0],
                       "elements": elements, "flows": flows, "contexts": contexts, "manifests_at": [ids[3]],
                       "support": list(p["support"]["items"]["enum"]), "confidence": "medium", "issues": [],
                       "generalisation_rationale": "Fake generalisation.", "manifests_rationale": "Fake location."}
            else:
                for e, label in zip(elements, ["input", "model", "inference", "output", "operator"]):
                    e.update({"label": label, "evidence": "", "rationale": "Fake class reason."})
                for f in flows:
                    f["rationale"] = "Fake relation reason."
                risk_enum = p["risks"]["items"]["properties"]["risk_id"]["enum"]
                st_enum = (p.get("affected_stakeholders", {}).get("items", {}).get("properties", {})
                           .get("existing", {}).get("enum") or [])
                stakeholders = [] if not st_enum else [{"existing": st_enum[0], "value": st_enum[0],
                                                                "evidence": "", "rationale": "Fake reason."}]
                task = re.search(r"^- Task: `([^`]+)`", system + "\n" + user, re.M)
                contexts = [{"class": "Task", "existing": task[1], "value": "",
                             "rationale": "Fake task reason."}] if task else []
                ans = {"elements": elements, "flows": flows, "contexts": contexts, "affected_stakeholders": stakeholders,
                       "failure_point": ids[3], "failure_point_rationale": "Fake failure reason.",
                       "risks": [] if risk_enum == ["none"] else
                       [{"risk_id": risk_enum[0], "confidence": "medium", "rationale": "Fake rationale."}],
                       "risk_chain": [],
                       "confidence": "medium", "issues": []}
            text = json.dumps(ans)
        return ProviderResult(text=text, model_version="fake-model-1", stop_reason="end_turn",
                              usage={"input_tokens": len(system + user) // 4, "output_tokens": len(text) // 4})


def get_provider(cfg: dict) -> Provider:
    if cfg["provider"] == "answers":
        from .judge import AnswersProvider
        return AnswersProvider(cfg)
    if cfg["provider"] == "fake" and not cfg.get("replay"):
        return FakeMotifProvider(cfg)
    return _get_provider(cfg)   
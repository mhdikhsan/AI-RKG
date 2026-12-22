"""The AIRISP vocabulary for profile_kg prompts and checks (step 2 of the re-typing plan).

Loads the repository's AIRISP (ontology/new_design/, see airisp_files.py) with the llm_motif vocabulary code, and adds what that code does not cover: Capability values (AIRISP defines Capability
outside the application contexts, linked by hasCapability) and the kind (Data, Model, Process, Agent) of each
element class.

Usage (repo root): .venv/bin/python -I profile_kg/vocab_airisp.py
writes profile_kg/vocab/airisp_vocab.json (machine-readable) and profile_kg/vocab/airisp_prompt_blocks.md (the
prompt blocks, for review).
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "profile_kg"), str(ROOT / "profile_kg/llm_motif"), str(ROOT / "profile_kg/llm_mitigation")]

import llm_mitigation.ontology as OM  # noqa: E402
from rdflib import RDF, RDFS, URIRef  # noqa: E402
from llm_motif.core import Vocab  # noqa: E402

from airisp_files import AIRISP as ONTO, ONTOLOGY  # noqa: E402
NS = "https://w3id.org/airisp#"
KINDS = ("Data", "Model", "Process", "Agent")


def _verify() -> dict:
    """The git commit and checksum of the ontology file, recorded in the vocabulary (no snapshot to verify)."""
    import subprocess
    f = ONTOLOGY[0]
    commit = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%H", "--", str(f.relative_to(ROOT))],
                            capture_output=True, text=True).stdout.strip() or "unknown"
    return {"commit": commit, "files": {p.name: {"sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in ONTOLOGY}}


@lru_cache(maxsize=1)
def load() -> "AirispVocab":
    manifest = _verify()
    pc = copy.deepcopy(OM.pipeline_config())
    pc["ak_namespace"] = NS
    onto = OM.Ontology(path=ONTO / "airisp.ttl", pcfg=pc)
    onto.g.parse(ONTO / "contexts.ttl")  # Ontology loads contexts only for its default path
    return AirispVocab(Vocab(onto), manifest)


class AirispVocab:
    def __init__(self, vocab: Vocab, manifest: dict):
        self.v, self.manifest, self.g = vocab, manifest, vocab.onto.g
        self.element_classes = list(vocab.element_classes)
        self.kind = {c: self._kind(c) for c in self.element_classes}
        self.context_classes = list(vocab.context_classes)
        self.values = {c: [i for i, _ in vocab.existing[c]] for c in self.context_classes}
        self.capabilities = self._individuals("Capability")

    def _kind(self, c: str) -> str:
        seen = c
        while seen and seen not in KINDS:
            seen = self.v.class_parent.get(seen, "")
        return seen or ""

    def _text(self, iri: URIRef) -> str:
        for p in (URIRef(NS + "description"), RDFS.comment):
            t = self.g.value(iri, p)
            if t:
                return " ".join(str(t).split())
        return ""

    def _individuals(self, cls: str) -> list[tuple[str, str, str]]:
        out = []
        for s in self.g.subjects(RDF.type, URIRef(NS + cls)):
            if isinstance(s, URIRef) and str(s).startswith(NS):
                name = self.g.value(s, URIRef(NS + "name"))
                out.append((str(s)[len(NS):], str(name or ""), self._text(s)))
        return sorted(out)

    # prompt blocks (element classes, context values and stakeholders reuse the llm_motif renderers)
    def element_classes_block(self) -> str:
        return self.v.element_classes_block()

    def context_values_block(self) -> str:
        return self.v.context_values_block()

    def capability_block(self) -> str:
        return "\n".join(f"- `{i}`" + (f" ({n})" if n else "") + (f": {d}" if d else "") for i, n, d in self.capabilities)

    def stakeholders_block(self) -> str:
        return self.v.stakeholders_block()

    def as_json(self) -> dict:
        return {"namespace": NS, "ontology_commit": self.manifest["commit"],
                "element_classes": {c: {"parent": self.v.class_parent.get(c, ""), "kind": self.kind[c],
                                        "definition": self.v.class_comment.get(c, "")} for c in self.element_classes},
                "context_classes": {c: [{"id": i, "name": n, "under": self.v.parents.get(i, []),
                                         "grouping_node": i in self.v.grouping} for i, n in self.v.existing[c]]
                                    for c in self.context_classes},
                "capabilities": [{"id": i, "name": n, "definition": d} for i, n, d in self.capabilities],
                "stakeholders": [{"id": i, "name": n} for i, n in self.v.stakeholders]}


if __name__ == "__main__":
    a = load()
    out = ROOT / "profile_kg/vocab"
    out.mkdir(exist_ok=True)
    (out / "airisp_vocab.json").write_text(json.dumps(a.as_json(), indent=1, ensure_ascii=False), encoding="utf-8")
    md = [f"# AIRISP prompt vocabulary (ontology commit {a.manifest['commit'][:7]})", "",
          "## Element classes", "", a.element_classes_block(), "",
          "## Context values", "", a.context_values_block(), "",
          "## Capabilities (hasCapability, not an application context)", "", a.capability_block(), "",
          "## Stakeholders", "", a.stakeholders_block(), ""]
    (out / "airisp_prompt_blocks.md").write_text("\n".join(md), encoding="utf-8")
    no_kind = [c for c, k in a.kind.items() if not k]
    print(f"element classes {len(a.element_classes)} (kinds: "
          f"{ {k: sum(1 for x in a.kind.values() if x == k) for k in KINDS} }; without kind: {no_kind})")
    print(f"context classes { {c: len(v) for c, v in a.values.items()} }; capabilities {len(a.capabilities)}; "
          f"stakeholders {len(a.v.stakeholders)}")
    print(f"wrote {out / 'airisp_vocab.json'} and {out / 'airisp_prompt_blocks.md'}")

import csv
import datetime
import hashlib
import html
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

QUERIES = "queries/paper"
RUN_TAG = "paper-extraction-2026-12-17"

LISTINGS = [
    {"id": "shape", "title": "airisp:PatternDetectionShape", "lang": "turtle", "open": True,
     "source": "ontology/new_design/shapes.ttl",
     "first": "airisp:PatternDetectionShape a sh:NodeShape ;", "last": "    ] ."},
    {"id": "cq1-matched", "title": "CQ1: matched risk patterns and indicated risks", "lang": "sparql", "open": True,
     "source": f"{QUERIES}/cq1_matched_patterns.rq"},
    {"id": "cq1-candidates", "title": "CQ1: specific candidate risks and where they manifest", "lang": "sparql", "open": True,
     "source": f"{QUERIES}/cq1_candidate_risks.rq"},
    {"id": "cq2", "title": "CQ2: evidence behind each specific candidate risk", "lang": "sparql", "open": True,
     "source": f"{QUERIES}/cq2_evidence.rq"},
    {"id": "cq3", "title": "CQ3: specific risks when one domain is added", "lang": "sparql", "open": True,
     "source": f"{QUERIES}/cq3_add_domain.rq"},
    {"id": "prompt-profile", "title": "Description of a record (three runs, Claude Haiku 5.5)", "lang": "markdown", "open": False,
     "source": "extractor/llm_motif/prompts/extract_profile.md", "rev": RUN_TAG},
    {"id": "prompt-judge", "title": "Choice between disagreeing runs (Claude Sonnet 5.5)", "lang": "text", "open": False,
     "source": "docs/experiments/integrate_runs.py", "rev": RUN_TAG,
     "first": 'JUDGE_SYSTEM = """You compare alternative descriptions of the same AI incident\'s workflow and pick the one that best fits the incident text.',
     "last": '                               "rationale": {"type": "string", "maxLength": 700}}}'},
    {"id": "prompt-agents", "title": "Agents as human or AI (Claude Haiku 5.5)", "lang": "text", "open": False,
     "source": "docs/experiments/classify_agents.py", "rev": RUN_TAG,
     "first": 'SYSTEM = """You classify the agents in a description of an AI incident.', "last": "}"},
]

RESULTS = [
    {"id": "cq1-matched", "caption": "Output of the first CQ1 query", "source": f"{QUERIES}/results/cq1_matched_patterns.csv"},
    {"id": "cq1-candidates", "caption": "Output of the second CQ1 query: one row per specific pattern and risk",
     "source": f"{QUERIES}/results/cq1_candidate_risks.csv"},
    {"id": "cq2", "caption": "Output of the CQ2 query (Table 3 of the paper)", "source": f"{QUERIES}/results/cq2_evidence.csv"},
    {"id": "cq3", "caption": "Output of the CQ3 query over all 21 domains (Table 4 of the paper keeps the risks that the chatbot does not have yet, with the highest lift per risk)",
     "source": f"{QUERIES}/results/cq3_add_domain.csv"},
]

SPARQL_KEYWORDS = (
    "PREFIX SELECT DISTINCT WHERE FILTER NOT EXISTS OPTIONAL UNION BIND AS GROUP ORDER BY DESC ASC IN "
    "COUNT GROUP_CONCAT COALESCE CONCAT STRENDS STR LIMIT HAVING VALUES"
).split()

SPARQL = re.compile(
    r"(?P<s>\"(?:[^\"\\\n]|\\.)*\")"
    r"|(?P<i><[^<>\s]*>)"
    r"|(?P<c>#[^\n]*)"
    r"|(?P<v>[?$][A-Za-z_][A-Za-z0-9_]*)"
    r"|(?P<k>\b(?:" + "|".join(sorted(SPARQL_KEYWORDS, key=len, reverse=True)) + r")\b)"
    r"|(?P<p>[A-Za-z][\w-]*:[\w-]*)"
    r"|(?P<n>\b\d+(?:\.\d+)?\b)"
)

TURTLE = re.compile(
    r"(?P<q>\"\"\"[\s\S]*?\"\"\")"
    r"|(?P<s>\"(?:[^\"\\\n]|\\.)*\")"
    r"|(?P<i><[^<>\s]*>)"
    r"|(?P<c>#[^\n]*)"
    r"|(?P<k>@prefix\b|(?<=\s)a(?=\s))"
    r"|(?P<p>[A-Za-z][\w-]*:[\w-]*)"
    r"|(?P<n>\b\d+(?:\.\d+)?\b)"
)

MARKDOWN = re.compile(
    r"(?P<h>^#{1,6} [^\n]*$)"
    r"|(?P<k>^[ \t]*(?:[-*]|\d+\.)(?= ))"
    r"|(?P<s>`[^`\n]+`)"
    r"|(?P<b>\*\*[^*\n]+\*\*)"
    r"|(?P<v>\{[A-Za-z_]+\})",
    re.M,
)


def span(kind, text):
    return f'<span class="t-{kind}">{html.escape(text, quote=False)}</span>'


def highlight(text, lang):
    if lang == "text":
        return html.escape(text, quote=False)
    pattern = {"sparql": SPARQL, "turtle": TURTLE, "markdown": MARKDOWN}[lang]
    out, pos = [], 0
    for m in pattern.finditer(text):
        out.append(html.escape(text[pos:m.start()], quote=False))
        kind, token = m.lastgroup, m.group()
        if kind == "q":
            out.append(span("s", '"""') + highlight(token[3:-3], "sparql") + span("s", '"""'))
        else:
            out.append(span(kind, token))
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def tracked(source):
    return git("ls-files", "--error-unmatch", source).returncode == 0


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_source(spec):
    if "rev" in spec:
        return subprocess.run(["git", "-C", str(ROOT), "show", f'{spec["rev"]}:{spec["source"]}'],
                              capture_output=True, check=True).stdout
    return (ROOT / spec["source"]).read_bytes()


def read_listing(spec):
    raw = read_source(spec)
    lines = raw.decode("utf-8").replace("\r\n", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    first, last = 1, len(lines)
    if "first" in spec:
        first = lines.index(spec["first"]) + 1
        last = lines.index(spec["last"], first) + 1
    text = "\n".join(lines[first - 1:last]) + "\n"
    return {
        "id": spec["id"],
        "source": spec["source"],
        "file_sha256": sha256(raw),
        "file_lines": len(lines),
        "first_line": first,
        "last_line": last,
        "lines": last - first + 1,
        "text_sha256": sha256(text.encode("utf-8")),
        "crlf_in_file": b"\r\n" in raw,
        "rev": spec.get("rev"),
        "tracked": "rev" in spec or tracked(spec["source"]),
    }, text


def render_listing(spec, info, text):
    whole = info["lines"] == info["file_lines"]
    extent = f'{info["lines"]} lines' if whole else f'lines {info["first_line"]}–{info["last_line"]} of {info["file_lines"]}'
    untracked = "" if info["tracked"] else ' <span class="note">(not in the repository at this commit)</span>'
    at = f' at tag <code>{html.escape(spec["rev"])}</code>' if "rev" in spec else ""
    return (
        f'<figure class="listing" id="listing-{spec["id"]}">\n'
        f'<details{" open" if spec["open"] else ""}>\n'
        f'<summary><span class="listing-title">{html.escape(spec["title"])}</span> '
        f'<span class="listing-extent">{info["lines"]} lines</span></summary>\n'
        f'<div class="code"><button class="copy" type="button" data-copy="code-{spec["id"]}">Copy</button>'
        f'<pre><code id="code-{spec["id"]}" class="lang-{spec["lang"]}" data-sha256="{info["text_sha256"]}">'
        f'{highlight(text, spec["lang"])}</code></pre></div>\n'
        f'<figcaption>Source: <code>{html.escape(spec["source"])}</code>{at}, {extent}{untracked}.<br>'
        f'sha256 of the file: <code class="hash">{info["file_sha256"]}</code></figcaption>\n'
        f'</details>\n</figure>'
    )


def is_number(value):
    return re.fullmatch(r"-?\d+(\.\d+)?", value) is not None


def cell(tag, value, numeric, extra=""):
    return f'<{tag}{extra}{' class="num"' if numeric else ""}>{html.escape(value)}</{tag}>'


def render_result(spec):
    rows = list(csv.reader((ROOT / spec["source"]).read_text(encoding="utf-8").splitlines()))
    columns = [all(is_number(r[i]) for r in rows[1:]) for i in range(len(rows[0]))]
    head = "".join(cell("th", h, columns[i], ' scope="col"') for i, h in enumerate(rows[0]))
    body = "".join("<tr>" + "".join(cell("td", v, columns[i]) for i, v in enumerate(r)) + "</tr>\n" for r in rows[1:])
    n = len(rows) - 1
    return (f'<div class="table-wrap"><table id="result-{spec["id"]}">\n'
            f'<caption>{html.escape(spec["caption"])}; {n} {"row" if n == 1 else "rows"}, '
            f'<code>{html.escape(spec["source"])}</code></caption>\n'
            f'<thead><tr>{head}</tr></thead>\n<tbody>\n{body}</tbody></table></div>')


def main():
    in_git = [spec["source"] for spec in LISTINGS + RESULTS if tracked(spec["source"])]
    commit = git("log", "-1", "--format=%H", "--", *in_git).stdout.strip()
    built = datetime.date.today().isoformat()
    page = (HERE / "template.html").read_text(encoding="utf-8")
    page = page.replace("{{commit}}", commit).replace("{{commit_short}}", commit[:7]).replace("{{built}}", built)
    assert "{{" not in page
    manifest = {"commit": commit, "built": built, "listings": [], "results": []}
    for spec in LISTINGS:
        info, text = read_listing(spec)
        manifest["listings"].append(info)
        marker = f'<!--listing:{spec["id"]}-->'
        assert page.count(marker) == 1, marker
        page = page.replace(marker, render_listing(spec, info, text))
    for spec in RESULTS:
        marker = f'<!--result:{spec["id"]}-->'
        assert page.count(marker) == 1, marker
        page = page.replace(marker, render_result(spec))
        manifest["results"].append({"id": spec["id"], "source": spec["source"], "sha256": sha256((ROOT / spec["source"]).read_bytes()),
                                    "tracked": tracked(spec["source"])})
    assert "<!--listing:" not in page and "<!--result:" not in page
    (HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
    (HERE / "listings.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    for item in manifest["listings"]:
        print(item["id"], item["source"], item["lines"], item["file_sha256"])


if __name__ == "__main__":
    main()

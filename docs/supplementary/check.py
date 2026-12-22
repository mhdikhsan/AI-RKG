import hashlib
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ANCHORS = ["shape", "detection-example", "uc1-query", "uc2-query", "uc-3", "prompts", "content"]
OLD_NAMES = re.compile(r"\bak:|airism|airkg", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids, self.links, self.external, self.placeholders = [], [], [], []
        self.code, self.texts, self.copy = None, {}, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and a.get("href", "").startswith("#"):
            self.links.append(a["href"][1:])
        if tag in ("script", "img", "link", "iframe") and re.match(r"(https?:)?//", a.get("src", a.get("href", ""))):
            self.external.append(a)
        if "data-placeholder" in a:
            self.placeholders.append(a["data-placeholder"])
        if "data-copy" in a:
            self.copy.append(a["data-copy"])
        if tag == "code" and a.get("id", "").startswith("code-"):
            self.code = a["id"]
            self.texts[self.code] = ""

    def handle_endtag(self, tag):
        if tag == "code":
            self.code = None

    def handle_data(self, data):
        if self.code:
            self.texts[self.code] += data


def read_source(item):
    if item["rev"]:
        return subprocess.run(["git", "-C", str(ROOT), "show", f'{item["rev"]}:{item["source"]}'], capture_output=True, check=True).stdout
    return (ROOT / item["source"]).read_bytes()


def source_text(item):
    lines = read_source(item).decode("utf-8").replace("\r\n", "\n").split("\n")
    return "\n".join(lines[item["first_line"] - 1:item["last_line"]]) + "\n"


def main():
    html_text = (HERE / "index.html").read_text(encoding="utf-8")
    manifest = json.loads((HERE / "listings.json").read_text(encoding="utf-8"))
    page = Page()
    page.feed(html_text)
    ok = True

    print("LISTINGS")
    for item in manifest["listings"]:
        on_page = page.texts.get("code-" + item["id"])
        source = source_text(item)
        file_hash = hashlib.sha256(read_source(item)).hexdigest()
        equal = on_page == source and file_hash == item["file_sha256"]
        ok &= equal
        old = sorted(set(OLD_NAMES.findall(source)))
        print(f'  {item["id"]}: equal to source {equal}; {item["lines"]} lines; copy button {"code-" + item["id"] in page.copy}; '
              f'old names {old or "none"}; in git {item["tracked"]}')
        ok &= not old
    ok &= len(page.texts) == len(manifest["listings"])

    print("ANCHORS")
    for anchor in ANCHORS:
        print(f"  #{anchor}: {page.ids.count(anchor) == 1}")
        ok &= page.ids.count(anchor) == 1
    broken = [link for link in page.links if link not in page.ids]
    duplicates = sorted({i for i in page.ids if page.ids.count(i) > 1})
    print(f"  links in the page {len(page.links)}, broken {broken}, duplicate ids {duplicates}")
    ok &= not broken and not duplicates

    print("RESULT TABLES")
    for item in manifest["results"]:
        equal = hashlib.sha256((ROOT / item["source"]).read_bytes()).hexdigest() == item["sha256"]
        present = f'id="result-{item["id"]}"' in html_text
        print(f'  {item["id"]}: on the page {present}; source unchanged {equal}; in git {item["tracked"]}')
        ok &= equal and present

    files = re.findall(r'url\("?([^")#][^")]*)"?\)', html_text)
    missing = [f for f in files if not (HERE / f).is_file()]
    print("EXTERNAL RESOURCES", page.external or "none", "| local files", len(files), "missing", missing or "none")
    ok &= not page.external and not missing
    print("PLACEHOLDERS")
    for name in page.placeholders:
        print("  " + name)
    print("RESULT", "ok" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

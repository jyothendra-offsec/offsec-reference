"""Source attribution from sources/: which PDF sections each page is built from.

sources/<id>.json are the section manifests written by tools/pdf_inventory.py;
sources/traceability.json maps section ids to destination pages. A section
without its own entry inherits the entry of its nearest mapped ancestor, so
every section resolves to a destination or to a documented exclusion.
"""
import json
import os

from .errors import BuildError

TREATMENTS = {"migrated", "concept", "merged", "excluded"}


def load(root):
    """(manifests by id, traceability dict) or ({}, None) when sources/ is absent."""
    folder = os.path.join(root, "sources")
    path = os.path.join(folder, "traceability.json")
    if not os.path.exists(path):
        return {}, None
    manifests = {}
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json") and name != "traceability.json":
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                data = json.load(f)
            manifests[data["id"]] = data
    with open(path, encoding="utf-8") as f:
        trace = json.load(f)
    return manifests, trace


def resolve(manifest, mapping):
    """section id -> (entry or None, id of the ancestor it was inherited from or None)."""
    out = {}
    for s in manifest["sections"]:
        probe = s["number"]
        while True:
            key = f"{manifest['id']}:{probe}"
            if key in mapping:
                out[s["id"]] = (mapping[key], None if probe == s["number"] else key)
                break
            if "." not in probe:
                out[s["id"]] = (None, None)
                break
            probe = probe.rsplit(".", 1)[0]
    return out


def check(manifests, trace):
    """Problems with the traceability file (an empty list when it is sound)."""
    problems = []
    known = {s["id"] for m in manifests.values() for s in m["sections"]}
    for key, entry in trace["sections"].items():
        if key not in known:
            problems.append(f"{key}: no such section in the manifests")
        if entry.get("treatment") not in TREATMENTS:
            problems.append(f"{key}: treatment must be one of {sorted(TREATMENTS)}")
        if entry.get("treatment") == "excluded":
            if not entry.get("reason"):
                problems.append(f"{key}: an exclusion needs a reason")
        elif not entry.get("dest"):
            problems.append(f"{key}: needs a destination page")
        unknown = set(entry) - {"dest", "treatment", "reason"}
        if unknown:
            problems.append(f"{key}: unknown key(s) {sorted(unknown)}")
    for m in manifests.values():
        if m["id"] not in trace["documents"]:
            problems.append(f"{m['id']}: missing from 'documents'")
        for sid, (entry, _) in resolve(m, trace["sections"]).items():
            if entry is None:
                problems.append(f"{sid}: not mapped (and no mapped ancestor)")
    return problems


def attach(site, root):
    """Fill page.provenance and check every destination page and anchor exists."""
    manifests, trace = load(root)
    if trace is None:
        return
    problems = check(manifests, trace)
    if problems:
        raise BuildError("sources/traceability.json:\n  " + "\n  ".join(problems[:20]))
    for m in manifests.values():
        doc = trace["documents"][m["id"]]
        by_section = {s["id"]: s for s in m["sections"]}
        for key, entry in trace["sections"].items():
            if not key.startswith(m["id"] + ":") or not entry.get("dest"):
                continue
            page_id, _, anchor = entry["dest"].partition("#")
            page = site.pages.get(page_id)
            if page is None:
                raise BuildError(f"sources/traceability.json: {key} -> unknown page {page_id!r}")
            if anchor and anchor not in page.ids:
                raise BuildError(f"sources/traceability.json: {key} -> missing anchor #{anchor} on {page_id}")
            s = by_section[key]
            group = next((g for g in page.provenance if g["id"] == m["id"]), None)
            if group is None:
                group = {"id": m["id"], "title": m["title"], "author": doc["author"], "items": []}
                page.provenance.append(group)
            group["items"].append({"number": s["number"], "title": s["title"], "pages": s["pages"],
                                   "treatment": entry["treatment"]})
    for page in site.pages.values():
        for g in page.provenance:
            g["items"].sort(key=lambda i: [int(x) for x in i["number"].split(".")])

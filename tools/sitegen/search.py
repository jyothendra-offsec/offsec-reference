"""Search index: one record for each page top and each h2/h3 section.

Written as a small script (`window.OSR_SEARCH_INDEX = {...}`) rather than JSON
so it loads from file:// as well as from a web server. The browser fetches it
only when someone starts searching.
"""
import json


def build_index(site):
    pages, records = [], []
    for page in site.ordered():
        pi = len(pages)
        pages.append([page.url, page.title, page.category.title if page.category else ""])
        for section in page.sections:
            # The page-top record has no heading of its own; it is found under the page title.
            records.append([pi, section["id"], section["title"] or page.title, section["text"]])
    payload = json.dumps({"pages": pages, "records": records}, ensure_ascii=False, separators=(",", ":"))
    return "window.OSR_SEARCH_INDEX=" + payload + ";\n"

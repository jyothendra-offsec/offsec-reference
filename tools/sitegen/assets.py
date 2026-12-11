"""Bundle the theme's CSS and JavaScript into fingerprinted files."""
import hashlib
import os
from pathlib import Path

CSS = ["tokens.css", "base.css", "layout.css", "components.css", "prose.css",
       "code.css", "search.css", "home.css", "print.css"]
JS = ["core.js", "nav.js", "copy.js", "overflow.js", "toc.js", "search.js"]


def _bundle(folder, names):
    parts = []
    for name in names:
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            parts.append(f"/* {name} */\n" + f.read().strip() + "\n")
    return "\n".join(parts)


def _write(out_dir, stem, ext, text):
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:10]
    rel = f"assets/{stem}.{digest}.{ext}"
    path = os.path.join(out_dir, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return rel


def write_assets(theme_dir, out_dir, search_index_js):
    assets_dir = os.path.join(theme_dir, "assets")
    urls = {
        "css": _write(out_dir, "site", "css", _bundle(os.path.join(assets_dir, "css"), CSS)),
        "js": _write(out_dir, "site", "js", _bundle(os.path.join(assets_dir, "js"), JS)),
        "search_index": _write(out_dir, "search-index", "js", search_index_js),
    }
    with open(os.path.join(assets_dir, "favicon.svg"), encoding="utf-8") as f:
        favicon = f.read()
    with open(os.path.join(out_dir, "assets", "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(favicon)
    urls["favicon"] = "assets/favicon.svg"
    for name in ("hero", "learning"):
        image = (Path(assets_dir) / f"home-{name}.webp").read_bytes()
        digest = hashlib.sha256(image).hexdigest()[:10]
        rel = f"assets/home-{name}.{digest}.webp"
        (Path(out_dir) / rel).write_bytes(image)
        urls[f"home_{name}"] = rel
    return urls

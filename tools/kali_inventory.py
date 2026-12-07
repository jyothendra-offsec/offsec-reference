#!/usr/bin/env python3
"""Build content/_kali_inventory.json from Kali Linux's own package sources.

The inventory is the list of packages that Kali's menu metapackages
(kali-tools-*) depend on or recommend, read from the kali-meta source package
on Kali's GitLab. For each package it records the Kali menus it appears in and
the package description and homepage from the package's debian/control file,
taken from Kali's GitLab where Kali maintains the package. Packages that Kali
imports unchanged from Debian have no Kali repository; their metadata is taken
from the local apt cache if available and marked with that source.

Usage:
    python3 tools/kali_inventory.py            # fetch and write the inventory
    python3 tools/kali_inventory.py --offline  # rebuild from the cache only

Network access to gitlab.com is needed for a fresh fetch. Fetched files are
cached in .cache/kali/ (git-ignored) so a rebuild is reproducible.
"""
import argparse
import concurrent.futures
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache", "kali")
OUT = os.path.join(ROOT, "content", "_kali_inventory.json")
META_URL = "https://gitlab.com/kalilinux/packages/kali-meta/-/raw/kali/master/debian/control"
PKG_URL = "https://gitlab.com/kalilinux/packages/{}/-/raw/kali/master/debian/control"
PKG_PAGE = "https://gitlab.com/kalilinux/packages/{}"
TOOLS_PAGE = "https://www.kali.org/tools/{}/"
# Binary packages built from a source package of another name (checked against Kali's GitLab).
SOURCE_NAMES = {"peass": "peass-ng"}

# Kali menu metapackages and the title used for each on the site. The
# kali-tools-top10 list is kept as a flag, not a menu.
MENUS = {
    "kali-tools-information-gathering": "Information gathering",
    "kali-tools-vulnerability": "Vulnerability analysis",
    "kali-tools-web": "Web application assessment",
    "kali-tools-database": "Database assessment",
    "kali-tools-passwords": "Password attacks",
    "kali-tools-wireless": "Wireless attacks",
    "kali-tools-802-11": "802.11 (Wi-Fi)",
    "kali-tools-bluetooth": "Bluetooth",
    "kali-tools-rfid": "RFID",
    "kali-tools-sdr": "Software-defined radio",
    "kali-tools-voip": "VoIP",
    "kali-tools-reverse-engineering": "Reverse engineering",
    "kali-tools-exploitation": "Exploitation tools",
    "kali-tools-social-engineering": "Social engineering",
    "kali-tools-sniffing-spoofing": "Sniffing and spoofing",
    "kali-tools-post-exploitation": "Post-exploitation",
    "kali-tools-forensics": "Forensics",
    "kali-tools-reporting": "Reporting",
    "kali-tools-crypto-stego": "Cryptography and steganography",
    "kali-tools-fuzzing": "Fuzzing",
    "kali-tools-hardware": "Hardware",
    "kali-tools-gpu": "GPU tools",
    "kali-tools-windows-resources": "Windows resources",
    "kali-tools-identify": "Identify (NIST CSF)",
    "kali-tools-protect": "Protect (NIST CSF)",
    "kali-tools-detect": "Detect (NIST CSF)",
    "kali-tools-respond": "Respond (NIST CSF)",
    "kali-tools-recover": "Recover (NIST CSF)",
}
TOP10 = "kali-tools-top10"


def fetch(url, cache_name, offline):
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    if offline:
        return None
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = r.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError):
        data = ""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(data)
    return data


def paragraphs(control):
    """Split a debian/control file into field dictionaries."""
    out = []
    for block in re.split(r"\n\s*\n", control):
        fields, key = {}, None
        for line in block.splitlines():
            if line.startswith("#"):
                continue
            m = re.match(r"^([A-Za-z0-9-]+):\s?(.*)$", line)
            if m:
                key = m.group(1)
                fields[key] = m.group(2)
            elif key and line.startswith((" ", "\t")):
                fields[key] += "\n" + line.strip()
        if fields:
            out.append(fields)
    return out


def relations(value):
    names = []
    for item in value.replace("\n", " ").split(","):
        item = item.strip()
        if not item or item.startswith("$"):
            continue
        name = re.sub(r"\s*[\(\[<].*$", "", item.split("|")[0]).strip()
        if name:
            names.append(name)
    return names


def description(text):
    """Synopsis and long description from a Description field."""
    lines = text.split("\n")
    synopsis = lines[0].strip()
    body = []
    for line in lines[1:]:
        body.append("" if line.strip() == "." else line.strip())
    long = re.sub(r"\n{2,}", "\n\n", "\n".join(body)).strip()
    return synopsis, long


def apt_show(package):
    try:
        out = subprocess.run(["apt-cache", "show", "--no-all-versions", package],
                             capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    paras = paragraphs(out)
    return paras[0] if paras else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--offline", action="store_true", help="use cached files only")
    args = ap.parse_args()

    meta = fetch(META_URL, "kali-meta.control", args.offline)
    if not meta:
        sys.exit("kali-meta control file unavailable")
    menus, top10 = {}, set()
    for p in paragraphs(meta):
        name = p.get("Package", "")
        deps = relations(p.get("Depends", "")) + relations(p.get("Recommends", ""))
        deps = [d for d in deps if not d.startswith("kali-")]
        if name == TOP10:
            top10 = set(deps)
        elif name in MENUS:
            for d in deps:
                menus.setdefault(d, []).append(name)

    def one(pkg):
        src_name = SOURCE_NAMES.get(pkg, pkg)
        control = fetch(PKG_URL.format(src_name), f"pkg/{src_name}.control", args.offline)
        source = None
        para = None
        if control:
            for p in paragraphs(control):
                if p.get("Package") == pkg:
                    para = p
                    break
            if para is not None:
                src = next((p for p in paragraphs(control) if "Source" in p), {})
                para.setdefault("Homepage", src.get("Homepage", ""))
                source = PKG_PAGE.format(src_name)
        if para is None:
            para = apt_show(pkg)
            if para:
                source = "apt-cache (Ubuntu archive; Kali imports this package from Debian)"
        return pkg, para, source

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(one, sorted(menus)))

    packages = []
    for pkg, para, source in results:
        entry = {
            "package": pkg,
            "menus": sorted(menus[pkg], key=list(MENUS).index),
            "top10": pkg in top10,
            "kali_tools_page": TOOLS_PAGE.format(SOURCE_NAMES.get(pkg, pkg)),
        }
        if para and para.get("Description"):
            synopsis, long = description(para["Description"])
            entry.update({"summary": synopsis, "description": long,
                          "homepage": para.get("Homepage", "").strip(),
                          "metadata_source": source})
        else:
            entry.update({"summary": "", "description": "", "homepage": "", "metadata_source": None})
        packages.append(entry)

    data = {
        "about": "Packages in Kali Linux's tool menus, read from the kali-meta source package and each "
                 "package's debian/control. Generated by tools/kali_inventory.py; do not edit by hand.",
        "source": META_URL,
        "generated": datetime.date.today().isoformat(),
        "menus": [{"id": m, "title": t} for m, t in MENUS.items()],
        "packages": packages,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    missing = sum(1 for p in packages if not p["summary"])
    print(f"{len(packages)} packages, {missing} without metadata -> {os.path.relpath(OUT, ROOT)}")


if __name__ == "__main__":
    main()

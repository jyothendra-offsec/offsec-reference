#!/usr/bin/env python3
"""Build the offsec-reference site.

    python tools/build.py                 # writes ./site
    python tools/build.py --out /tmp/site
    python tools/build.py --base-path /offsec-reference/   # for 404.html on a sub-path host

Every other page uses relative links, so the output also works when opened
straight from disk. Only 404.html, which a web server may serve for any
missing path, needs to know the base path the site is published under.
"""
import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

from sitegen import BuildError, build  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", default=os.path.join(ROOT, "site"), help="output directory (default: ./site)")
    parser.add_argument("--base-path", default="/", help="URL path the site is served from (default: /)")
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        site = build(ROOT, os.path.abspath(args.out), base_path=args.base_path)
    except BuildError as exc:
        print(f"build failed: {exc}", file=sys.stderr)
        return 1
    pages = len(site.ordered())
    reviews = sum(p.review_count for p in site.ordered())
    print(f"built {pages} pages ({reviews} 'Needs review' notes) into {os.path.relpath(args.out)} "
          f"in {time.perf_counter() - started:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())

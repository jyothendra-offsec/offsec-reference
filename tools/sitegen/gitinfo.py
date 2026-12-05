"""Dates and build information from Git.

A page's "last updated" date is the committer date of the last commit that
touched its source file. It is omitted, never guessed, when Git is missing,
the file is untracked, or the file has uncommitted changes.
"""
import subprocess


def _git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True).stdout


def file_dates(root, subdir="content"):
    """Map 'content/...' paths to 'YYYY-MM-DD' for committed, unmodified files."""
    try:
        log = _git(root, "-c", "core.quotePath=false", "log", "--format=@%cI", "--name-only", "--", subdir)
        dirty = _git(root, "-c", "core.quotePath=false", "status", "--porcelain", "--untracked-files=all", "--", subdir)
    except (OSError, subprocess.CalledProcessError):
        return {}
    dates, current = {}, None
    for line in log.splitlines():
        if line.startswith("@"):
            current = line[1:11]
        elif line and current and line not in dates:
            dates[line] = current
    changed = {line[3:].split(" -> ")[-1] for line in dirty.splitlines() if len(line) > 3}
    return {path: date for path, date in dates.items() if path not in changed}


def build_info(root):
    """Short commit id and date of HEAD, and whether the tree has local changes."""
    try:
        commit = _git(root, "rev-parse", "--short", "HEAD").strip()
        date = _git(root, "log", "-1", "--format=%cI").strip()[:10]
        dirty = bool(_git(root, "status", "--porcelain").strip())
    except (OSError, subprocess.CalledProcessError):
        return None
    return {"commit": commit, "date": date, "dirty": dirty}

"""Check that every package named in content/_catalog/tools/*.json exists.

A name counts as checked when Kali's GitLab holds a debian/control for its
source package that builds a binary of that name, or, for packages Kali takes
unchanged from Debian, when `apt-cache show` on this machine knows it. Run it
after editing a tool's "packages" list:

    python3 tools/check_packages.py            # uses .cache/kali when present
    python3 tools/check_packages.py --refresh  # fetch again
"""
import argparse
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kali_inventory as K  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Binary package -> source package, where they differ.
SOURCE = {
    "auditd": "audit",
    "bind9-dnsutils": "bind9",
    "default-mysql-client": "mysql-defaults",
    "freerdp2-x11": "freerdp2",
    "freerdp3-x11": "freerdp3",
    "krb5-user": "krb5",
    "ldap-utils": "openldap",
    "libcap2-bin": "libcap2",
    "nfs-common": "nfs-utils",
    "openssh-client": "openssh",
    "peass": "peass-ng",
    "proxychains4": "proxychains-ng",
    "putty-tools": "putty",
    "python3-impacket": "impacket",
    "python3-ldapdomaindump": "ldapdomaindump",
    "python3-lsassy": "python-lsassy",
    "python3-minikerberos": "python-minikerberos",
    "python3-oletools": "python-oletools",
    "python3-wsgidav": "wsgidav",
    "redis-tools": "redis",
    "smbclient": "samba",
    "snmp": "net-snmp",
    "tigervnc-viewer": "tigervnc",
    "tshark": "wireshark",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--refresh", action="store_true", help="ignore cached control files")
    args = ap.parse_args()
    if args.refresh:
        shutil.rmtree(os.path.join(K.CACHE, "pkg"), ignore_errors=True)
    tool_dir = os.path.join(ROOT, "content", "_catalog", "tools")
    failures = 0
    for name in sorted(os.listdir(tool_dir)):
        with open(os.path.join(tool_dir, name), encoding="utf-8") as f:
            tool = json.load(f)
        for pkg in tool.get("packages", []):
            source = SOURCE.get(pkg, K.SOURCE_NAMES.get(pkg, pkg))
            control = K.fetch(K.PKG_URL.format(source), f"pkg/{source}.control", False)
            if control and any(p.get("Package") == pkg for p in K.paragraphs(control)):
                where = "Kali GitLab " + source
            elif K.apt_show(pkg):
                where = "apt-cache"
            else:
                where = None
                failures += 1
            print(f"{tool['id']:32} {pkg:28} {where or 'NOT FOUND'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

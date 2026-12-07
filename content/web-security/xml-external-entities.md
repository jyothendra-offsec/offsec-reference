---
title: XML external entity (XXE) injection
description: How XML parsers resolve external entities — XML building blocks, local file disclosure, blind and out-of-band XXE, reading source code, the rare code-execution case — with a harmless parser check, secure parser settings and detection.
class: sensitive
status: unverified
related:
  - web-security/index
  - web-security/file-inclusion
  - web-security/vulnerable-components
  - information-gathering/web-enumeration
references:
  - cwe-611
  - owasp-cs-xxe
  - portswigger-xxe
  - php-wrappers
  - owasp-wstg
  - attack-t1190
  - payloadsallthethings
---

## Overview

XML can define entities, named values that the parser substitutes into the
document. An *external* entity takes its value from a URI, such as a local file
or a URL. If an application parses XML from users with external entities
enabled, the user decides which files the server reads and which hosts it
contacts.

## Purpose

- Understand the XML features involved and why parsers are vulnerable.
- Know the variants: in-band disclosure, blind and out-of-band, SSRF.
- Configure parsers safely and detect attempts.

## Technical explanation

### XML building blocks

| Part | Meaning | Example |
|---|---|---|
| Declaration | First line; states version and encoding | `<?xml version="1.0" encoding="UTF-8"?>` |
| Element | A start tag, content and end tag | `<date>01-01-2022</date>` |
| Tag | The name in angle brackets | `<date>` |
| Attribute | Name and value inside a start tag | `version="1.0"` |
| Entity | A named value referenced as `&name;` | `&lt;` |
| Document type definition (DTD) | Declares the document's structure and its entities | `<!DOCTYPE ...>` |

### How external entities expose files

An attacker who controls the XML adds a DTD that declares an entity whose value
comes from a `file://` URI, then references that entity inside an element the
application echoes back (for example the e-mail field of a form that the
response repeats). The parser replaces the reference with the file's content.
The source notes show this reading `/etc/passwd` and application files. Some
Java parsers return a directory listing when the URI is a folder, which helps
find files.

### Blind and out-of-band XXE

When nothing from the document is echoed, testers use parameter entities
(entities used inside the DTD itself) and an external DTD on a server they
control. The parser fetches that DTD, reads the local file and sends its
content to the tester's server in a second request. The same mechanism makes
the server request internal URLs (server-side request forgery).

### Reading source code

A file containing characters that are special in XML (`<`, `>`, `&`) breaks
parsing when substituted directly. On PHP the `php://filter` wrapper returns the
file Base64-encoded, which contains no special characters; other techniques
wrap the content in a `CDATA` section through an external DTD.

### Code execution

The source shows command execution through PHP's `expect://` wrapper. It only
works when the PECL `expect` extension is installed, which is rare; spaces and
characters such as `|`, `<`, `>`, `{`, `}` and `&` must be avoided or encoded in the
command.

### Entity expansion

Not covered by the source: nested internal entities that expand exponentially
("billion laughs") exhaust parser memory. The same parser settings that block
XXE also block it.

## Relevant tools

| Tool | Use here |
|---|---|
| [Burp Suite](tool:burp-suite) | Intercept XML requests and edit the document |
| [cURL](tool:curl) | Send a test document (below) |
| [Python HTTP server](tool:python-http-server) | Receives out-of-band requests in a lab |

## Safe technical references

Check whether an endpoint processes DTDs at all. This document declares an
*internal* entity only: it reads no file and contacts no host. If the response
shows `refcheck7391` where `&probe;` was placed, the parser expands entities and
external-entity testing is warranted (with approval):

```bash class=assessment
curl -s -X POST 'https://<host>/<endpoint>' -H 'Content-Type: application/xml' \
  --data '<?xml version="1.0"?><!DOCTYPE r [<!ENTITY probe "refcheck7391">]><r><email>&probe;</email></r>'
```

Disable DTDs in Java's `DocumentBuilderFactory` (from the OWASP XXE
Prevention Cheat Sheet):

```java class=defensive
DocumentBuilderFactory dbf = DocumentBuilderFactory.newInstance();
dbf.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
dbf.setXIncludeAware(false);
```

Parse untrusted XML in Python with `defusedxml`, which rejects external
entities and entity-expansion attacks:

```python class=defensive
import defusedxml.ElementTree as ET

root = ET.fromstring(untrusted_xml)
```

## Important parameters

| Platform | Safe setting |
|---|---|
| Java (`DocumentBuilderFactory`, SAX, StAX) | Disallow DOCTYPE declarations; if DTDs are needed, disable external general and parameter entities |
| .NET | `XmlReaderSettings.DtdProcessing = DtdProcessing.Prohibit` (its default); on .NET Framework before 4.5.2, set `XmlDocument.XmlResolver = null` |
| PHP (libxml 2.9+) | External entities are not loaded by default; do not pass `LIBXML_NOENT` or `LIBXML_DTDLOAD` |
| Python | Use `defusedxml` for untrusted input |

## Common mistakes

- Assuming JSON-only APIs are safe. Many frameworks also accept XML when the
  `Content-Type` is changed, and file formats such as DOCX, XLSX and SVG are XML.
- Testing with `/etc/passwd` on Windows hosts; use a Windows path such as
  `C:\Windows\win.ini`.
- Expecting `expect://` to work; it needs an extension that is almost never
  installed.
- Pointing out-of-band tests at third-party collaborator services without
  agreement; file contents leave the client's network.

## Detection opportunities

- Requests to APIs containing `<!DOCTYPE` or `<!ENTITY`, which normal clients
  rarely send.
- Outbound HTTP, FTP or DNS requests from application servers to unknown hosts
  (out-of-band XXE and SSRF).
- XML parser errors in application logs from one client.
- Application servers reading files outside their own folders (file auditing).

## Mitigation

- Disable DTD processing in every XML parser, or at least external entities and
  external DTD loading.
- Prefer simpler formats such as JSON where XML features are not needed.
- Patch XML libraries and parsers; older versions enable external entities by
  default.
- Validate uploaded office documents and SVG files with safe parsers.
- Block unneeded outbound connections from application servers.

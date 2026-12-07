"""Markdown → HTML for one page.

CommonMark (markdown-it-py) with tables, raw HTML disabled, and these additions:

* Headings get GitHub-compatible ids, so `page.md#heading` links work on GitHub
  and on the site, and the heading text links to itself.
* GitHub alerts (`> [!NOTE]`, `> [!WARNING]`, ...) become callouts. A warning
  that opens with `**Needs review:**` becomes a "Needs review" callout and is
  counted for the page status.
* Fenced code is highlighted at build time (highlight.py: a command-line tokenizer for
  bash and cmd, Pygments for the rest), numbered by line, and wrapped with a header:
  language label, its content class and, for administration, defensive and
  read-only assessment blocks only, a copy button (hidden until JavaScript
  enables it). Every fence must name a known language; `class=<key>` after it
  sets the block's class, which otherwise is the page's (see policy.py).
* Links to other pages are written as `other-page.md#anchor`; they are checked
  and rewritten to the generated `.html` files with relative URLs. Links to a
  tool entry are written as `tool:<id>`.
* Topic pages must use the level-2 sections of policy.TOPIC_SECTIONS in order.
* Section text (prose and code) is collected for the search index.
"""
import html
import posixpath
import re

from markdown_it import MarkdownIt
import functools

from pygments.lexers import (BashLexer, BatchLexer, CLexer, CSharpLexer, IniLexer, JavaLexer, JavascriptLexer, JsonLexer,
                             KustoLexer, PhpLexer, PowerShellLexer, PythonLexer, SqlLexer, TextLexer, VbNetLexer,
                             XmlLexer, YamlLexer)

from . import policy
from .errors import BuildError
from .highlight import highlight as highlight_block

# Fence info string -> (label shown on the block, Pygments lexer class).
LANGUAGES = {
    "bash": ("bash", BashLexer),
    "powershell": ("PowerShell", PowerShellLexer),
    "cmd": ("cmd", BatchLexer),
    "c": ("C", CLexer),
    "text": ("text", TextLexer),
    "yaml": ("YAML", YamlLexer),
    "sql": ("SQL", SqlLexer),
    "json": ("JSON", JsonLexer),
    "xml": ("XML", XmlLexer),
    "ini": ("ini", IniLexer),
    "kql": ("KQL", KustoLexer),
    "python": ("Python", PythonLexer),
    # PHP snippets may omit the opening <?php tag.
    "php": ("PHP", functools.partial(PhpLexer, startinline=True)),
    "javascript": ("JavaScript", JavascriptLexer),
    "java": ("Java", JavaLexer),
    "csharp": ("C#", CSharpLexer),
    "vb": ("VB", VbNetLexer),
}
CALLOUTS = {
    "note": "Note",
    "tip": "Tip",
    "important": "Important",
    "warning": "Warning",
    "caution": "Caution",
    "review": "Needs review",
}
# Ids made by the templates and scripts all start with this prefix; headings may not.
RESERVED_ID_PREFIX = "osr-"

_ALERT = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\][ \t]*")
_ICON_PATHS = {
    "note": '<circle cx="8" cy="8" r="6.25"/><path d="M8 7.25v4"/><path d="M8 4.75v.01"/>',
    "tip": '<path d="M5.75 11.5h4.5M6.5 13.75h3"/><path d="M8 2.25a3.75 3.75 0 0 0-2.25 6.75c.5.38.75.85.75 1.35v.15h3v-.15c0-.5.25-.97.75-1.35A3.75 3.75 0 0 0 8 2.25Z"/>',
    "important": '<path d="M2.75 3.25h10.5v7.5H8.5l-3 2.5v-2.5H2.75z"/><path d="M8 5.25v2.5"/><path d="M8 9.25v.01"/>',
    "warning": '<path d="M8 2.25 14.25 13.25H1.75z"/><path d="M8 6.5v3"/><path d="M8 11.25v.01"/>',
    "caution": '<path d="M5.5 1.75h5l3.75 3.75v5l-3.75 3.75h-5L1.75 10.5v-5z"/><path d="M8 5v3.5"/><path d="M8 10.75v.01"/>',
}
_ICON_PATHS["review"] = _ICON_PATHS["warning"]


def icon(name):
    return ('<svg class="callout-icon" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" '
            'focusable="false" fill="none" stroke="currentColor" stroke-width="1.5" '
            f'stroke-linecap="round" stroke-linejoin="round">{_ICON_PATHS[name]}</svg>')


def slugify(text):
    """GitHub's heading-anchor algorithm: lowercase, drop punctuation, spaces to hyphens."""
    slug = re.sub(r"[^\w\- ]", "", text.strip().lower())
    return slug.replace(" ", "-")


def unique_id(base, used):
    base = base or "section"
    candidate, n = base, 0
    while candidate in used:
        n += 1
        candidate = f"{base}-{n}"
    used.add(candidate)
    return candidate


def rel_url(from_url, to_url):
    """Relative URL from one generated file to another (both site-root relative)."""
    return posixpath.relpath(to_url, posixpath.dirname(from_url) or ".")


def inline_text(token):
    parts = []
    for child in token.children or []:
        if child.type in ("text", "code_inline"):
            parts.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            parts.append(" ")
    return re.sub(r"\s+", " ", "".join(parts)).strip()


# --------------------------------------------------------------------------
# Core rules (token stream rewrites)
# --------------------------------------------------------------------------
def _matching_close(tokens, start):
    depth = 0
    for j in range(start, len(tokens)):
        if tokens[j].type == "blockquote_open":
            depth += 1
        elif tokens[j].type == "blockquote_close":
            depth -= 1
            if depth == 0:
                return tokens[j]
    raise AssertionError("unbalanced blockquote")


def _callouts(state):
    tokens, env = state.tokens, state.env
    for i, tok in enumerate(tokens):
        if tok.type != "blockquote_open" or i + 3 >= len(tokens):
            continue
        para, inline = tokens[i + 1], tokens[i + 2]
        if para.type != "paragraph_open" or inline.type != "inline":
            continue
        children = inline.children
        if not children or children[0].type != "text" or not _ALERT.match(children[0].content):
            continue
        kind = _ALERT.match(children[0].content).group(1).lower()
        rest = _ALERT.sub("", children[0].content, count=1)
        if rest:
            children[0].content = rest
        else:
            del children[0]
            if children and children[0].type in ("softbreak", "hardbreak"):
                del children[0]
            # markdown-it leaves an empty text token before inline markup such as **...**.
            while children and children[0].type == "text" and not children[0].content:
                del children[0]
        if (kind == "warning" and len(children) >= 3 and children[0].type == "strong_open"
                and children[1].type == "text" and children[1].content.strip() == "Needs review:"
                and children[2].type == "strong_close"):
            del children[0:3]
            if children and children[0].type == "text":
                children[0].content = children[0].content.lstrip()
            kind = "review"
            env["review_count"] += 1
        if not children:  # the marker stood alone in its paragraph
            para.hidden = tokens[i + 3].hidden = True
        tok.meta["callout"] = kind
        _matching_close(tokens, i).meta["callout"] = kind


def _headings(state):
    tokens, env = state.tokens, state.env
    previous = 1
    for i, tok in enumerate(tokens):
        if tok.type != "heading_open":
            continue
        level = int(tok.tag[1])
        line = tok.map[0] + 1 if tok.map else "?"
        if level == 1:
            raise BuildError(f"{env['src']}:{line}: no level-1 headings in the body; "
                             "the front-matter title is the page heading")
        if level > previous + 1:
            raise BuildError(f"{env['src']}:{line}: heading level jumps from h{previous} to h{level}")
        previous = level
        inline = tokens[i + 1]
        text = inline_text(inline)
        slug = slugify(text)
        if slug.startswith(RESERVED_ID_PREFIX):
            raise BuildError(f"{env['src']}:{line}: heading id {slug!r} starts with "
                             f"{RESERVED_ID_PREFIX!r}, which is reserved for the site templates")
        hid = unique_id(slug, env["ids"])
        tok.attrSet("id", hid)
        anchor = None if any(c.type == "link_open" for c in inline.children or []) else hid
        tok.meta["anchor"] = tokens[i + 2].meta["anchor"] = anchor
        env["headings"].append({"level": level, "id": hid, "text": text})


def _resolve_href(href, env, line):
    page = env["page"]
    if href.startswith("#"):
        env["anchor_checks"].append((page.id, href[1:], line))
        return href
    if href.startswith("tool:"):
        tid = href[5:]
        if tid not in env["tools"].anchor:
            raise BuildError(f"{env['src']}:{line}: unknown tool {tid!r} (add content/_catalog/tools/{tid}.json)")
        target_id, anchor = env["tools"].anchor[tid]
        page.tool_links.add(tid)
        return rel_url(page.url, env["pages"][target_id].url) + ("#" + anchor if anchor else "")
    if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
        if not href.startswith(("https://", "http://", "mailto:")):
            raise BuildError(f"{env['src']}:{line}: unsupported link scheme in {href!r}")
        return href
    path, _, fragment = href.partition("#")
    if not path.endswith(".md"):
        raise BuildError(f"{env['src']}:{line}: link to {href!r}; link to another page as 'page.md'")
    target_id = posixpath.normpath(posixpath.join(posixpath.dirname(page.id), path[:-3]))
    target = env["pages"].get(target_id)
    if target is None:
        raise BuildError(f"{env['src']}:{line}: broken link {href!r} (no content/{target_id}.md)")
    if fragment:
        env["anchor_checks"].append((target.id, fragment, line))
    url = rel_url(page.url, target.url)
    return url + ("#" + fragment if fragment else "")


def _links(state):
    env = state.env
    for tok in state.tokens:
        if tok.type != "inline":
            continue
        line = tok.map[0] + 1 if tok.map else "?"
        for child in tok.children or []:
            if child.type == "link_open":
                href = _resolve_href(child.attrGet("href"), env, line)
                child.attrSet("href", href)
                if href.startswith(("https://", "http://")):
                    child.attrSet("class", "external")
                    child.attrSet("rel", "noopener noreferrer")
            elif child.type == "image":
                raise BuildError(f"{env['src']}:{line}: images are not supported yet")


# --------------------------------------------------------------------------
# Render rules
# --------------------------------------------------------------------------
def _blockquote_open(self, tokens, idx, options, env):
    kind = tokens[idx].meta.get("callout")
    if not kind:
        return "<blockquote>\n"
    extra = ""
    if kind == "review":  # numbered so the page header can link to the first one
        env["review_seq"] = env.get("review_seq", 0) + 1
        extra = f' id="osr-review-{env["review_seq"]}"'
    return (f'<div class="callout callout-{kind}" role="note"{extra}>\n'
            f'<p class="callout-title">{icon(kind)}<span>{CALLOUTS[kind]}</span></p>\n')


def _blockquote_close(self, tokens, idx, options, env):
    return "</div>\n" if tokens[idx].meta.get("callout") else "</blockquote>\n"


def _heading_open(self, tokens, idx, options, env):
    out = self.renderToken(tokens, idx, options, env)
    anchor = tokens[idx].meta.get("anchor")
    return out + (f'<a class="heading-link" href="#{html.escape(anchor)}">' if anchor else "")


def _heading_close(self, tokens, idx, options, env):
    prefix = "</a>" if tokens[idx].meta.get("anchor") else ""
    return prefix + self.renderToken(tokens, idx, options, env)


def fence_info(info, env, line):
    """(language, class) of a fence, enforcing the content policy."""
    words = info.split()
    lang = words[0] if words else ""
    if lang not in LANGUAGES:
        raise BuildError(f"{env['src']}:{line}: code fence needs a language id, one of "
                         f"{', '.join(sorted(LANGUAGES))} (got {lang or 'none'!r})")
    page_cls = env["page"].cls
    cls = None
    for word in words[1:]:
        key, _, value = word.partition("=")
        if key != "class" or value not in policy.CLASSES:
            raise BuildError(f"{env['src']}:{line}: unsupported fence attribute {word!r}; "
                             f"use class=<{'|'.join(policy.CLASSES)}>")
        cls = value
    if cls is None:
        cls = page_cls
    if cls is None or not policy.code_allowed(cls):
        raise BuildError(f"{env['src']}:{line}: a {cls or 'home'!r} page or block may not hold commands; "
                         "explain the mechanism instead, or mark a safe block (for example a detection "
                         "query) with class=defensive or class=assessment")
    if page_cls and policy.sensitivity(cls) > policy.sensitivity(page_cls):
        raise BuildError(f"{env['src']}:{line}: block class {cls!r} is more sensitive than the page class "
                         f"{page_cls!r}; raise the page class")
    return lang, cls


def _fence(self, tokens, idx, options, env):
    tok = tokens[idx]
    line = tok.map[0] + 1 if tok.map else "?"
    if tok.info.startswith("osr-command "):
        if not env["page"].generated:
            raise BuildError(f"{env['src']}:{line}: osr-command blocks are made by the catalogue only")
        tid, _, cid = tok.info.split(None, 1)[1].partition("/")
        tool = env["tools"].tools[tid]
        cmd = next(c for c in tool["commands"] if c["id"] == cid)
        env["page"].code_classes.add(cmd.get("class", tool["class"]))
        return command_card(tool, cmd, env["tools"])
    lang, cls = fence_info(tok.info, env, line)
    env["page"].code_classes.add(cls)
    label, lexer = LANGUAGES[lang]
    return code_block(tok.content.rstrip("\n"), lang, cls)


def code_block(src, lang, cls, label=None):
    """Terminal-style block: header (language, class, wrap, copy) and line-numbered body.

    The copy button copies the text of the <code> element, which `highlight` guarantees
    is exactly `src`; line numbers are CSS counters and are not part of that text.
    """
    lang_label, lexer = LANGUAGES[lang]
    label = label or lang_label
    code = highlight_block(src, lang, None if lang in ("bash", "cmd") else lexer)
    lines = src.count("\n") + 1
    copy = (f'<button type="button" class="code-copy" hidden aria-label="Copy {html.escape(label)} code">Copy</button>'
            if policy.copy_allowed(cls) else "")
    wrap = ('<button type="button" class="code-wrap" hidden aria-pressed="false" '
            'aria-label="Wrap long lines">Wrap</button>')
    numbered = " is-numbered" if lines > 1 else ""
    return (f'<div class="code-block code-{cls}">'
            f'<div class="code-head"><span class="code-dots" aria-hidden="true"></span>'
            f'<span class="code-lang">{html.escape(label)}</span>'
            f'<span class="code-class" title="{html.escape(policy.label(cls))}">{policy.short(cls)}</span>'
            f'<span class="code-actions">{wrap}{copy}</span></div>'
            f'<pre class="code{numbered}" tabindex="0"><code class="language-{lang}">{code}</code></pre>'
            f'</div>\n')


def _inline(text):
    """Escaped text with `code` spans; for catalogue fields shown inside cards."""
    out = []
    for i, part in enumerate(re.split(r"`([^`]+)`", str(text))):
        out.append(f"<code>{html.escape(part)}</code>" if i % 2 else html.escape(part))
    return "".join(out)


def command_card(tool, cmd, catalog):
    """A documented command: badges, purpose, terminal block, every flag explained, notes."""
    from .catalog import LEVEL_LABEL, STATUSES, explain_tokens
    cls = cmd.get("class", tool["class"])
    status = cmd.get("status", "needs-review")
    parts = [f'<div class="cmd-card" data-command="{html.escape(tool["id"])}/{html.escape(cmd["id"])}">',
             '<ul class="cmd-badges">',
             f'<li class="badge badge-level badge-level-{cmd["level"]}">{LEVEL_LABEL[cmd["level"]]}</li>',
             f'<li class="badge badge-status badge-status-{status}">{STATUSES[status]}</li>',
             '</ul>']
    def norm(x):
        return re.sub(r"[^a-z0-9]+", " ", x.lower()).strip()
    if cmd.get("purpose") and norm(cmd["purpose"]) != norm(cmd["title"]):
        parts.append(f'<p class="cmd-purpose">{_inline(cmd["purpose"])}</p>')
    parts.append(code_block(cmd["code"], cmd["lang"], cls))
    explained = explain_tokens(tool, cmd, catalog.placeholders)
    if explained:
        parts.append('<dl class="cmd-explain">')
        for token, role, meaning in explained:
            parts.append(f'<div class="cmd-explain-row"><dt><code class="cmd-token cmd-token-{role}">'
                         f'{html.escape(token)}</code></dt><dd>{_inline(meaning)}</dd></div>')
        parts.append('</dl>')
    notes = [("output", "Expected output"), ("when", "When to use it"), ("prerequisites", "Prerequisites"),
             ("mistakes", "Common mistakes"), ("scope", "Scope")]
    rows = []
    for key, label in notes:
        value = cmd.get(key)
        if not value:
            continue
        if isinstance(value, list):
            body = "<ul>" + "".join(f"<li>{_inline(v)}</li>" for v in value) + "</ul>"
        else:
            body = f"<p>{_inline(value)}</p>"
        rows.append(f'<div class="cmd-note cmd-note-{key}"><h4 class="cmd-note-title">{label}</h4>{body}</div>')
    if rows:
        parts.append('<div class="cmd-notes">' + "".join(rows) + "</div>")
    if cmd.get("docs"):
        parts.append(f'<p class="cmd-docs"><a class="external" href="{html.escape(cmd["docs"])}" '
                     f'rel="noopener noreferrer">Official documentation</a></p>')
    parts.append("</div>\n")
    return "".join(parts)


def _code_block(self, tokens, idx, options, env):
    line = tokens[idx].map[0] + 1 if tokens[idx].map else "?"
    raise BuildError(f"{env['src']}:{line}: indented code block; use a fenced block with a language id")


def _table_open(self, tokens, idx, options, env):
    label = "Table"
    for j in range(idx - 1, -1, -1):
        if tokens[j].type == "heading_open":
            label = inline_text(tokens[j + 1])
            break
    return (f'<div class="table-wrap" role="region" tabindex="0" aria-label="{html.escape(label)}">\n'
            + self.renderToken(tokens, idx, options, env))


def _table_close(self, tokens, idx, options, env):
    return self.renderToken(tokens, idx, options, env) + "</div>\n"


def _make_parser():
    md = MarkdownIt("commonmark", {"html": False}).enable("table")
    md.core.ruler.push("osr_callouts", _callouts)
    md.core.ruler.push("osr_headings", _headings)
    md.core.ruler.push("osr_links", _links)
    for name, fn in (("blockquote_open", _blockquote_open), ("blockquote_close", _blockquote_close),
                     ("heading_open", _heading_open), ("heading_close", _heading_close),
                     ("fence", _fence), ("code_block", _code_block),
                     ("table_open", _table_open), ("table_close", _table_close)):
        md.add_render_rule(name, fn)
    return md


_MD = _make_parser()


def _sections(tokens, page):
    """Split a page into search sections: the page top, then one per h2/h3."""
    sections = [{"id": "", "title": "", "parts": [page.description]}]
    skip_inline = False
    for tok in tokens:
        if tok.type == "heading_open":
            skip_inline = True
            if tok.tag in ("h2", "h3"):
                sections.append({"id": tok.attrGet("id"), "title": None, "parts": []})
            continue
        if tok.type == "inline":
            text = inline_text(tok)
            if skip_inline:
                skip_inline = False
                if sections[-1]["title"] is None:
                    sections[-1]["title"] = text
                else:  # h4+ heading text stays searchable inside its section
                    sections[-1]["parts"].append(text)
            elif text:
                sections[-1]["parts"].append(text)
        elif tok.type == "fence":
            sections[-1]["parts"].append(tok.content)
    for s in sections:
        s["text"] = re.sub(r"\s+", " ", " ".join(s.pop("parts"))).strip()
    return sections


def _check_structure(page):
    if page.type != "topic":
        return
    found = [h["text"] for h in page.headings if h["level"] == 2]
    if found != policy.TOPIC_SECTIONS:
        raise BuildError(f"{page.rel_src}: topic pages need exactly these level-2 sections, in order: "
                         f"{', '.join(policy.TOPIC_SECTIONS)}; found: {', '.join(found) or 'none'}")


def render(page, pages, tools):
    """Render page.body into page.html and fill headings, sections and ids."""
    env = {"page": page, "pages": pages, "tools": tools, "src": page.rel_src, "ids": set(),
           "headings": [], "review_count": 0, "anchor_checks": []}
    tokens = _MD.parse(page.body, env)
    page.html = _MD.renderer.render(tokens, _MD.options, env)
    page.headings = env["headings"]
    page.ids = {h["id"] for h in env["headings"]}
    page.review_count = env["review_count"]
    page.sections = _sections(tokens, page)
    _check_structure(page)
    return env["anchor_checks"]

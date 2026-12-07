"""Syntax highlighting for code blocks and command examples.

Shell languages (bash, cmd) go through a small command-line tokenizer written
for this site, because general-purpose lexers do not distinguish the parts a
command reference needs: the program being run, its flags, their values,
paths and documentation placeholders such as `<target>` (which the Bash lexer
reads as a redirection). PowerShell and the other languages use Pygments and
map its token types onto the same classes.

Every function here only wraps the source text in spans. `highlight` checks
that the visible text of its output is exactly the input, so the copied
command always matches the displayed one.

Classes (styled in code.css):
  t-cmd  program or cmdlet        t-flag  option or switch
  t-arg  argument value           t-ph    documentation placeholder (<like-this>)
  t-path file or directory path   t-str   quoted string
  t-com  comment                  t-var   variable
  t-kw   shell keyword            t-op    operator or redirection
  t-num  number                   t-pr    prompt
"""
import html
import re

from pygments.lexers import (BatchLexer, CLexer, CSharpLexer, IniLexer, JavaLexer, JavascriptLexer,
                             JsonLexer, PhpLexer, PowerShellLexer, PythonLexer, SqlLexer, TextLexer,
                             XmlLexer, YamlLexer)
from pygments.token import Comment, Keyword, Literal, Name, Number, Operator, Punctuation, String, Text

from .errors import BuildError

SHELL_KEYWORDS = {"if", "then", "else", "elif", "fi", "for", "in", "do", "done", "while", "until",
                  "case", "esac", "function", "select", "time"}
# Words after which the next word is still in command position.
PREFIX_COMMANDS = {"sudo", "env", "nohup", "exec", "timeout", "proxychains", "proxychains4", "torsocks",
                   "time", "nice", "xargs", "watch", "runas", "start", "call"}
OPERATORS = ["2>&1", "&>>", "&>", ">>", "2>", "1>", "||", "&&", "|&", ";;", "|", ";", "&", ">", "<", "(", ")", "{", "}"]
COMMAND_STARTERS = {"|", "||", "&&", ";", "&", "(", "{", "|&", "$(", "`", ";;"}
PLACEHOLDER = re.compile(r"<[A-Za-z0-9_][A-Za-z0-9_.:/|=,+@#*' -]*?>")


def _shell_tokens(src, dialect):
    """Yield (class, text) for a bash or cmd command line or script."""
    i, n = 0, len(src)
    command_pos = True
    loop_var = False  # the word after `for`/`select` names a variable
    expect_in = False
    while i < n:
        c = src[i]
        # Line continuation keeps command position unchanged.
        if c == "\\" and i + 1 < n and src[i + 1] == "\n" and dialect == "bash":
            yield "t-op", "\\\n"
            i += 2
            continue
        if c == "^" and i + 1 < n and src[i + 1] == "\n" and dialect == "cmd":
            yield "t-op", "^\n"
            i += 2
            continue
        if c == "\n":
            yield None, c
            i += 1
            command_pos = True
            continue
        if c in " \t\r":
            j = i
            while j < n and src[j] in " \t\r":
                j += 1
            yield None, src[i:j]
            i = j
            continue
        # Comments: '#' at the start of a word (bash), 'REM ' or '::' at line start (cmd).
        if dialect == "bash" and c == "#":
            j = src.find("\n", i)
            j = n if j < 0 else j
            yield "t-com", src[i:j]
            i = j
            continue
        if dialect == "cmd" and command_pos and (src.startswith("::", i) or re.match(r"(?i)rem(\s|$)", src[i:i + 4])):
            j = src.find("\n", i)
            j = n if j < 0 else j
            yield "t-com", src[i:j]
            i = j
            continue
        # Command substitution opens a new command.
        if dialect == "bash" and src.startswith("$(", i):
            yield "t-op", "$("
            i += 2
            command_pos = True
            continue
        if c == "`" and dialect == "bash":
            yield "t-op", c
            i += 1
            command_pos = True
            continue
        op = next((o for o in OPERATORS if src.startswith(o, i)), None)
        if op and not (op == "<" and PLACEHOLDER.match(src, i)) and not (op in "{}" and dialect == "cmd"):
            yield "t-op", op
            i += len(op)
            if op in COMMAND_STARTERS:
                command_pos = True
            continue
        # A word: runs until whitespace or an operator, keeping quoted parts whole.
        start = i
        parts = []  # (class or None, text)
        buf = ""
        while i < n:
            c = src[i]
            if c in " \t\r\n":
                break
            if c in "|;&()" and not (dialect == "cmd" and c in "()"):
                break
            if c == ">" or (c == "<" and not PLACEHOLDER.match(src, i)):
                break
            if dialect == "bash" and src.startswith("$(", i):
                break
            if c in "'\"" and (dialect == "bash" or c == '"'):
                j = i + 1
                while j < n and src[j] != c:
                    if c == '"' and src[j] == "\\" and dialect == "bash":
                        j += 1
                    j += 1
                j = min(j + 1, n)
                if buf:
                    parts.append((None, buf))
                    buf = ""
                parts.append(("t-str", src[i:j]))
                i = j
                continue
            if c == "<":
                m = PLACEHOLDER.match(src, i)
                if buf:
                    parts.append((None, buf))
                    buf = ""
                parts.append(("t-ph", m.group(0)))
                i = m.end()
                continue
            if dialect == "bash" and c == "$" and i + 1 < n and (src[i + 1].isalnum() or src[i + 1] in "_{"):
                m = re.match(r"\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*|\$[0-9]", src[i:])
                if m:
                    if buf:
                        parts.append((None, buf))
                        buf = ""
                    parts.append(("t-var", m.group(0)))
                    i += m.end()
                    continue
            if dialect == "cmd" and c == "%":
                m = re.match(r"%[A-Za-z_][A-Za-z0-9_]*%|%%?[A-Za-z~][A-Za-z0-9]*", src[i:])
                if m:
                    if buf:
                        parts.append((None, buf))
                        buf = ""
                    parts.append(("t-var", m.group(0)))
                    i += m.end()
                    continue
            if c == "\\" and dialect == "bash" and i + 1 < n and src[i + 1] != "\n":
                buf += src[i:i + 2]
                i += 2
                continue
            buf += c
            i += 1
        if buf:
            parts.append((None, buf))
        if not parts:
            # A lone character that is neither word nor operator (should not happen); emit it.
            yield None, src[start]
            i = start + 1
            continue
        word = "".join(t for _, t in parts)
        plain = len(parts) == 1 and parts[0][0] is None
        if loop_var and plain:
            yield "t-var", word
            loop_var = False
            expect_in = True
            continue
        if expect_in and plain and word == "in":
            yield "t-kw", word
            expect_in = False
            continue
        expect_in = False
        if plain and dialect == "bash" and command_pos and word in SHELL_KEYWORDS:
            yield "t-kw", word
            loop_var = word in {"for", "select"}
            command_pos = word not in {"in", "for", "select", "case"}
            continue
        if command_pos and plain and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", word):
            yield "t-var", word  # VAR=value before a command
            continue
        if command_pos:
            for cls, text in parts:
                yield (cls or "t-cmd"), text
            base = word.rsplit("/", 1)[-1].rsplit("\\", 1)[-1].lower()
            command_pos = base in PREFIX_COMMANDS
            continue
        cls = _word_class(word, dialect) if plain else None
        if cls:
            yield cls, word
            continue
        # Mixed word (contains quotes, placeholders or variables): classify the plain pieces.
        for i_part, (pcls, text) in enumerate(parts):
            if pcls:
                yield pcls, text
            else:
                lead = i_part == 0
                yield (_word_class(text, dialect) if lead else _piece_class(text)), text
    return


def _word_class(word, dialect):
    if re.match(r"^--?[A-Za-z0-9?]", word) or word == "-":
        if "=" in word and word.startswith("--"):
            return "t-flag"
        return "t-flag"
    if dialect == "cmd" and re.match(r"^/[A-Za-z?][A-Za-z0-9:=_-]*$", word):
        return "t-flag"
    if re.match(r"^[+-]?\d+(\.\d+)?$", word):
        return "t-num"
    return _piece_class(word)


def _piece_class(text):
    if "/" in text or "\\" in text or text.startswith(("~", "./", "../")):
        return "t-path"
    return "t-arg"


_PYG_LEXERS = {
    "powershell": PowerShellLexer, "python": PythonLexer, "php": PhpLexer, "javascript": JavascriptLexer,
    "java": JavaLexer, "xml": XmlLexer, "json": JsonLexer, "yaml": YamlLexer, "ini": IniLexer, "sql": SqlLexer,
    "c": CLexer, "csharp": CSharpLexer, "text": TextLexer, "batch": BatchLexer,
}


def _pyg_class(ttype, text, lang):
    if ttype in Comment:
        return "t-com"
    if ttype in String or ttype in Literal.String:
        return "t-str"
    if ttype in Number:
        return "t-num"
    if ttype in Keyword:
        return "t-kw"
    if ttype in Name.Variable or ttype in Name.Variable.Global:
        return "t-var"
    if ttype in Name.Builtin or ttype in Name.Function or ttype in Name.Class:
        return "t-cmd"
    if ttype in Name.Attribute or ttype in Name.Tag:
        return "t-flag" if lang != "xml" else "t-kw"
    if ttype in Operator or ttype in Punctuation:
        return "t-op"
    if lang == "powershell" and ttype in Name and re.match(r"^-[A-Za-z]", text):
        return "t-flag"
    if lang == "powershell" and ttype in Name and re.match(r"^[A-Za-z]+-[A-Za-z]+$", text):
        return "t-cmd"
    return None


def _pygments_tokens(src, lang, lexer_cls=None):
    lexer = (lexer_cls or _PYG_LEXERS.get(lang, TextLexer))(stripnl=False, ensurenl=False)
    for ttype, text in lexer.get_tokens(src):
        if not text:
            continue
        cls = None if ttype in Text and not text.strip() else _pyg_class(ttype, text, lang)
        if lang == "powershell" and cls is None and ttype in Text and PLACEHOLDER.fullmatch(text.strip() or "x"):
            cls = "t-ph"
        yield cls, text


def tokens(src, lang, lexer_cls=None):
    if lang in ("bash", "sh", "shell", "console"):
        return list(_shell_tokens(src, "bash"))
    if lang == "cmd":
        return list(_shell_tokens(src, "cmd"))
    return list(_pygments_tokens(src, lang, lexer_cls))


def highlight(src, lang, lexer_cls=None):
    """HTML for `src`: one span.cl per line, token spans inside lines."""
    toks = tokens(src, lang, lexer_cls)
    if "".join(t for _, t in toks) != src:
        raise BuildError(f"highlighter lost or changed characters in a {lang} block: {src[:60]!r}")
    lines, cur = [], []
    for cls, text in toks:
        pieces = text.split("\n")
        for k, piece in enumerate(pieces):
            if k:
                lines.append(cur)
                cur = []
            if piece:
                esc = html.escape(piece, quote=False)
                cur.append(f'<span class="{cls}">{esc}</span>' if cls else esc)
    lines.append(cur)
    if len(lines) > 1 and not lines[-1]:
        lines.pop()  # trailing newline
    return "\n".join(f'<span class="cl">{"".join(parts)}</span>' for parts in lines)


def visible_text(html_out):
    """The text a reader sees (and copies) from `highlight` output."""
    return html.unescape(re.sub(r"<[^>]+>", "", html_out))

"""WCAG 2.x contrast of the theme's colour tokens.

Reads the custom properties in theme/assets/css/tokens.css and checks every
text/background pair the stylesheets use. Translucent backgrounds (callouts,
the current nav link, search highlights) are composited over the surface they
sit on before measuring. Thresholds: 4.5:1 for text (WCAG 1.4.3, level AA),
3:1 for the focus ring and text-field outlines (WCAG 1.4.11).
"""
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKENS = os.path.join(ROOT, "theme", "assets", "css", "tokens.css")

TEXT = 4.5
NON_TEXT = 3.0


def load_tokens():
    with open(TOKENS, encoding="utf-8") as f:
        css = f.read()
    start = css.index(":root {")
    block = css[start:css.index("}", start)]
    return dict(re.findall(r"--([a-z0-9-]+):\s*([^;]+);", block))


def parse_colour(value):
    value = value.strip()
    match = re.fullmatch(r"#([0-9a-fA-F]{6})", value)
    if match:
        hexa = match.group(1)
        return tuple(int(hexa[i:i + 2], 16) for i in (0, 2, 4)) + (1.0,)
    match = re.fullmatch(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)", value)
    if match:
        return tuple(int(x) for x in match.groups()[:3]) + (float(match.group(4)),)
    raise ValueError(f"not a colour: {value!r}")


def composite(fg, bg):
    alpha = fg[3]
    return tuple(fg[i] * alpha + bg[i] * (1 - alpha) for i in range(3)) + (1.0,)


def luminance(colour):
    def channel(x):
        x /= 255
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(x) for x in colour[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class Contrast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = load_tokens()
        cls.c = {name: parse_colour(value) for name, value in raw.items()
                 if name.startswith(("color-", "syntax-"))}

    def check(self, pairs, minimum):
        failures = []
        for fg_name, bg_name, fg, bg in pairs:
            ratio = contrast(fg, bg)
            if ratio < minimum:
                failures.append(f"{fg_name} on {bg_name}: {ratio:.2f} (needs {minimum})")
        self.assertFalse(failures, "\n" + "\n".join(failures))

    def solid(self, name):
        colour = self.c[name]
        self.assertEqual(colour[3], 1.0, f"--{name} must be opaque")
        return colour

    def test_text_on_every_surface(self):
        surfaces = ["color-bg", "color-surface", "color-surface-2", "color-surface-3", "color-code-bg"]
        texts = ["color-text", "color-heading", "color-text-muted", "color-text-subtle",
                 "color-accent", "color-accent-strong", "color-warning"]
        self.check([(t, s, self.solid(t), self.solid(s)) for t in texts for s in surfaces], TEXT)

    def test_callout_titles_and_body_text(self):
        pairs = []
        for kind in ["note", "tip", "important", "warning", "caution"]:
            bg = composite(self.c[f"color-{kind}-bg"], self.solid("color-bg"))
            pairs.append((f"color-{kind}", f"color-{kind}-bg over color-bg", self.solid(f"color-{kind}"), bg))
            pairs.append(("color-text", f"color-{kind}-bg over color-bg", self.solid("color-text"), bg))
        self.check(pairs, TEXT)

    def test_current_nav_link(self):
        bg = composite(self.c["color-accent-bg"], self.solid("color-bg"))
        self.check([("color-accent-strong", "color-accent-bg over color-bg",
                     self.solid("color-accent-strong"), bg)], TEXT)

    def test_search_highlight(self):
        pairs = []
        for surface in ["color-surface", "color-surface-3"]:
            bg = composite(self.c["color-mark-bg"], self.solid(surface))
            pairs.append(("color-heading", f"color-mark-bg over {surface}", self.solid("color-heading"), bg))
        self.check(pairs, TEXT)

    def test_syntax_colours(self):
        bg = self.solid("color-code-bg")
        self.check([(name, "color-code-bg", self.solid(name), bg)
                    for name in self.c if name.startswith("syntax-")], TEXT)

    def test_focus_ring_and_text_field_outline(self):
        pairs = []
        for fg in ["color-focus", "color-input-border"]:
            for bg in ["color-bg", "color-surface"]:
                pairs.append((fg, bg, self.solid(fg), self.solid(bg)))
        self.check(pairs, NON_TEXT)


if __name__ == "__main__":
    unittest.main()

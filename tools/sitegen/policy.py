"""Content policy enforced by the build (see content/content-policy.md).

Every page carries one of six classes. A page's class is the most sensitive
class of anything it documents. Code blocks inherit the page's class or name
their own with `class=<key>` in the fence info string; only the first four
classes may hold code, and only the first three get a copy button.
"""

# key -> (number, label, short badge label, sensitivity, code allowed, copy allowed)
CLASSES = {
    "administration": (1, "General system administration", "Administration", 0, True, True),
    "defensive": (2, "Defensive security", "Defensive", 0, True, True),
    "assessment": (3, "Read-only security assessment", "Read-only assessment", 0, True, True),
    "lab-concept": (4, "Authorized lab concept", "Lab concept", 1, True, False),
    "research": (6, "Historical or research reference", "Research reference", 2, False, False),
    "sensitive": (5, "Sensitive dual-use technique", "Sensitive dual-use", 3, False, False),
}

# Topic pages use these level-2 sections, in this order. "References" and
# "Related topics" are rendered from front matter after them.
TOPIC_SECTIONS = [
    "Overview",
    "Purpose",
    "Technical explanation",
    "Relevant tools",
    "Safe technical references",
    "Important parameters",
    "Common mistakes",
    "Detection opportunities",
    "Mitigation",
]

PAGE_TYPES = {"topic", "overview", "guide"}


def number(key):
    return CLASSES[key][0]


def label(key):
    return CLASSES[key][1]


def short(key):
    return CLASSES[key][2]


def sensitivity(key):
    return CLASSES[key][3]


def code_allowed(key):
    return CLASSES[key][4]


def copy_allowed(key):
    return CLASSES[key][5]


def most_sensitive(keys):
    return max(keys, key=sensitivity) if keys else None

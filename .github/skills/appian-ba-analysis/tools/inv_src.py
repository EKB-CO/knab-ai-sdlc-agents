"""Shared source-text helpers for inv_brief.py and inv_detect.py (standard library, no application names).

Source roots: a dict {'capture': <MCP capture dir>, 'export': <dir that holds content/, processModel/ ...>}. Either may be missing.
Positions are preserved when comments and strings are blanked, so offsets in the cleaned text are offsets in the original text.
"""
import os, re, html


def blank(m):
    return re.sub(r'[^\n]', ' ', m.group(0))


def strip_comments(t):
    return re.sub(r'/\*.*?\*/', blank, t, flags=re.S)


def strip_strings(t):
    t = re.sub(r'"(?:[^"]|"")*"', blank, t)
    return re.sub(r"'[^'\n]*'", blank, t)


def load_sail(obj, roots):
    """SAIL / expression text of a rule object, or '' when the source is not available."""
    ex = obj.get('extra') or {}
    cap = roots.get('capture')
    if ex.get('expressionFile') and cap:
        p = os.path.join(cap, ex['expressionFile'].replace('/', os.sep))
        if os.path.exists(p):
            return open(p, encoding='utf-8', errors='replace').read()
    exp = roots.get('export')
    if exp and obj.get('file') and obj['file'].lower().endswith('.xml'):
        p = os.path.join(exp, obj['file'].replace('/', os.sep))
        if os.path.exists(p):
            t = open(p, encoding='utf-8', errors='replace').read()
            m = re.search(r'<definition>(.*?)</definition>', t, flags=re.S)
            if m:
                return html.unescape(m.group(1))
    return ''


def matching_paren(s, i):
    """index of the ')' that closes the '(' at s[i] in already cleaned text, or -1"""
    d = 0
    for j in range(i, len(s)):
        if s[j] == '(':
            d += 1
        elif s[j] == ')':
            d -= 1
            if d == 0:
                return j
    return -1


def first_arg(s, i):
    """text of the first argument of the call whose '(' is at s[i]"""
    e = matching_paren(s, i)
    if e < 0:
        return ''
    d = 0
    for j in range(i + 1, e):
        c = s[j]
        if c in '({[':
            d += 1
        elif c in ')}]':
            d -= 1
        elif c == ',' and d == 0:
            return s[i + 1:j]
    return s[i + 1:e]


def squash(s, n=200):
    return re.sub(r'\s+', ' ', s or '').strip()[:n]


def line_of(text, pos):
    return text.count('\n', 0, pos) + 1

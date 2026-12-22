"""Colours the Shakespearean examples in README.md.

GitHub only colours modern SQL, and does not let a README choose its own colours. This script therefore draws every
example with old words in it as an SVG, for GitHub's light and dark theme, and puts the text below it to copy.
The text in README.md is the source: edit it there, then run this script again. It needs nothing but Python.
"""

import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
IMAGES = ROOT / "docs" / "examples"
# GitHub's own colours
THEMES = {
    "light": dict(back="#f6f8fa", text="#1f2328", keyword="#cf222e", function="#0550ae", number="#0550ae",
                  string="#0a3069", comment="#59636e"),
    "dark": dict(back="#151b23", text="#f0f6fc", keyword="#ff7b72", function="#79c0ff", number="#79c0ff",
                 string="#a5d6ff", comment="#9198a1"),
}
# Modern words used next to the old ones
MODERN = """select from where and or not as by on in is null true false group order having limit offset asc desc distinct
insert into values update set delete create table view alter drop join left right full inner outer cross using union all
exists case when then else end between like with recursive over partition begin commit rollback date interval""".split()
FUNCTION_PHRASES = {"count ( * )", "count", "sum", "avg", "min", "max"}
SIZE, CHAR, LINE, PAD = 13, 7.8, 20, 16


def load(name):
    for line in (ROOT / "src" / "translations" / f"{name}.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            target, spellings = line.split("\t")
            for spelling in spellings.split("|"):
                yield " ".join(spelling.lower().split()), target


OLD = {}
for spelling, _ in [*load("keywords"), *load("types")]:
    OLD[spelling] = "keyword"
for spelling, target in load("phrases"):
    OLD[spelling] = "comment" if target == "(none)" else "function" if target in FUNCTION_PHRASES else "keyword"
WORDS = {**dict.fromkeys(MODERN, "keyword"), **OLD}
# the longest phrase wins, as in the dialect itself
PHRASE = "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in sorted(WORDS, key=len, reverse=True))
TOKEN = re.compile(rf"""(?P<comment>--[^\n]*)|(?P<string>'(?:[^']|'')*')|(?P<quoted>"[^"]*")
    |(?P<number>\b\d+(?:\.\d+)?\b)|(?P<phrase>\b(?:{PHRASE})\b)|(?P<name>\w+)|(?P<operator>[<>=+*/-]+)|\s+|.""",
                   re.IGNORECASE | re.VERBOSE)


def tokens(sql):
    """Yields (text, colour)"""
    position, named = 0, False
    while position < len(sql):
        match = TOKEN.match(sql, position)
        kind, text = match.lastgroup, match[0]
        if named and kind == "phrase":
            # after HIGHT a word is a name, also when it is a keyword elsewhere
            text, kind = re.match(r"\w+", text)[0], None
        elif kind == "phrase":
            kind = WORDS[" ".join(text.lower().split())]
        elif kind == "name":
            kind = "function" if sql.startswith("(", match.end()) and is_call(sql, match) else None
        elif kind == "operator":
            kind = "keyword"
        elif kind == "quoted":
            kind = None
        if not text.isspace():
            named = text.lower() == "hight"
        position += len(text)
        yield text, kind or "text"


def is_call(sql, match):
    return re.search(r"[\w)]\s*$", sql[:match.start()]) is None or not re.search(
        r"\b(named|unto|into|table)\s+$", sql[:match.start()], re.IGNORECASE)


def coloured_lines(code):
    """Splits the code into lines of (column, text, colour). What DuckDB answers, as in the mistakes, stays plain."""
    pieces = []
    for part in re.split(r"(?m)(^[^\n]*Error:[^\n]*(?:\n[^\n]+)*)", code):
        pieces += [(part, "text")] if re.match(r"[^\n]*Error:", part) else tokens(part)
    lines, column = [[]], 0
    for text, colour in pieces:
        for i, piece in enumerate(text.split("\n")):
            if i:
                lines.append([])
                column = 0
            if piece.strip():
                indent = len(piece) - len(piece.lstrip())
                lines[-1].append((column + indent, piece.strip(), colour))
            column += len(piece)
    return lines


def svg(code, columns, theme):
    colours = THEMES[theme]
    lines = coloured_lines(code)
    width, height = round(columns * CHAR + 2 * PAD), len(lines) * LINE + 2 * PAD
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
           f'<rect width="{width}" height="{height}" rx="6" fill="{colours["back"]}"/>',
           f'<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,Liberation Mono,monospace" font-size="{SIZE}">']
    for row, line in enumerate(lines):
        for column, text, colour in line:
            # a fixed length, so that the columns line up in any font
            out.append(f'<text x="{PAD + column * CHAR:.1f}" y="{PAD + row * LINE + 14}" fill="{colours[colour]}" '
                       f'textLength="{len(text) * CHAR:.1f}">{escape(text)}</text>')
    return "\n".join([*out, "</g>", "</svg>", ""])


WRAPPER = re.compile(r"<picture>\n(?:  <[^\n]*\n)+</picture>\n\n<details>\n<summary>Copy as text</summary>\n\n"
                     r"(```.*?\n```)\n\n</details>", re.DOTALL)
BLOCK = re.compile(r"^```(?:sql)?\n(.*?)\n```$", re.DOTALL | re.MULTILINE)
ANY_BLOCK = re.compile(r"^```[^\n]*\n.*?\n```$", re.DOTALL | re.MULTILINE)
OLD_WORD = re.compile(r"\b(prithee|exeunt)\b", re.IGNORECASE)


def main():
    readme = WRAPPER.sub(r"\1", README.read_text(encoding="utf-8"))
    examples = []
    for block in ANY_BLOCK.finditer(readme):
        code = BLOCK.fullmatch(block[0])
        if code and OLD_WORD.search(code[1]):
            examples.append((block, code[1]))
    # all equally wide, so that GitHub shows them all at the same size
    columns = max(len(line) for _, code in examples for line in code.split("\n"))
    IMAGES.mkdir(parents=True, exist_ok=True)
    for old in IMAGES.glob("*.svg"):
        old.unlink()
    result, position, used = [], 0, set()
    for block, code in examples:
        titles = re.findall(r"^\*\*(.+?)\*\*|^#+ (.+)$", readme[:block.start()], re.MULTILINE)
        title = "".join(titles[-1]).replace("`", "").strip()
        title = re.sub(r"[^\x00-\x7f]+", "", title).strip()
        slug = re.sub(r"[^a-z0-9]+", "-", title.split(":")[0].lower()).strip("-")
        if slug in used:
            raise SystemExit(f"Two examples are called {title!r}")
        used.add(slug)
        for theme in THEMES:
            (IMAGES / f"{slug}-{theme}.svg").write_text(svg(code, columns, theme), encoding="utf-8", newline="\n")
        path = f"docs/examples/{slug}"
        result += [readme[position:block.start()],
                   f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="{path}-dark.svg">\n'
                   f'  <img alt="Example: {escape(title)}" src="{path}-light.svg">\n</picture>\n\n'
                   f"<details>\n<summary>Copy as text</summary>\n\n{block[0]}\n\n</details>"]
        position = block.end()
    README.write_text("".join(result) + readme[position:], encoding="utf-8", newline="\n")
    print(f"Coloured {len(examples)} examples")


if __name__ == "__main__":
    main()

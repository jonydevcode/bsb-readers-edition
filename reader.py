"""Build a reflowable reader edition from the two local BSB exports."""

import re
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from hashlib import sha256
from html import escape
from itertools import accumulate, groupby, islice
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from lxml import etree as ET

SOURCE = Path("bible-bsb")


def chapters():
    books = defaultdict(lambda: defaultdict(list))
    with (SOURCE / "bsb.txt").open(encoding="utf-8-sig") as source:
        for row in islice(source, 3, None):
            ref, text = row.rstrip("\r\n").split("\t")
            book, chapter, verse = re.fullmatch(r"(.+) (\d+):(\d+)", ref).groups()
            verses = books[book][int(chapter)]
            assert int(verse) == len(verses) + 1
            verses.append(text.split())
    assert len(books) == 66 and sum(map(len, books.values())) == 1189
    return books


@dataclass
class Line:
    text: str
    gap: bool
    label: str = ""
    start: int = 0
    style: str = ""


def layout(root, book, chapter):
    ET.strip_elements(root, "{*}a", with_tail=False)
    lines = []
    gap = False
    label = ""
    for p in root.iter("{*}p"):
        if p.get("class") == "hdg":
            gap = True
        if p.get("class") != "calibre3":
            continue
        refs = p.findall('.//{*}span[@class="reftext"]')
        title = book == "Psalm" and refs and not "".join(refs[0].itertext())
        for number in refs:
            number.clear(keep_tail=True)
        text = " ".join("".join(p.itertext()).split())
        if not text or re.fullmatch(r"BOOK [IV]+|Psalms [0-9–]+", text):
            continue
        if re.fullmatch(r"Saying \d+", text) or (
            book == "Genesis"
            and not refs
            and re.fullmatch(r"The (\w+ Day|\w+ites|Children of \w+)", text)
        ):
            gap = True
            continue
        if (
            book == "Song of Solomon"
            and text in ("The Bride", "The Bridegroom", "The Friends")
            or book == "Psalm"
            and chapter == 119
            and re.fullmatch("[A-Z]+( and SHIN)?", text)
        ):
            label = text
            continue
        lines.append(Line(text, gap, label, style="title" if title else ""))
        gap = False
        label = ""
    return lines


def tokens(text):
    return [m.group().casefold() for m in re.finditer(r"\w+", text)]


def align(lines, verses):
    # Project older paragraph boundaries onto the current text. Count words
    # independently of punctuation, including words joined by an em dash.
    text = " ".join(w for verse in verses for w in verse)
    starts = [m.start() for m in re.finditer(r"\w+", text)]
    verse_starts = list(
        accumulate((len(tokens(" ".join(v))) for v in verses), initial=0)
    )
    old = [tokens(line.text) for line in lines]
    new = tokens(text)
    matcher = SequenceMatcher(
        None, [word for row in old for word in row], new, autojunk=False
    )
    offsets = {
        a + j: b + j
        for a, b, size in matcher.get_matching_blocks()
        for j in range(size)
    }
    assert len(offsets) >= 0.95 * len(new)
    cuts = []
    indices = []
    for i, count in enumerate(accumulate(map(len, old[:-1]), initial=0)):
        j = next(k for k in range(count, count + len(old[i])) if k in offsets)
        index = offsets[j] - (j - count) if i else 0
        indices.append(index)
        cut = starts[index]
        while cut and not text[cut - 1].isspace() and text[cut - 1] != "—":
            cut -= 1
        cuts.append(cut)
    for i, line in enumerate(lines):
        line.start = bisect_right(verse_starts, indices[i]) - 1
        line.text = text[cuts[i] : cuts[i + 1] if i + 1 < len(lines) else None].strip()
        assert line.text and (i == 0 or cuts[i] > cuts[i - 1])
    assert re.sub(r"\s", "", "".join(line.text for line in lines)) == re.sub(
        r"\s", "", text
    )


def read():
    with ZipFile(SOURCE / "bsb.epub") as archive:
        pages = {
            int(m[1]): path
            for path in archive.namelist()
            if (m := re.search(r"/Text/(\d+)(?:_u1)?\.htm$", path))
        }
        page = 0
        for book, chapters_by_number in chapters().items():
            for chapter, verses in chapters_by_number.items():
                page += 1
                root = ET.fromstring(archive.read(pages[page]))
                heading = root.find('.//{*}p[@class="hdg"]')
                lines = layout(root, book, chapter)
                try:
                    align(lines, verses)
                except Exception:
                    print(book, chapter)
                    raise
                yield book, chapter, heading.text if heading is not None else "", lines


PSALTER = {
    1: "Book One",
    42: "Book Two",
    73: "Book Three",
    90: "Book Four",
    107: "Book Five",
}
TITLE = "The Holy Bible · Berean Standard Bible · Reader’s Edition"


def typeset(text):
    text = re.sub(r"\b(LORD|GOD)\b", r'<span class="name">\1</span>', escape(text))
    return re.sub(r"\bSelah\b", "<i>Selah</i>", text)


def paragraphs(book, chapter, lines):
    # Multiple source blocks within a verse signal parallel lines, quoted
    # passages or lists. Reset the inset at the beginning of each new group.
    for _, group in groupby(lines, lambda line: line.start):
        block = list(group)
        poetry = (
            book in ("Psalm", "Proverbs", "Lamentations", "Song of Solomon")
            or book == "Job"
            and 3 <= chapter <= 41
            or len(block) > 1
        )
        depth = 0
        for line in block:
            if line.label:
                yield f"<h4>{escape(line.label)}</h4>"
                depth = 0
            style = line.style
            if not style and poetry:
                style = "line" if depth % 2 == 0 else "line inset"
                depth += 1
            if line.text == "Selah":
                style = "pause"
            if line.gap and not line.label:
                style += " break"
            yield f'<p class="{style.strip() or "prose"}">{typeset(line.text)}</p>'


def document(title, body, kind):
    return f'''<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"
 xml:lang="en" lang="en"><head><title>{escape(title)}</title>
<link rel="stylesheet" type="text/css" href="reader.css"/></head>
<body epub:type="{kind}">{body}</body></html>'''


def contents(entries):
    items = []
    for name, href, children in entries:
        label = (
            f'<a href="{href}">{escape(name)}</a>' if href else f"<span>{name}</span>"
        )
        items.append(f"<li>{label}{contents(children) if children else ''}</li>")
    return "<ol>" + "".join(items) + "</ol>"


def edition():
    files = {
        "reader.css": Path("reader.css").read_text(),
        "cover.svg": Path("cover.svg").read_text(),
    }
    files["cover.xhtml"] = document(
        TITLE,
        '<div class="cover"><img src="cover.svg" alt="The Holy Bible · Berean Standard Bible · Reader’s Edition"/></div>',
        "cover",
    )
    files["title.xhtml"] = document(
        TITLE,
        """<div class="front"><p>Berean Standard Bible</p>
<h1>The Holy Bible</h1><hr/><p><i>Reader’s Edition</i></p><p class="contents"><a href="nav.xhtml">Contents</a></p></div>""",
        "titlepage",
    )
    toc = []
    for i, (book, chapters_in_book) in enumerate(
        groupby(read(), lambda row: row[0]), 1
    ):
        if i in (1, 40):
            testament = "Old Testament" if i == 1 else "New Testament"
            toc.append((testament, "", []))
        name = "Psalms" if book == "Psalm" else book
        path = f"book{i}.xhtml"
        children = []
        toc[-1][2].append((name, path, children))
        body = [f"<h1>{name}</h1>"]
        for _, chapter, heading, lines in chapters_in_book:
            if book == "Psalm":
                if chapter in PSALTER:
                    part = PSALTER[chapter]
                    anchor = f"part{chapter}"
                    children.append((part, f"{path}#{anchor}", []))
                    body.append(f'<h2 id="{anchor}">{part}</h2>')
                children[-1][2].append((heading, f"{path}#song{chapter}", []))
                body.append(f'<h3 id="song{chapter}">{typeset(heading)}</h3>')
            body.extend(paragraphs(book, chapter, lines))
        files[path] = document(name, "\n".join(body), "chapter")
    credits = " ".join(
        (SOURCE / "bsb.txt").read_text(encoding="utf-8-sig").splitlines()[0].split()
    )
    files["end.xhtml"] = document(
        "About this edition",
        f"""<h1>About this edition</h1>
<p>{escape(credits)}</p><p>The Berean Standard Bible text is in the public domain.</p>
<p>This edition follows the paragraphs and poetic lines of the Berean Standard Bible.
The titles of the psalms, the acrostic headings and the speakers in the Song of Solomon are reading aids.</p>""",
        "colophon",
    )
    toc.append(("About this edition", "end.xhtml", []))
    files["nav.xhtml"] = document(
        "Contents",
        '<nav epub:type="toc"><h1>Contents</h1>' + contents(toc) + "</nav>",
        "frontmatter",
    )
    return files


def package(files):
    manifest, spine = [], []
    digest = sha256()
    for i, (path, content) in enumerate(files.items()):
        digest.update(content.encode())
        media = {
            "css": "text/css",
            "svg": "image/svg+xml",
            "xhtml": "application/xhtml+xml",
        }[path.split(".")[-1]]
        props = {
            "nav.xhtml": ' properties="nav"',
            "cover.svg": ' properties="cover-image"',
        }.get(path, "")
        manifest.append(f'<item id="i{i}" href="{path}" media-type="{media}"{props}/>')
        if path.endswith(".xhtml"):
            linear = ' linear="no"' if path == "nav.xhtml" else ""
            spine.append(f'<itemref idref="i{i}"{linear}/>')
    return f"""<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid" xml:lang="en">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="uid">urn:sha256:{digest.hexdigest()}</dc:identifier>
<dc:title>{TITLE}</dc:title><dc:language>en</dc:language>
<dc:contributor>Berean Bible Translation Committee</dc:contributor>
<meta property="dcterms:modified">2026-12-20T00:00:00Z</meta></metadata>
<manifest>{"".join(manifest)}</manifest><spine>{"".join(spine)}</spine></package>"""


def build():
    files = edition()
    files["package.opf"] = package(files)
    with ZipFile("BSB-Reader.epub", "w") as out:
        out.writestr(ZipInfo("mimetype"), "application/epub+zip")
        out.writestr(
            ZipInfo("META-INF/container.xml"),
            """<container version="1.0"
 xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles>
<rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>
</rootfiles></container>""",
        )
        for path, content in files.items():
            out.writestr(ZipInfo("EPUB/" + path), content, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    build()

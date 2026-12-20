"""Verify the text in the packaged EPUB against the independent plain text."""

import re
from pathlib import Path
from zipfile import ZipFile

from lxml import etree as ET


def normalize(text):
    # A poetic line may break immediately after a dash.
    return re.sub(r"—\s+", "—", " ".join(text.split()))


def verify():
    books = {}
    with Path("bible-bsb/bsb.txt").open(encoding="utf-8-sig") as source:
        for row in source:
            if re.match(r".+ \d+:\d+\t", row):
                ref, text = row.split("\t")
                books.setdefault(ref.rsplit(" ", 1)[0], []).append(text)
    assert len(books) == 66 and sum(map(len, books.values())) == 31102
    with ZipFile("BSB-Reader.epub") as archive:
        assert archive.testzip() is None
        assert not any(
            p.endswith((".otf", ".ttf", ".woff", ".woff2")) for p in archive.namelist()
        )
        for i, (book, verses) in enumerate(books.items(), 1):
            root = ET.fromstring(archive.read(f"EPUB/book{i}.xhtml"))
            paragraphs = root.findall(".//{*}p")
            actual = " ".join("".join(p.itertext()) for p in paragraphs)
            assert normalize(actual) == normalize(" ".join(verses)), book
            assert not re.search(r"\d+:\d+", "".join(root.itertext())), book
            assert not root.findall(".//{*}a"), book
            if book == "Psalm":
                assert len(root.findall(".//{*}h3")) == 150
                assert len(root.findall(".//{*}h4")) == 22
                assert sum("title" in p.get("class").split() for p in paragraphs) > 100
            if book == "Song of Solomon":
                assert len(root.findall(".//{*}h4")) > 30
    print("All 66 books match the BSB source. Reading structure verified.")


if __name__ == "__main__":
    verify()

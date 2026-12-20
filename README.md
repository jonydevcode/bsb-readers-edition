# Berean Standard Bible · Reader’s Edition

## Introduction

This project grew out of an interest in reading whole books of the Bible on an
e-reader. It takes inspiration from *Bibliotheca* and reader’s editions of
other translations, including the *ESV Reader’s Bible*. These editions leave
out chapter and verse numbers so you can follow a story or read a letter
without stopping at each division.

The *Berean Reader’s Bible* takes a similar approach. The
[Berean Bible downloads page](https://berean.bible/downloads.htm) offers it
in PDF, Word, Excel and plain text. The only EPUB listed for the Berean
Standard Bible (BSB) is the standard edition. This project uses the BSB text
to create an independent reader’s edition in EPUB format.

## How the book is laid out

Each of the 66 books of the Bible forms a single chapter in the EPUB. The
table of contents lets you go directly to a book or find an individual psalm
by its descriptive title. The reading text leaves out footnotes and
cross-references. In most books, a little extra space between paragraphs
marks the places where the standard edition has section headings.

Psalms keeps its traditional five divisions and the short inscriptions that
introduce many of the psalms. Psalm 119 also keeps the Hebrew letter names
that introduce each stanza. In the Song of Solomon, headings identify who
is speaking.

The source gives the line breaks for poetry but leaves the indentation
unspecified. The generator indents alternate lines within groups of parallel
lines. When a line is too long for the screen, its continuation is indented
so you can see where the next line of poetry begins.

The EPUB uses the default serif typeface on your device and has no embedded
fonts. The text flows to fit your screen and adjusts when you change the
font or text size.

## Building and checking the EPUB

From the project directory, run `nix develop` to open a shell with Python,
the required libraries and EPUBCheck. Then run the build and both checks
in that shell.

```sh
nix develop
python reader.py
python verify.py
epubcheck BSB-Reader.epub
```

The build creates `BSB-Reader.epub` in the project directory. Running it
again replaces the existing copy, so keep a separate copy if your reading
app saves bookmarks or notes in the EPUB.

The generator takes the wording from [bsb.txt](bible-bsb/bsb.txt). It matches
sequences of words in [bsb.epub](bible-bsb/bsb.epub) to the plain text to
locate paragraph and line breaks. It relies on the way this particular BSB
export organizes its chapter files and marks up the text. Both files are
included in the repository. You don’t need any other translations to build
the EPUB.

The text file contains 16 empty verse entries. The generator skips them
without adding placeholders.

The verification script compares the reading text of each book in the
finished EPUB with the plain text source. It excludes editorial headings
and allows for differences in spacing and line breaks. EPUBCheck checks
the structure of the EPUB, its markup and its internal links.

## License and source credits

The [MIT License](LICENSE) covers the original code, documentation,
stylesheet and cover design for this project.

The Berean Bible Translation Committee produced the
[Berean Standard Bible](https://bereanbible.com/) in cooperation with Bible
Hub, Discovery Bible, unfoldingWord, Bible Aquifer and OpenBible.com.
The publisher has [dedicated the Bible text to the public domain](https://bereanbible.com/bsb.pdf#page=2).
The Scripture text in this edition remains in the public domain.

The two BSB source files are outside the scope of the project’s MIT license.
The plain text file includes the public domain notice. The source EPUB
retains its original metadata, including “Copyright 2014 Biblos.com”.

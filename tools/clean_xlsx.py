"""Remove personal metadata from an .xlsx and check its content for sensitive words.

Usage: python3 -I tools/clean_xlsx.py input.xlsx output.xlsx [word_to_check ...]

- Replaces the author and last editor with ALIAS; empties title, subject, description,
  keywords, category, company and manager.
- Removes custom properties, comment authors (persons) and thumbnails.
- Warns when a word to check appears anywhere in the cleaned file.
"""
from __future__ import annotations

import re
import sys
import zipfile

ALIAS = "igniwire"
REMOVED_PARTS = {"docProps/custom.xml", "docProps/thumbnail.jpeg", "docProps/thumbnail.png"}
REMOVED_PART_PREFIXES = ("xl/persons/",)
# What names a removed part: [Content_Types].xml has an Override, the .rels files a Relationship.
REMOVED_PART_REFERENCES = (
    r'<Override[^>]*PartName="/(docProps/custom\.xml|docProps/thumbnail\.\w+|xl/persons/[^"]*)"[^>]*/>',
    r'<Relationship[^>]*Target="[^"]*(custom\.xml|thumbnail\.\w+|persons/[^"]*)"[^>]*/>')

CORE_PROPERTIES = "docProps/core.xml"
APP_PROPERTIES = "docProps/app.xml"
CONTENT_TYPES = "[Content_Types].xml"
TEXT_PART_SUFFIXES = (".xml", ".rels")

AUTHOR_TAGS = ("dc:creator", "cp:lastModifiedBy")
EMPTIED_CORE_TAGS = ("dc:title", "dc:subject", "dc:description", "cp:keywords", "cp:category")
EMPTIED_APP_TAGS = ("Company", "Manager")


def replace_tag_text(xml: str, tag: str, text: str) -> str:
    """Set the text of every <tag> element, keeping its attributes."""
    return re.sub(rf"<{tag}(\s[^>]*)?>.*?</{tag}>", rf"<{tag}\1>{text}</{tag}>", xml, flags=re.S)


def clean_core_properties(xml: str) -> str:
    for tag in AUTHOR_TAGS:
        xml = replace_tag_text(xml, tag, ALIAS)
    for tag in EMPTIED_CORE_TAGS:
        xml = replace_tag_text(xml, tag, "")
    return xml


def clean_app_properties(xml: str) -> str:
    for tag in EMPTIED_APP_TAGS:
        xml = replace_tag_text(xml, tag, "")
    return xml


def drop_removed_part_references(xml: str) -> str:
    """Remove from [Content_Types].xml and the .rels files what points to a removed part."""
    for reference in REMOVED_PART_REFERENCES:
        xml = re.sub(reference, "", xml)
    return xml


def is_removed_part(name: str) -> bool:
    return name in REMOVED_PARTS or name.startswith(REMOVED_PART_PREFIXES)


def clean_text_part(name: str, text: str) -> str:
    if name == CORE_PROPERTIES:
        return clean_core_properties(text)
    if name == APP_PROPERTIES:
        return clean_app_properties(text)
    if name == CONTENT_TYPES or name.endswith(".rels"):
        return drop_removed_part_references(text)
    return text


def clean_xlsx(source: str, destination: str, words_to_check: list[str]) -> list[tuple[str, str]]:
    """Write the cleaned copy and return (word, part) for every word still found in it."""
    words = [word.lower() for word in words_to_check]
    findings = []
    with zipfile.ZipFile(source) as source_zip, \
            zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as destination_zip:
        for item in source_zip.infolist():
            name = item.filename
            if is_removed_part(name):
                print(f"removed: {name}")
                continue
            data = source_zip.read(name)
            if name.endswith(TEXT_PART_SUFFIXES):
                text = clean_text_part(name, data.decode("utf-8"))
                findings += [(word, name) for word in words if word in text.lower()]
                data = text.encode("utf-8")
            destination_zip.writestr(item, data)
    return findings


def main(arguments: list[str]) -> int:
    if len(arguments) < 2:
        print(__doc__.splitlines()[2], file=sys.stderr)
        return 2
    source, destination, words_to_check = arguments[0], arguments[1], arguments[2:]
    findings = clean_xlsx(source, destination, words_to_check)
    print(f"done: {destination}")
    if findings:
        print("\nWARNING: words found after cleaning:")
        for word, name in findings:
            print(f"  '{word}' in {name}")
        return 1
    if words_to_check:
        print("None of the words to check is left.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

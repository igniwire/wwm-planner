"""The project page's files, and a small reader of its HTML for the tests of this folder."""
from html.parser import HTMLParser
from pathlib import Path

SITE = Path(__file__).resolve().parents[2] / "site"
PAGES = {"en": SITE / "index.html", "es": SITE / "es" / "index.html"}
PUBLIC_ADDRESS = "https://igniwire.github.io/wwm-planner/"
VOID_TAGS = {"meta", "link", "br", "img", "input", "hr"}


class Element:
    def __init__(self, tag, attributes, parent):
        self.tag, self.attributes, self.parent = tag, dict(attributes), parent
        self.children = []

    def __getitem__(self, name):
        return self.attributes.get(name)

    @property
    def descendants(self):
        for child in self.children:
            if isinstance(child, Element):
                yield child
                yield from child.descendants

    @property
    def text(self):
        return " ".join("".join(child if isinstance(child, str) else child.text
                                for child in self.children).split())

    @property
    def is_hidden(self):
        return "hidden" in self.attributes or (self.parent is not None and self.parent.is_hidden)

    def all(self, *tags, **attributes):
        return [element for element in self.descendants if (not tags or element.tag in tags)
                and all(element[name] == value for name, value in attributes.items())]


class PageReader(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.root = self.open = Element("document", {}, None)
        self.feed(source)
        assert self.open is self.root, f"<{self.open.tag}> is never closed"

    def handle_starttag(self, tag, attributes):
        element = Element(tag, attributes, self.open)
        self.open.children.append(element)
        if tag not in VOID_TAGS:
            self.open = element

    def handle_startendtag(self, tag, attributes):
        self.open.children.append(Element(tag, attributes, self.open))

    def handle_endtag(self, tag):
        assert self.open.tag == tag, f"</{tag}> closes <{self.open.tag}> at {self.getpos()}"
        self.open = self.open.parent

    def handle_data(self, data):
        self.open.children.append(data)


def read_page(language):
    return PageReader(PAGES[language].read_text(encoding="utf-8")).root

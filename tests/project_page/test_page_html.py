"""The project page as it is written, without a browser: both languages say the same in the same
places, no link is broken, and nothing is loaded from other sites. How it behaves is in
test_page_in_browser.py."""
import re
import struct

import pytest

from page_files import PAGES, PUBLIC_ADDRESS, SITE, PageReader, read_page

LANGUAGES = list(PAGES)
SECTIONS = {"example": "ejemplo", "what-it-does": "que-hace", "how-it-works": "como-se-usa",
            "install": "instalar", "update": "actualizar", "support": "apoyar"}
REPOSITORY_ADDRESS = "https://github.com/igniwire/wwm-planner"
DOWNLOAD = f"{REPOSITORY_ADDRESS}/releases/latest/download/wwm-planner.zip"
ADDRESSES_LINKED = {REPOSITORY_ADDRESS, DOWNLOAD, f"{REPOSITORY_ADDRESS}/releases/latest",
                    f"{REPOSITORY_ADDRESS}/issues", PUBLIC_ADDRESS}
LOADED_BY = {"script": "src", "link": "href", "img": "src", "source": "src", "iframe": "src",
             "video": "src", "audio": "src"}
SHARE_IMAGE_SIZE = (1200, 630)
PLACEHOLDER = re.compile(r"\[(platform|plataforma)\]")


@pytest.fixture(scope="module")
def pages():
    return {language: read_page(language) for language in LANGUAGES}


def sections_of(page):
    return {element["id"]: element["data-other"] for element in page.all() if element["data-other"]}


def test_both_pages_have_the_same_elements_in_the_same_order(pages):
    """The texts differ; a paragraph, a step or a button in only one of them is a mistake."""
    def shape(page):
        [main], [footer] = page.all("main"), page.all("footer")
        return [(element.tag, element["class"], element["data-replay"], element.is_hidden)
                for part in (main, footer) for element in part.descendants]
    assert shape(pages["en"]) == shape(pages["es"])


def test_each_section_names_the_same_section_of_the_other_page(pages):
    """The shared addresses: renaming one breaks the links people already sent."""
    assert sections_of(pages["en"]) == SECTIONS
    assert sections_of(pages["es"]) == {spanish: english for english, spanish in SECTIONS.items()}


def test_the_main_address_translates_every_section_when_it_opens_the_spanish_page():
    source = PAGES["en"].read_text(encoding="utf-8")
    [listed] = re.findall(r"const sections = \{(.*?)\};", source, re.DOTALL)
    assert dict(re.findall(r"'#([\w-]+)': '#([\w-]+)'", listed)) == SECTIONS


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_link_leads_somewhere(pages, language):
    page = pages[language]
    ids = {element["id"] for element in page.all() if element["id"]}
    links = [link["href"] for link in page.all("a") if link["href"] is not None]
    inside = {href[1:] for href in links if href.startswith("#") and href != "#"}
    outside = {href for href in links if href.startswith("http")}
    assert inside and inside <= ids
    assert outside == ADDRESSES_LINKED
    folder = PAGES[language].parent
    for href in set(links) - outside - {"#"} - {f"#{name}" for name in inside}:
        assert (folder / href / "index.html").is_file(), href


@pytest.mark.parametrize("language", LANGUAGES)
def test_everything_the_page_loads_is_in_the_site(pages, language):
    loaded = [element[LOADED_BY[element.tag]] for element in pages[language].all(*LOADED_BY)
              if element[LOADED_BY[element.tag]] and element["rel"] not in ("alternate", "canonical")]
    assert loaded
    assert [path for path in loaded if not (PAGES[language].parent / path).is_file()] == []


@pytest.mark.parametrize("file", sorted((SITE / "assets").glob("wwm-*")), ids=lambda file: file.name)
def test_styles_and_scripts_load_nothing_from_other_sites(file):
    source = file.read_text(encoding="utf-8")
    assert re.findall(r"https?://(?!www\.w3\.org/)[^\s'\"`)]+", source) == []
    if file.suffix == ".css":
        fonts = re.findall(r"url\(([^)]+)\)", source)
        assert fonts and [font for font in fonts if not (file.parent / font).is_file()] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_shared_link_shows_this_pages_title_text_and_image(pages, language):
    page = pages[language]
    shared = {meta["property"] or meta["name"]: meta["content"] for meta in page.all("meta")}
    [title] = page.all("title")
    assert shared["og:title"] == title.text and shared["og:description"] == shared["description"]
    assert shared["og:image"] == f"{PUBLIC_ADDRESS}assets/og-{language}.png"
    assert shared["og:url"] == PUBLIC_ADDRESS + ("" if language == "en" else "es/")
    header = (SITE / "assets" / f"og-{language}.png").read_bytes()[16:24]
    assert struct.unpack(">II", header) == SHARE_IMAGE_SIZE


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_page_is_described_to_screen_readers(pages, language):
    page = pages[language]
    assert page.all("html")[0]["lang"] == language
    assert len(page.all("h1")) == 1 and len(page.all("main")) == 1
    levels = [int(heading.tag[1]) for heading in page.all("h1", "h2", "h3", "h4") if not heading.is_hidden]
    assert all(after <= before + 1 for before, after in zip(levels, levels[1:], strict=False))
    for drawing in page.all("svg"):
        assert drawing["aria-hidden"] == "true" or (drawing["role"] == "img" and drawing["aria-label"])


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_donation_is_asked_for_without_a_platform(pages, language):
    """The button's text has a placeholder until there is one: nothing about donating is seen."""
    asking = [element for element in pages[language].all() if PLACEHOLDER.search(element.text)
              and not any(PLACEHOLDER.search(child.text) for child in element.descendants)]
    drawing = [element for element in pages[language].all() if element["id"] == "noodles"]
    links = [link for link in pages[language].all("a")
             if link["href"] in ("#support", "#apoyar") and link.parent.tag != "nav"]
    if asking:
        assert all(element.is_hidden for element in asking + drawing + links) and drawing and links


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("animation", ["wwm-install", "wwm-inventory"])
def test_the_steps_shown_without_the_animation_are_the_animations(pages, language, animation):
    script = (SITE / "assets" / f"{animation}.js").read_text(encoding="utf-8")
    texts = script[re.search(rf"^\s*(?:const \w+ = \{{\s*)?{language}: \{{", script, re.MULTILINE).start():]
    steps = re.findall(r"'([^']*)'", re.search(r"steps: \[(.*?)\],", texts, re.DOTALL).group(1))
    [element] = pages[language].all(animation)
    # The written step also says where: "In Claude: Settings > ...".
    written = [re.sub(r"(In|En) Claude: ", "", item.text) for item in element.all("li")]
    assert steps and written == [read_text(step) for step in steps]


def read_text(markup):
    return PageReader(markup).root.text


def test_the_release_attaches_the_file_the_page_downloads(pages):
    workflow = (SITE.parent / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert f"dist/{DOWNLOAD.rsplit('/', 1)[1]}" in workflow

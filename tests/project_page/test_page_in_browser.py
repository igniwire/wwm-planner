"""The project page in a real browser: it fits every screen, works with the keyboard, without
JavaScript and with reduced motion, and keeps the reader's language. Chromium runs everything;
WebKit, Safari's engine, the first two tests. Skipped without Playwright, unless
WWM_REQUIRE_BROWSER is set (as in CI)."""
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest

from page_files import SITE, read_page

REQUIRED = bool(os.environ.get("WWM_REQUIRE_BROWSER"))
if REQUIRED:
    import playwright.sync_api as playwright_api
else:
    playwright_api = pytest.importorskip("playwright.sync_api")

PATHS = {"en": "", "es": "es/"}
SCREENS = {"small phone": (360, 740), "phone": (390, 780), "tablet": (768, 1000), "computer": (1200, 800)}
TOUCH_TARGET = 44           # pixels, the page's minimum height for links and buttons
MOST_TAB_STOPS = 100
TYPING_LENGTH = 3_000       # milliseconds, more than the longest request takes to be written
CHAT_LENGTH = 12_000        # milliseconds, more than the sample chat takes
SIZE = "element => [element.offsetWidth, element.offsetHeight]"
FOCUSED = """() => {
  let element = document.activeElement;
  while (element.shadowRoot?.activeElement) element = element.shadowRoot.activeElement;
  if (element === document.body) return null;
  return {text: element.getAttribute('aria-label') || element.textContent.trim(),
          outlined: getComputedStyle(element).outlineStyle !== 'none'};
}"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *arguments):
        pass


@pytest.fixture(scope="module")
def address():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(SITE)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture(scope="module")
def playwright():
    with playwright_api.sync_playwright() as running:
        yield running


def launch(playwright, engine):
    try:
        return getattr(playwright, engine).launch()
    except playwright_api.Error:
        if REQUIRED:
            raise
        pytest.skip(f"{engine} is not installed: playwright install {engine}")


@pytest.fixture(scope="module", params=["chromium", "webkit"])
def any_browser(playwright, request):
    browser = launch(playwright, request.param)
    yield browser
    browser.close()


@pytest.fixture(scope="module")
def chromium(playwright):
    browser = launch(playwright, "chromium")
    yield browser
    browser.close()


@pytest.fixture
def open_page(address):
    """Opens a page in a clean session; at the end nothing may have failed or left the site."""
    contexts, problems = [], []

    def note_request(request):
        if not request.url.startswith((address, "data:")):
            problems.append(f"loads {request.url}")

    def open_in(browser, path="", screen="computer", **settings):
        width, height = SCREENS[screen]
        context = browser.new_context(viewport={"width": width, "height": height},
                                      **{"locale": "en-US", **settings})
        contexts.append(context)
        page = context.new_page()
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.on("console", lambda message: problems.append(message.text))
        page.on("request", note_request)
        page.on("response", lambda answer: answer.status >= 400 and problems.append(answer.url))
        page.goto(address + path)
        return page

    yield open_in
    for context in contexts:
        context.close()
    assert problems == []


@pytest.mark.parametrize("language", PATHS)
@pytest.mark.parametrize("screen", SCREENS)
def test_the_page_fits_the_screen(any_browser, open_page, language, screen):
    page = open_page(any_browser, PATHS[language], screen)
    width, height = SCREENS[screen]
    assert page.evaluate("document.documentElement.scrollWidth") <= width
    button = page.locator(".btn.main").first.bounding_box()
    assert button["y"] + button["height"] <= height
    too_low = page.evaluate("""minimum => [...document.querySelectorAll('a, button, summary')]
        .filter(element => element.offsetParent && !element.closest('p')
                           && element.getBoundingClientRect().height < minimum)
        .map(element => element.textContent.trim() || element.ariaLabel)""", TOUCH_TARGET)
    assert too_low == []


def test_the_page_opens_in_the_readers_language_until_they_pick_another(any_browser, open_page, address):
    page = open_page(any_browser, "?from=chat#how-it-works", locale="es-AR")
    page.wait_for_url(f"{address}es/?from=chat#como-se-usa")
    page.goto(f"{address}es/#instalar")
    page.get_by_role("link", name="EN", exact=True).click()
    page.wait_for_url(f"{address}#install")
    page.goto(address)
    assert page.url == address and page.locator("html").get_attribute("lang") == "en"
    page.goto(f"{address}#support")
    page.get_by_role("link", name="ES", exact=True).click()
    page.wait_for_url(f"{address}es/#apoyar")
    page.goto(address)
    page.wait_for_url(f"{address}es/")


@pytest.mark.parametrize("language", PATHS)
def test_everything_is_reached_with_the_keyboard_and_shows_where_it_is(chromium, open_page, language):
    page = open_page(chromium, PATHS[language])
    stops = []
    for _ in range(MOST_TAB_STOPS):
        page.keyboard.press("Tab")
        stop = page.evaluate(FOCUSED)
        if stop is None:
            break
        stops.append(stop)
    assert [stop["text"] for stop in stops if not stop["outlined"]] == []
    controls = page.locator("a[href]:visible, button:visible, summary:visible").count()
    assert len(stops) == controls
    question = page.locator(".faq summary").first
    question.focus()
    page.keyboard.press("Enter")
    assert page.locator(".faq details").first.get_attribute("open") is not None


def requests_of(language):
    """(situation, request, what to attach if anything) as the page is written, without its script."""
    [ask] = read_page(language).all("div", **{"class": "ask"})
    return [tuple("".join(element.text for element in item.all(tag)) for tag in ("span", "q", "i"))
            for item in ask.all("li")]


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("language", PATHS)
def test_a_situation_writes_its_request_in_a_box_that_keeps_its_size(chromium, open_page, language, screen):
    page = open_page(chromium, PATHS[language], screen)
    page.clock.install()
    box, buttons = page.locator(".request"), page.locator(".ask [role=group] button")
    requests = requests_of(language)
    assert len(requests) == buttons.count() == 6
    size = box.evaluate(SIZE)
    heights = {button.evaluate(SIZE)[1] for button in buttons.all()}
    assert len(heights) == 1            # no situation takes two lines
    pressed_before = 0
    for number in (0, 5, 4, 3, 2, 1, 0):
        situation, request, attach = requests[number]
        if pressed_before != number:
            buttons.nth(number).click()
            assert box.locator(".typed span").first.text_content() != request
        # The whole request is there for a screen reader before its letters are written.
        playwright_api.expect(box.locator("[aria-live]").first).to_have_text(request)
        page.clock.run_for(TYPING_LENGTH)
        playwright_api.expect(box.locator(".typed span").first).to_have_text(request)
        playwright_api.expect(box.locator(".with")).to_have_text(attach)
        pressed = page.locator(".ask [aria-pressed=true]")
        assert pressed.all_text_contents() == [situation]
        playwright_api.expect(box.locator(".note")).to_be_visible(visible=bool(attach))
        assert box.evaluate(SIZE) == size
        pressed_before = number
    place, first = box.bounding_box(), buttons.first.bounding_box()
    if screen in ("small phone", "phone"):
        assert place["y"] + place["height"] <= first["y"]
    else:
        assert place["x"] >= first["x"] + first["width"]


@pytest.mark.parametrize("language, copied, failed", [
    ("en", "Copied", "Couldn’t copy"), ("es", "Copiada", "No se pudo")])
def test_the_request_is_copied_whole_and_the_page_says_so(chromium, open_page, language, copied, failed):
    page = open_page(chromium, PATHS[language], permissions=["clipboard-read", "clipboard-write"])
    button = page.locator(".copy")
    label = button.text_content()
    for number, (_, request, _) in enumerate(requests_of(language)):
        page.locator(".ask [aria-pressed]").nth(number).click()
        button.click()                      # still being written: it is copied whole
        playwright_api.expect(button).to_have_text(copied)
        playwright_api.expect(page.locator("#status")).to_have_text(copied)
        assert page.evaluate("navigator.clipboard.readText()") == request
    playwright_api.expect(button).to_have_text(label)
    page.evaluate("""() => {
        navigator.clipboard.writeText = () => Promise.reject(new Error('denied'));
    }""")
    button.click()
    playwright_api.expect(button).to_have_text(failed)
    playwright_api.expect(page.locator("#status")).to_have_text(failed)


@pytest.mark.parametrize("language", PATHS)
def test_without_javascript_the_requests_are_read_in_the_list(chromium, open_page, language):
    page = open_page(chromium, PATHS[language], java_script_enabled=False)
    assert page.locator(".ask q:visible").all_text_contents() == [request for _, request, _ in requests_of(language)]
    assert page.locator(".request:visible, .ask button:visible").count() == 0


@pytest.mark.parametrize("language", PATHS)
def test_the_command_is_the_first_situation_and_in_no_other_request(language):
    """It is called once per conversation: repeating it says otherwise."""
    [ask] = read_page(language).all("div", **{"class": "ask"})
    assert ask.parent.text.count("/wwm-planner") == 1
    assert requests_of(language)[0][1] == "/wwm-planner"


def test_with_reduced_motion_the_request_appears_at_once(chromium, open_page):
    page = open_page(chromium, reduced_motion="reduce")
    page.clock.install()
    page.locator(".ask [aria-pressed]").nth(1).click()
    assert page.locator(".typed span").first.text_content() == requests_of("en")[1][1]


def test_a_scene_replays_with_its_button_and_ends(chromium, open_page):
    page = open_page(chromium)
    page.clock.install()
    page.locator("[data-replay=chest]").press("Enter")
    assert page.locator("#chest").evaluate("scene => scene.getAnimations({subtree: true}).length") > 0
    page.locator("[data-replay=advice]").press("Enter")
    assert page.locator(".msg.wait").count() == page.locator(".msg").count() - 1
    page.clock.run_for(CHAT_LENGTH)
    assert page.locator(".msg.wait").count() == 0
    endless = page.evaluate("""() => document.getAnimations()
        .filter(animation => animation.effect.getTiming().iterations === Infinity).length""")
    assert endless == 0


@pytest.mark.parametrize("settings", [{"java_script_enabled": False}, {"reduced_motion": "reduce"}],
                         ids=["without JavaScript", "reduced motion"])
@pytest.mark.parametrize("language", PATHS)
def test_everything_is_read_with_the_drawings_still_in_their_final_state(chromium, open_page, language, settings):
    page = open_page(chromium, PATHS[language], **settings)
    playwright_api.expect(page.locator("#chest .prize")).to_have_css("opacity", "1")
    playwright_api.expect(page.locator("#chest .shut")).to_have_css("opacity", "0")
    playwright_api.expect(page.locator("#chest .prize")).to_have_css("animation-name", "none")
    for message in page.locator(".msg").all():
        playwright_api.expect(message).to_have_css("opacity", "1")
    assert page.locator("[data-replay]:visible").count() == 0
    # Four install steps and seven of the video: written in the page, or in the animation.
    assert page.locator("wwm-install li:visible").count() == 4
    assert page.locator("wwm-inventory li:visible").count() == 7

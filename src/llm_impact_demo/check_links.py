"""Check the page's links to its sources: ``uv run check-links``.

The page sends readers to EcoLogits' documentation and to lines of its files
on GitHub. This fetches each one and stops with an error when a page is
missing, a section a link names is not on its page, or a file on GitHub
differs from the installed one the line numbers were read from.

Each task on the page also links to the source of its token count. Those are
fetched too. Where the source is a preset of EcoLogits' calculator, the lines
the link names must give the count the page uses.

Each image model links to the section of its maker's page that gives the
output tokens of one image. That section must still give the page's count.
Where the maker's page works the count out in a calculator, the calculator
must still open on the count this page expects, and its script must still
hold the rule this page copied.

Each everyday comparison (a car's distance, a brain's running time) links to
the page its figure comes from. That page must still give the figure. A source
that is a PDF, such as the IPCC's errata, is read for the words it draws.

The page also states a few things as fact beyond its figures, such as which
models can't make an image, the video that the study behind EcoLogits' video
method compares models on, and that some models think by default. Each rests
on a page that must still say so.

Under the image table the page lists image models it can't estimate, because
their makers set a price for the image and give no token count. Each maker's
page of prices must still name the model and price it that way.

The page offers a country's electricity grid only where a cloud lists a
region. Each cloud's list must still name the region the page counts on.
"""

from __future__ import annotations

import html
import re
import sys
import zlib
from urllib.parse import urldefrag, urljoin

import requests

from llm_impact_demo.build import (
    OUTPUT,
    claim_sources,
    comparison_sources,
    image_sources,
    task_sources,
    unestimated_sources,
)
from llm_impact_demo.catalog import CheckedSource, CountRule, ImageModel
from llm_impact_demo.fetching import fetch
from llm_impact_demo.places import CLOUD_LISTS, DATA_CENTERS
from llm_impact_demo.sources import DOCS, PACKAGE, REPOSITORY

_LINK = re.compile(r'https://[^"\s<>\\]+')
_BLOB = re.compile(rf"^{re.escape(REPOSITORY)}/blob/(?P<tag>[^/]+)/ecologits/(?P<path>.+)$")
_LINES = re.compile(r"^L(\d+)(?:-L(\d+))?$")
_RAW = "https://raw.githubusercontent.com/mlco2/ecologits"
_CALCULATOR = "mlco2/ecologits-calculator"
_PRESET = re.compile(rf"^https://github\.com/{_CALCULATOR}/blob/(?P<commit>[0-9a-f]{{40}})/(?P<path>.+)$")
_TAG = re.compile(r"<[^>]+>")
# A PDF's compressed streams, each after its settings, and the strings and escapes inside one.
_PDF_STREAM = re.compile(rb"<<((?:[^>]|>(?!>))*)>>\s*stream\r?\n")
_PDF_STRING = re.compile(rb"\(((?:\\.|[^\\()])*)\)", re.DOTALL)
_PDF_ESCAPE = re.compile(rb"\\([0-7]{1,3}|.)", re.DOTALL)
_PDF_CHARACTERS = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}


def page_links() -> list[str]:
    """Every link to EcoLogits' site or repository in the built page, each once."""
    found = _LINK.findall(OUTPUT.read_text(encoding="utf-8"))
    return sorted({link for link in found if link == DOCS or link.startswith((f"{DOCS}/", f"{REPOSITORY}/"))})


def _file_problem(tag: str, path: str, lines: str) -> str | None:
    """A problem with a link to lines of one of EcoLogits' files, or None."""
    installed = (PACKAGE / path).read_bytes()
    if fetch(f"{_RAW}/{tag}/ecologits/{path}") != installed:
        return "the file on GitHub differs from the installed one, so its line numbers may be wrong"
    if not lines:
        return None
    span = _LINES.match(lines)
    if span is None:
        return f"can't read the lines in #{lines}"
    last = int(span.group(2) or span.group(1))
    if last > len(installed.splitlines()):
        return f"the file has no line {last}"
    return None


def problem(link: str) -> str | None:
    """What is wrong with a link, or None when it is fine."""
    url, fragment = urldefrag(link)
    try:
        body = fetch(url)
        blob = _BLOB.match(url)
        if blob:
            return _file_problem(blob.group("tag"), blob.group("path"), fragment)
    except requests.RequestException as error:
        return f"could not be fetched: {error}"
    if fragment and f'id="{fragment}"'.encode() not in body:
        return f"the page has no section #{fragment}"
    return None


def task_problem(tokens: int, link: str) -> str | None:
    """What is wrong with a link to the source of a task's token count, or None when it is fine."""
    url, fragment = urldefrag(link)
    preset = _PRESET.match(url)
    try:
        if preset is None:
            fetch(url)
            return None
        text = fetch(f"https://raw.githubusercontent.com/{_CALCULATOR}/{preset['commit']}/{preset['path']}")
    except requests.RequestException as error:
        return f"could not be fetched: {error}"
    span = _LINES.match(fragment)
    if span is None:
        return f"can't read the lines in #{fragment}"
    first, last = int(span.group(1)), int(span.group(2) or span.group(1))
    named = text.decode("utf-8").splitlines()[first - 1 : last]
    if f"output_token_count={tokens}," not in "".join(line.strip() for line in named):
        return f"lines {first} to {last} don't set a count of {tokens} tokens"
    return None


def image_problem(image: ImageModel) -> str | None:
    """What is wrong with the source of an image model's token count, or None when it is fine.

    The maker's page must still give the count. Where the link names a section of the page, the
    words must be in that section.
    """
    url, fragment = urldefrag(image.read_from or image.source)
    try:
        text = html.unescape(fetch(url).decode("utf-8"))
    except requests.RequestException as error:
        return f"could not be fetched: {error}"
    if fragment:
        start = text.find(f'id="{fragment}"')
        if start < 0:
            return f"the page has no section #{fragment}"
        # The section runs to the next one that has a name of its own.
        end = text.find('{% id="', start + 1)
        text = text[start : end if end > 0 else len(text)]
    words = " ".join(_TAG.sub(" ", text).split())
    if not re.search(image.says, words):
        return f"the page no longer says what the count of {image.tokens} tokens rests on"
    if image.rule:
        return _rule_problem(image.rule, url, text, words)
    return None


def _rule_problem(rule: CountRule, url: str, text: str, words: str) -> str | None:
    """What is wrong with a calculator a count was worked out from, or None when it is fine."""
    if not re.search(rule.opens_on, words):
        return "the calculator no longer opens on the count this page expects"
    script = re.search(rule.script, text)
    if script is None:
        return "the page no longer names the calculator's script"
    try:
        code = fetch(urljoin(url, script.group(1))).decode("utf-8")
    except requests.RequestException as error:
        return f"the calculator's script could not be fetched: {error}"
    gone = [piece for piece in rule.holds if not re.search(piece, code)]
    if gone:
        return f"the calculator's script no longer holds: {'; '.join(gone)}"
    return None


def _unescaped(found: re.Match[bytes]) -> bytes:
    """The byte that an escape in a PDF's string stands for: ``\\261`` is the byte 0xB1."""
    code = found.group(1)
    return bytes([int(code, 8) & 0xFF]) if code[:1].isdigit() else _PDF_CHARACTERS.get(code, code)


def pdf_words(body: bytes) -> str:
    """The words a PDF draws on its pages, in the order its file holds them.

    A PDF keeps the text of each page in compressed streams, as strings in round brackets. This
    reads the strings of every stream that isn't a picture, which is enough to find a sentence or a
    row of a table. Cells of a table come out run together. A PDF that stores its text as glyph
    numbers gives no words, so a statement checked against it fails and a person takes a look.
    """
    drawn = []
    for found in _PDF_STREAM.finditer(body):
        settings = found.group(1)
        if b"/FlateDecode" not in settings or b"/Image" in settings:
            continue
        end = body.index(b"endstream", found.end())
        stream = zlib.decompressobj().decompress(body[found.end() : end])
        drawn.append(b"".join(_PDF_ESCAPE.sub(_unescaped, text) for text in _PDF_STRING.findall(stream)))
    # Latin-1 reads every byte, and gives the plus-minus and multiplication signs as the file has them.
    return b" ".join(drawn).decode("latin-1")


def _words(body: bytes) -> str:
    """The words of a fetched source with single spaces: a web page's without its tags, or a PDF's."""
    if body.startswith(b"%PDF"):
        return " ".join(pdf_words(body).split())
    return " ".join(_TAG.sub(" ", html.unescape(body.decode("utf-8"))).split())


def source_problem(source: CheckedSource) -> str | None:
    """What is wrong with the source of a comparison or a statement, or None when it is fine."""
    try:
        words = _words(fetch(source.read_from or source.url))
    except requests.RequestException as error:
        return f"could not be fetched: {error}"
    gone = [said for said in source.says if not re.search(said, words)]
    if gone:
        return f"the page no longer says: {'; '.join(gone)}"
    return None


def cloud_problems() -> list[tuple[str, str]]:
    """Each cloud's list that no longer names a region the page counts on, with what is wrong."""
    problems = []
    for key, (keeper, url) in CLOUD_LISTS.items():
        regions = sorted(region for cloud, region in DATA_CENTERS.values() if cloud == key)
        try:
            words = _words(fetch(url))
        except requests.RequestException as error:
            problems.append((url, f"could not be fetched: {error}"))
            continue
        gone = [region for region in regions if region not in words]
        if gone:
            problems.append((url, f"{keeper}'s list no longer names: {'; '.join(gone)}"))
    return problems


def find_problems() -> tuple[list[tuple[str, str]], list[str]]:
    """Every source that has a problem, as (the source, what is wrong), and a line on each group checked."""
    links = page_links()
    problems = [(link, found) for link in links if (found := problem(link))]
    tasks = task_sources()
    problems += [(link, found) for tokens, link in tasks if (found := task_problem(tokens, link))]
    images = image_sources()
    problems += [(image.source, found) for image in images if (found := image_problem(image))]
    comparisons = comparison_sources()
    problems += [(source.url, found) for source in comparisons if (found := source_problem(source))]
    claims = claim_sources()
    problems += [(source.url, found) for source in claims if (found := source_problem(source))]
    unestimated = unestimated_sources()
    problems += [(source.label, found) for source in unestimated if (found := source_problem(source))]
    problems += cloud_problems()
    checked = [
        f"Checked {len(links)} EcoLogits links on {OUTPUT.name}",
        f"Checked {len(tasks)} links to the sources of the tasks' token counts",
        f"Checked {len(images)} links to the sources of the image models' token counts",
        f"Checked {len(comparisons)} links to the sources of the everyday comparisons",
        f"Checked {len(claims)} links to the sources of what the page states as fact",
        f"Checked {len(unestimated)} image models with no estimate against their makers' prices",
        f"Checked {len(DATA_CENTERS)} countries against {len(CLOUD_LISTS)} lists of cloud regions",
    ]
    return problems, checked


def main() -> None:
    problems, checked = find_problems()
    for link, found in problems:
        print(f"FAIL {link}\n     {found}")
    for line in checked:
        print(line)
    print(f"{len(problems)} failed")
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()

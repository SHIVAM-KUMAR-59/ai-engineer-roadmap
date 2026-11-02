from pathlib import Path

import requests
from bs4 import BeautifulSoup


DATA_DIR = Path("data")

BASE_URL = "https://www.postgresql.org/docs/18/"

DOCUMENTS = {
    "indexes-introduction": "indexes-intro.html",
    "index-types": "indexes-types.html",
    "multicolumn-indexes": "indexes-multicolumn.html",
    "indexes-ordering": "indexes-ordering.html",
    "combining-indexes": "indexes-bitmap-scans.html",
    "unique-indexes": "indexes-unique.html",
    "indexes-expressions": "indexes-expressional.html",
    "partial-indexes": "indexes-partial.html",
    "index-only-scans": "indexes-index-only-scans.html",
    "examining-index-usage": "indexes-examine.html",
    "concurrency-control": "mvcc.html",
    "constraints": "ddl-constraints.html",
    "query-planning": "using-explain.html",
}


def download_document(name: str, filename: str) -> None:
    url = BASE_URL + filename

    print(f"Downloading: {name}")

    response = requests.get(
        url,
        timeout=30,
        headers={"User-Agent": "docs-qa-learning-project"},
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    content = soup.find(id="docContent")

    if content is None:
        raise ValueError(f"Could not find document content: {url}")

    # Remove elements that aren't part of the document text.
    for element in content.select("script, style, .navheader, .navfooter"):
        element.decompose()

    # Preserve headings and paragraphs as readable text.
    lines = []

    for element in content.find_all(
        ["h1", "h2", "h3", "h4", "p", "pre", "li"],
    ):
        text = element.get_text(" ", strip=True)

        if not text:
            continue

        if element.name.startswith("h"):
            level = int(element.name[1])
            text = f"{'#' * level} {text}"

        lines.append(text)

    document_text = "\n\n".join(lines)

    if not document_text.strip():
        raise ValueError(f"Extracted document is empty: {url}")

    output_path = DATA_DIR / f"{name}.md"

    output_path.write_text(
        f"Source: {url}\n\n{document_text}\n",
        encoding="utf-8",
    )

    print(f"Saved: {output_path}")
    print(f"Characters: {len(document_text):,}")


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    for name, filename in DOCUMENTS.items():
        download_document(name, filename)

    print("\nDocument download complete.")


if __name__ == "__main__":
    main()
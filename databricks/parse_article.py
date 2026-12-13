# Extract article text and publisher metadata from Kontrast HTML.
import json
from datetime import datetime
from html import unescape
from pathlib import Path

from bs4 import BeautifulSoup


# Normalize author names for analysis while leaving publisher records intact.
def normalize_authors(authors: list[dict[str, str | None]]) -> list[dict[str, str | None]]:
    normalized = []
    for author in authors:
        name = " ".join(author["name"].split())
        names = (
            ["Jakob Zerbes", "Kathrin Gloesel"]
            if name == "JakobZerbesundKathrinGloesel"
            else name.split(" und ")
        )
        for person in names:
            normalized.append({
                "name": person,
                "profile_url": author["profile_url"] if len(names) == 1 else None,
            })
    return normalized


# Parse publisher articles, returning None for other page types.
def parse_article(html: str) -> dict[str, object] | None:
    soup = BeautifulSoup(html, "html.parser")

    # Identify article pages from their JSON-LD before reading body markup.
    schema = json.loads(soup.select_one('script.yoast-schema-graph').string)
    graph = schema["@graph"]
    article_data = next((item for item in graph if item.get("@type") == "Article"), None)
    if article_data is None:
        return None

    heading = soup.select_one("h1.jeg_post_title")
    content = soup.select_one(".jeg_custom_content_wrapper .entry-content .content-inner")

    # Collect available article text; the Silver rule decides whether empty text is allowed.
    paragraphs = []
    links = []
    text_blocks = content.select(
        '.wpb-content-wrapper .wpb_text_column > .wpb_wrapper, '
        'div[data-bind="visible: headline"], '
        '.layoutArea > .column, '
        'div.markdown.prose'
    ) if content is not None else []
    text_parent_ids = {id(node) for node in [content, *text_blocks] if node is not None}
    column_ids = {id(node) for node in text_blocks if "column" in node.get("class", [])}
    markdown_ids = {
        id(node) for node in text_blocks
        if {"markdown", "prose"}.issubset(node.get("class", []))
    }
    for child in (content.descendants if content is not None else ()):
        parent_id = id(child.parent)
        if parent_id not in text_parent_ids:
            continue
        if child.name is None and parent_id in column_ids:
            text = " ".join(str(child).split())
            if text:
                paragraphs.append(text)
        if child.name in {"p", "h2", "h3", "blockquote"} or (
            child.name == "h4" and parent_id in markdown_ids
        ):
            text = child.get_text(" ", strip=True)
            if text:
                paragraphs.append(text)
            for link in child.find_all("a", href=True):
                links.append({"text": link.get_text(" ", strip=True), "url": link["href"]})

    # Resolve article author references to their publisher profile records.
    people = {item["@id"]: item for item in graph if item.get("@type") == "Person"}

    # Treat one author reference and a list of references the same way.
    author_refs = article_data["author"]
    if isinstance(author_refs, dict):
        author_refs = [author_refs]
    authors = [
        {"name": people[author["@id"]]["name"], "profile_url": people[author["@id"]]["url"]}
        for author in author_refs
    ]

    # Keep publisher tags and categories as separate lists.
    tags = article_data.get("keywords", [])
    categories = [unescape(section) for section in article_data.get("articleSection", [])]

    return {
        "headline": heading.get_text(" ", strip=True) if heading is not None else "",
        "body_text": "\n\n".join(paragraphs),
        "canonical_url": article_data["mainEntityOfPage"]["@id"],
        "published_at": article_data["datePublished"],
        "modified_at": article_data.get("dateModified"),
        "authors": authors,
        "normalized_authors": normalize_authors(authors),
        "tags": tags,
        "categories": categories,
        "links": links,
    }


# Prepare a Silver row or explain why an archived page cannot enter Silver.
def prepare_silver_article(html: str, path: str) -> dict[str, object]:
    canonical_url = None
    try:
        article = parse_article(html)
        if article is None:
            return {"article": None, "canonical_url": None,
                    "status": "not_article", "reason": "no_article_jsonld"}

        canonical_url = article["canonical_url"]
        # Media-led categories can be useful without extracted headline or body text.
        empty_text_allowed = bool(
            set(article["categories"]) & {"Cartoons", "Video", "Best of Twitter"}
        )
        if not path or not path.strip():
            reason = "missing_source_path"
        elif not canonical_url or not canonical_url.strip():
            reason = "missing_canonical_url"
        elif not article["headline"].strip() and not empty_text_allowed:
            reason = "missing_headline"
        elif not article["body_text"].strip() and not empty_text_allowed:
            reason = "empty_body"
        else:
            reason = None
        if reason:
            return {"article": None, "canonical_url": canonical_url,
                    "status": "rejected", "reason": reason}

        # Convert publisher timestamps only for accepted Silver rows.
        article["published_at"] = datetime.fromisoformat(article["published_at"])
        article["modified_at"] = (
            datetime.fromisoformat(article["modified_at"])
            if article["modified_at"] else None
        )
        article["source_path"] = path
        return {"article": article, "canonical_url": canonical_url,
                "status": "accepted", "reason": None}
    except (ValueError, KeyError, AttributeError, TypeError) as exc:
        return {"article": None, "canonical_url": canonical_url,
                "status": "rejected", "reason": f"parse_error: {exc}"}


# Read each saved HTML page and print its fields for manual inspection.
if __name__ == "__main__":
    debug_folder = Path(__file__).parent / "debug_articles"
    for sample in sorted(debug_folder.glob("*.html")):
        article = parse_article(sample.read_text(encoding="utf-8"))
        print("\n" + "=" * 80)
        print("FILE:", sample.name)
        if article is None:
            print("SKIPPED: No Article JSON-LD record")
            continue
        print("HEADLINE:", article["headline"])
        print("URL:", article["canonical_url"])
        print("PUBLISHED:", article["published_at"])
        print("MODIFIED:", article["modified_at"])
        for author in article["authors"]:
            print("AUTHOR:", author["name"], author["profile_url"])
        # Show the derived author records beside the publisher values.
        for author in article["normalized_authors"]:
            print("NORMALIZED AUTHOR:", author["name"], author["profile_url"])
        print("TAGS:", article["tags"])
        print("CATEGORIES:", article["categories"])
        print("LINKS:")
        for link in article["links"]:
            print(" -", link["text"], "=>", link["url"])
        # Show a short body preview for manual extraction checks.
        print("BODY CHARS:", len(article["body_text"]))
        print("BODY PREVIEW:", article["body_text"][:300])

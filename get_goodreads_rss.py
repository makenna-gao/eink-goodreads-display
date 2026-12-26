import html
import os
import re
import time

import requests
from dotenv import load_dotenv

load_dotenv()
USER_ID = os.getenv("GOODREADS_USER_ID")

HEADERS = {"User-Agent": "Mozilla/5.0"}

# Goodreads retired its RSS feeds in October 2026. This is the public "add my shelf to
# my website" widget instead: JavaScript that holds the shelf as an escaped HTML string.
WIDGET_URL = "https://www.goodreads.com/review/custom_widget/{user_id}"


def _parse_widget(script):
    """Return the books in the widget's script, in the order Goodreads lists them."""
    match = re.search(r"var widget_code\s*=\s*'(.*?)(?<!\\)'\s*(?:;|var |$)", script, re.S)
    if not match:
        raise ValueError("Goodreads sent something other than the shelf widget")
    page = re.sub(r"\\(.)", lambda m: "\n" if m[1] == "n" else m[1], match[1], flags=re.S)

    books = []
    for block in re.split(r'<div class="gr_custom_each_container_', page)[1:]:
        title = re.search(r'gr_custom_title_\w*">\s*<a[^>]*>(.*?)</a>', block, re.S)
        author = re.search(r'gr_custom_author_\w*">.*?<a[^>]*>(.*?)</a>', block, re.S)
        cover = re.search(r'gr_custom_book_container_\w*">.*?<img[^>]*?src="([^"]+)"', block, re.S)
        if not title:
            continue
        # "._SY75_" asks for a 75 pixel thumbnail; without it the full cover comes back
        cover_url = re.sub(r"\._S[XY]\d+_", "", html.unescape(cover[1])) if cover else None
        books.append({
            "title": html.unescape(title[1]).strip(),
            "author": html.unescape(author[1]).strip() if author else "",
            "cover_url": cover_url,
        })
    return books


def _get_shelf(shelf, sort):
    params = {
        "shelf": shelf,
        "sort": sort,
        "order": "d",
        "num_books": 1,
        # Goodreads caches each widget by its id alone, whatever the shelf, so every
        # request needs its own id (milliseconds, since both shelves can be read in a second)
        "widget_id": time.time_ns() // 1_000_000,
    }
    response = requests.get(
        WIDGET_URL.format(user_id=USER_ID), params=params, headers=HEADERS, timeout=10
    )
    response.raise_for_status()
    return _parse_widget(response.text)


def fetch_current_book():
    books = _get_shelf("currently-reading", sort="date_started")
    currently_reading = bool(books)

    if not currently_reading:
        books = _get_shelf("read", sort="date_read")

    if not books:
        return None

    book = books[0]
    label = "Reading" if currently_reading else "Recently read"

    # Goodreads links to a small "nophoto" placeholder when a book has no cover
    cover_url = book["cover_url"]
    cover_path = None
    if cover_url and "nophoto" not in cover_url:
        img_response = requests.get(cover_url, headers=HEADERS, timeout=10)
        img_response.raise_for_status()
        cover_path = "cover.jpg"
        with open(cover_path, "wb") as f:
            f.write(img_response.content)

    return {
        "title": book["title"],
        "author": book["author"],
        "cover_path": cover_path,
        "label": label,
    }


if __name__ == "__main__":
    try:
        result = fetch_current_book()
        if result:
            print(result)
        else:
            print("No books found on either shelf.")
    except requests.RequestException as e:
        print(f"Could not reach Goodreads: {e}")

import json
import os
import sys
from datetime import datetime

from get_current_book import fetch_current_book
from render_display import render

# What the screen is showing now, so an unchanged book doesn't refresh it
LAST_SHOWN_PATH = "last_shown.json"


def _log(message):
    """Print a result line with the date and time, so the cron log shows when it ran."""
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {message}")


def _load_last_shown():
    try:
        with open(LAST_SHOWN_PATH) as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return None


def _save_last_shown(shown):
    with open(LAST_SHOWN_PATH, "w") as f:
        json.dump(shown, f, indent=2)


def _show_on_screen(image_path="display.png"):
    """Send the picture to the screen. Returns False where there is no Waveshare library."""
    try:
        from waveshare_epd import epd4in2_V2
    except ModuleNotFoundError as e:
        if e.name != "waveshare_epd":
            raise
        return False

    from PIL import Image

    epd = epd4in2_V2.EPD()
    epd.Init_4Gray()
    epd.display_4Gray(epd.getbuffer_4Gray(Image.open(image_path)))
    epd.sleep()
    return True


def main():
    force = "--force" in sys.argv[1:]

    try:
        book = fetch_current_book()
        if not book:
            _log("No book data found.")
            sys.exit(0)

        # The layout settings count too, so changing one redraws the screen
        shown = {
            "title": book["title"],
            "author": book["author"],
            "label": book["label"],
            "layout": os.getenv("DISPLAY_LAYOUT", "wide"),
            "top_edge": os.getenv("DISPLAY_TOP_EDGE", "left"),
        }
        if not force and shown == _load_last_shown():
            _log(f"No change: still {book['title']}. Screen left alone.")
            return

        render(
            cover_path=book["cover_path"],
            title=book["title"],
            author=book["author"],
            label=book["label"],
        )

        if _show_on_screen():
            _save_last_shown(shown)
            _log(f"Screen updated: {book['title']}")
        else:
            _log("No Waveshare library here, so only the picture files were made.")

    except Exception as e:
        _log(f"Error updating display: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

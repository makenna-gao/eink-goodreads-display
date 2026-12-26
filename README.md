# eink-goodreads-display

A Raspberry Pi e-ink display that shows your current (or most recently read) book from Goodreads.

## Hardware

- Waveshare 4.2" e-ink display (400×300, 4 grayscale levels)
- Raspberry Pi (any model)

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and fill in your Goodreads user ID:
   ```bash
   cp .env.example .env
   ```
   Your user ID is the number in your Goodreads profile URL.

3. Run the fetch script:
   ```bash
   python3 get_current_book.py
   ```

4. Run the display renderer (preview on desktop):
   ```bash
   python3 render_display.py
   ```

## Layouts

Set these in `.env`:

- `DISPLAY_LAYOUT=wide` (the default) shows the cover on the left, with the title and author on the right.
- `DISPLAY_LAYOUT=tall` is for a screen that stands upright. The cover fills all 300×400 pixels, with no border or text. It is scaled to fit and the overhang is cropped evenly from both sides, never stretched. A typical 2:3 cover loses about 5.5% at the top and at the bottom. If Goodreads has no cover for a book, the title and author are shown instead.
- `DISPLAY_TOP_EDGE=left` or `right` picks which side of the screen points up in the tall layout. "Left" is the left side when the screen lies wide, the right way up. If the picture is upside down, use the other one.

In the tall layout, `display.png` is saved sideways because that is how the screen reads it. Open `preview.png` to see the picture upright.

## How it works

- `get_current_book.py` — reads your currently-reading shelf from the public Goodreads shelf widget, since Goodreads retired its RSS feeds in October 2026. Picks the book you started most recently. Falls back to your most recently finished book if the shelf is empty.
- `render_display.py` — takes a cover image, title, author, and label and produces a 400×300 grayscale image, in the wide or tall layout, ready for the Waveshare display.
- `update_display.py` — orchestrator that runs the full pipeline end-to-end. It sends the picture to the screen when the Waveshare library is installed, and only when the book or a layout setting has changed since last time. Use `--force` to redraw anyway.

## Deployment on Raspberry Pi

1. Create a virtual environment and install dependencies:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Install Pi-specific dependencies:
   ```bash
   venv/bin/pip install spidev gpiozero lgpio
   sudo apt install fonts-liberation
   ```

3. Enable SPI:
   ```bash
   sudo raspi-config
   ```
   Go to **Interface Options → SPI → Yes**, then reboot.

4. Install the Waveshare library:
   ```bash
   cd ~
   git clone https://github.com/waveshare/e-Paper.git
   cp -r ~/e-Paper/RaspberryPi_JetsonNano/python/lib/waveshare_epd ~/eink-goodreads-display/
   ```

5. Run the full pipeline manually to verify:
   ```bash
   cd ~/eink-goodreads-display
   venv/bin/python3 update_display.py
   ```

6. Check for a new book and redraw the screen every morning at 5. Run this once, from the project folder:
   ```bash
   (crontab -l 2>/dev/null | grep -v update_display.py; echo "0 5 * * * cd $PWD && venv/bin/python3 update_display.py --force >> $HOME/eink-display.log 2>&1") | crontab -
   ```
   It replaces any older schedule for this script and leaves your other cron jobs alone. `--force` redraws the screen even when the book is the same, because Waveshare advises a refresh at least every 24 hours to avoid burn-in. Without it, the screen refreshes only when the book or a layout setting has changed.

   - `crontab -l` shows the schedule. The time is in the Pi's own time zone, which `timedatectl` shows.
   - `tail ~/eink-display.log` shows what the last runs did.
   - `venv/bin/python3 update_display.py --force` redraws the screen right away.

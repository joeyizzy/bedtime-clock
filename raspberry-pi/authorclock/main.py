"""Author clock: every minute, show a line from a book that mentions the time."""

import argparse
import datetime as dt
import logging
import signal
import sys
import time
import tomllib
from pathlib import Path

from .displays import ScreenDisplay, make_display
from .quotes import QuoteBook
from .render import Renderer
from .words import time_in_words

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("authorclock")


def ordinal(n):
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def birthday_banner(cfg, today):
    for b in cfg.get("birthdays", []):
        try:
            day, month = (int(x) for x in b["date"].split("-")[:2])
        except (KeyError, ValueError):
            continue
        if (day, month) == (today.day, today.month):
            born = b.get("year")
            if born:
                return f"Happy {ordinal(today.year - int(born))} birthday, {b['name']}!"
            return f"Happy birthday, {b['name']}!"
    return None


def in_quiet_hours(cfg, now):
    q = cfg.get("quiet_hours")
    if not q:
        return False
    start = dt.time.fromisoformat(q[0])
    end = dt.time.fromisoformat(q[1])
    t = now.time()
    return (start <= t < end) if start < end else (t >= start or t < end)


class Clock:
    def __init__(self, cfg):
        self.cfg = cfg
        csv_path = Path(cfg.get("quotes_file", "data/litclock_annotated.csv"))
        if not csv_path.is_absolute():
            csv_path = ROOT / csv_path
        self.book = QuoteBook(csv_path, kid_safe=cfg.get("kid_safe", True),
                              avoid_authors=cfg.get("avoid_authors", []),
                              fill_gaps=cfg.get("fill_gaps", True))
        log.info("Loaded quotes for %d of 1440 minutes", self.book.coverage())
        self.display = make_display(cfg.get("display", {}))
        w, h = self.display.size
        self.renderer = Renderer(w, h, cfg.get("layout", {}))
        self.full_every = int(cfg.get("display", {}).get("full_refresh_minutes", 60))
        self.frames = 0
        self.blank = False

    def frame(self, now):
        hhmm = now.strftime("%H:%M")
        q = self.book.pick(hhmm)
        if q:
            text, phrase = q.text, q.phrase
            attribution = f"{q.title}, {q.author}"
        else:
            phrase = time_in_words(now.hour, now.minute)
            text = f"It was {phrase}."
            attribution = self.cfg.get("fallback_attribution", "")
        banner = birthday_banner(self.cfg, now.date())
        return self.renderer.render(text, phrase, attribution, now, banner)

    def tick(self, now):
        if in_quiet_hours(self.cfg, now):
            if isinstance(self.display, ScreenDisplay) and not self.blank:
                from PIL import Image
                self.display.show(Image.new("L", self.display.size, 0))
                self.blank = True
            return
        self.blank = False
        img = self.frame(now)
        full = self.frames == 0 or (self.full_every > 0 and self.frames % self.full_every == 0)
        t0 = time.monotonic()
        self.display.show(img, full_refresh=full)
        self.frames += 1
        log.debug("%s shown in %.1fs (full=%s)", now.strftime("%H:%M"), time.monotonic() - t0, full)

    def run(self):
        lead = float(self.cfg.get("display", {}).get("lead_seconds", 0))
        while True:
            # Show the coming minute `lead` seconds early, so a slow e-ink
            # refresh finishes on the minute rather than after it.
            now = dt.datetime.now() + dt.timedelta(seconds=lead)
            self.tick(now.replace(second=0, microsecond=0))
            nxt = (now.replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
                   - dt.timedelta(seconds=lead))
            while dt.datetime.now() < nxt:
                if isinstance(self.display, ScreenDisplay) and not self.display.pump():
                    return
                time.sleep(min(0.25, max(0.0, (nxt - dt.datetime.now()).total_seconds())))


def load_config(path):
    p = Path(path)
    if not p.exists():
        p = ROOT / "config.example.toml"
        log.warning("No config.toml found, using %s", p)
    with p.open("rb") as fh:
        return tomllib.load(fh)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Literary quote clock")
    ap.add_argument("-c", "--config", default=str(ROOT / "config.toml"))
    ap.add_argument("--preview", metavar="HH:MM",
                    help="render one frame for this time to a PNG and exit")
    ap.add_argument("--out", default="preview.png", help="file for --preview")
    ap.add_argument("--date", help="date for --preview, YYYY-MM-DD (tests banners)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")

    cfg = load_config(args.config)
    if args.preview:
        disp = dict(cfg.get("display", {}))
        if disp.get("type") != "png":
            disp = {"type": "png", "width": disp.get("width", 800),
                    "height": disp.get("height", 480)}
        disp["png_path"] = args.out
        cfg["display"] = disp
        cfg.pop("quiet_hours", None)
        clock = Clock(cfg)
        day = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
        hh, mm = (int(x) for x in args.preview.split(":"))
        clock.tick(dt.datetime.combine(day, dt.time(hh, mm)))
        print(f"Wrote {args.out}")
        return 0

    clock = Clock(cfg)

    def stop(*_):
        raise SystemExit(0)
    signal.signal(signal.SIGTERM, stop)
    try:
        clock.run()
    finally:
        if cfg.get("display", {}).get("clear_on_exit", False):
            clock.display.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

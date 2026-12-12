# Author Clock (DIY Raspberry Pi version)

Every minute, the clock shows a line from a book that mentions the current
time, with the time words in bold and the title and author underneath.
About 3,400 kid-safe quotes cover 1,409 of the 1,440 minutes in a day. With
`fill_gaps = true` (the default) the empty minutes use a not-kid-safe quote for
that minute, or borrow a kid-safe one from the other half of the day, which
brings coverage to 1,435. The last five are written out in words ("It was
twenty-eight minutes past one.").

Extras:

- **Kid-safe** filter, on by default.
- **Birthday line** at the top of the page on each of the kids' birthdays
  ("Happy 12th birthday, Alex!"). Set in `config.toml`.
- **Quiet hours**: stop updating overnight.
- Dark mode, small digital time, custom fonts.
- Works with e-paper (best) or any HDMI screen.

## Shopping list

Prices are rough UK figures; check current listings.

### Option A: e-paper (looks like a printed page, closest to the real thing)

| Part | Approx. price |
|---|---|
| Raspberry Pi Zero 2 W (with soldered header, "WH") | £15-18 |
| Waveshare 7.5" e-Paper HAT **V2**, 800x480, black/white | £45-60 |
| microSD card, 16 GB+ | £5 |
| 5V micro-USB power supply (2.5A) | £8 |
| 7x5" or 8x6" deep photo frame, or a 3D-printed case | £5-15 |
| **Total** | **about £80-105** |

Notes:
- Get the plain **black/white** panel, not red/yellow tri-colour. Tri-colour
  panels take ~15 seconds to refresh and can't do partial refresh.
- The HAT version comes with the driver board; it plugs straight onto the
  Pi's pins, no soldering if you buy the "WH" Pi.
- The 7.5" panel is designed for full refreshes. This code does a quick
  partial refresh each minute and a full (flashing) refresh every 15 minutes to
  clear ghosting. If you see bad ghosting, lower `full_refresh_minutes`.
  If partial refresh doesn't work on your panel, set `partial_refresh = false`.

### Option B: cheap LCD screen

Any Pi (Zero 2 W, 3, 4) plus any HDMI or official DSI screen, e.g. a 7"
800x480 touchscreen (£35-60). Brighter and instant to update, but it glows
and looks less like a book. Turn on `dark_mode` and `quiet_hours` for the
bedroom.

## Setup

1. Flash **Raspberry Pi OS Lite (64-bit)** with Raspberry Pi Imager. In the
   Imager settings, set the hostname (e.g. `authorclock`), your Wi-Fi, your
   username, your timezone, and turn on SSH.
2. Fit the HAT onto the Pi's pins with the Pi powered off. Connect the
   panel's ribbon cable to the HAT (contacts facing down, lock the latch).
   If the HAT has `Display Config` / `Interface Config` switches, leave them
   at the defaults (B / 0) for the 7.5" V2.
3. Copy this folder to the Pi:
   ```
   scp -r author-clock-pi pi@authorclock.local:~/
   ```
4. On the Pi:
   ```
   cd ~/author-clock-pi
   ./install.sh
   sudo reboot
   ```
   The installer adds the packages, turns on SPI, downloads the quotes,
   creates `config.toml` and sets the clock to start at boot.

For an HDMI screen, edit `config.toml` before running the installer and set
`type = "screen"` under `[display]`.

The Pi sets its clock from the internet, so it needs Wi-Fi at boot. Without
Wi-Fi it will show the wrong time.

## If the screen stays blank

Run the clock by hand to see what it's doing:
```
sudo systemctl stop author-clock
cd ~/bedtime-clock/raspberry-pi     # or wherever you installed it
.venv/bin/python -m authorclock -v
```
Press Control + C to stop it, then `sudo systemctl start author-clock`.

If it sits at **"e-Paper busy"**, the Pi can't talk to the screen. Shut down
(`sudo poweroff`), unplug, and check:
1. **The ribbon cable is the right way up.** This is the usual cause: a cable
   in upside down looks fine but the screen never answers. Check both joins
   (panel strip into the small adapter board, white ribbon into the HAT),
   each pushed fully in with its latch closed.
2. The HAT sits fully down on all 40 pins.
3. On the HAT's switches: Interface Config 0; try Display Config in both positions.

## Everyday use

```
sudo systemctl restart author-clock    # after changing config.toml
sudo systemctl stop author-clock
journalctl -u author-clock -f          # logs
```

## Try it on a laptop first

Needs Python 3.11+ and Pillow (`pip install pillow`), plus the quotes file
in `data/` (the installer's `curl` line downloads it).

```
python3 -m authorclock --preview 07:20 --out test.png
python3 -m authorclock --preview 07:20 --date 2026-07-11 --out bday.png
```

## Files

- `authorclock/quotes.py` loads the quotes and picks one per minute.
- `authorclock/render.py` lays out the page: picks the largest font size
  that fits, bolds the time phrase.
- `authorclock/displays.py` drives the e-paper, an HDMI screen, or a PNG.
- `authorclock/main.py` runs the minute loop, birthdays and quiet hours.

## Credits and licence

The quotes come from the
[literature-clock](https://github.com/JohannesNE/literature-clock) project by
Johannes Enevoldsen, built on quotes collected by Guardian readers. The quote
data is licensed CC BY-NC-SA 2.5: fine for a clock at home, not for selling.

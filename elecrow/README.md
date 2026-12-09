# Author Clock for the Elecrow CrowPanel 5.79" e-paper

Every minute the clock shows a line from a book that mentions the time, with
the time words in bold and the title and author underneath. It uses the same
kid-safe quotes as the other versions, keeps Jeffrey Archer as a last resort,
and shows the birthday line on the kids' birthdays.

Wi-Fi is only used to set the time, at start-up and once a night at 03:17.
The rest of the time the radio is off and the clock runs on its own.

Buttons on the side:
- **MENU**: another quote for this minute
- **EXIT**: a full refresh, to clear any ghosting

## What you need

- The CrowPanel and its USB-C cable
- A computer (Mac or Windows) with the **Arduino IDE** (free, arduino.cc/en/software)

## One-time setup in the Arduino IDE

1. **Add ESP32 support.** Open Settings (Preferences), and in
   "Additional boards manager URLs" paste:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
   Then open Tools → Board → Boards Manager, search **esp32**, and install
   "esp32 by Espressif Systems".
2. **Add the display library.** Tools → Manage Libraries, search **GxEPD2**,
   install "GxEPD2 by Jean-Marc Zingg". When it asks to install the libraries
   it depends on (Adafruit GFX, Adafruit BusIO), choose **Install all**.

## Load the clock onto the CrowPanel

1. Unzip this folder and open `AuthorClock/AuthorClock.ino` in the Arduino IDE.
2. Click the **config.h** tab and type in your Wi-Fi name and password.
   (Birthdays, the night-time pause and the refresh setting are there too.)
3. Plug the CrowPanel into the computer with the USB-C cable.
4. In the **Tools** menu set:
   - Board: **ESP32S3 Dev Module**
   - Flash Size: **8MB**
   - Partition Scheme: **8M with spiffs (3MB APP/1.5MB SPIFFS)**
     (or "Huge APP (3MB No OTA/1MB SPIFFS)"). The quotes and fonts are too
     big for the default scheme.
   - PSRAM: **OPI PSRAM**
   - USB CDC On Boot: **Enabled** (so you can see messages in the Serial Monitor)
   - Port: the one that appeared when you plugged it in
5. Click **Upload** (the right-arrow button). The first build takes a few
   minutes.

If the upload can't connect: hold the **BOOT** button on the board, tap
**RESET**, release BOOT, and click Upload again.

The screen should show "Setting the time…", then the first quote within a
few seconds. Open Tools → Serial Monitor at 115200 to see what it's doing.

## If something's wrong

- **Stuck on the Wi-Fi message:** the name or password in `config.h` is
  wrong, or the network is 5 GHz only (the ESP32 needs 2.4 GHz).
- **Screen blank or garbled:** tell me what you see; the display wiring and
  driver are set at the top of `AuthorClock.ino`.
- **Faint traces of old quotes:** lower `FULL_REFRESH_MINUTES` in `config.h`.

## Changing the quotes or fonts

`fonts.h` and `quotes.h` are generated. To rebuild them (for example after
editing the quote list), run `python3 tools/gen_assets.py` (needs Pillow).

## Credits

- Quotes: the [literature-clock](https://github.com/JohannesNE/literature-clock)
  project, CC BY-NC-SA 2.5 (personal, non-commercial use).
- Typeface: EB Garamond, SIL Open Font Licence (`tools/OFL.txt`).
- Display driver: GxEPD2 by Jean-Marc Zingg.

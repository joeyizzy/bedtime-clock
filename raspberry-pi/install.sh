#!/usr/bin/env bash
# Installs the author clock on Raspberry Pi OS (Bookworm or later) and starts it at boot.
# Run from inside this folder as your normal user:  ./install.sh
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_NAME="$(id -un)"
QUOTES_URL="https://raw.githubusercontent.com/JohannesNE/literature-clock/master/litclock_annotated.csv"
EPD_REPO="https://github.com/waveshareteam/e-Paper.git"
EPD_PATH="RaspberryPi_JetsonNano/python/lib/waveshare_epd"

echo "==> System packages"
sudo apt-get update
sudo apt-get install -y git python3-venv python3-pil python3-spidev \
  python3-gpiozero python3-lgpio python3-pygame fonts-ebgaramond fonts-liberation

echo "==> Turning on SPI (needed for e-paper)"
if command -v raspi-config >/dev/null; then
  sudo raspi-config nonint do_spi 0
fi
sudo usermod -aG spi,gpio,video,render "$USER_NAME" || true

echo "==> Python environment"
python3 -m venv --system-site-packages "$DIR/.venv"

echo "==> Waveshare e-paper driver"
# Fetch only the driver folder: the whole Waveshare repository is too big
# for a Pi Zero to download in one go.
if [ ! -f "$DIR/waveshare_epd/epdconfig.py" ]; then
  SRC="$DIR/.waveshare-src"
  rm -rf "$SRC"
  git clone --depth 1 --filter=blob:none --sparse "$EPD_REPO" "$SRC"
  git -C "$SRC" sparse-checkout set "$EPD_PATH"
  rm -rf "$DIR/waveshare_epd"
  cp -r "$SRC/$EPD_PATH" "$DIR/waveshare_epd"
  rm -rf "$SRC"
fi

echo "==> Quotes"
mkdir -p "$DIR/data"
if [ ! -s "$DIR/data/litclock_annotated.csv" ]; then
  curl -fsSL "$QUOTES_URL" -o "$DIR/data/litclock_annotated.csv"
fi
wc -l "$DIR/data/litclock_annotated.csv"

echo "==> Config"
if [ ! -f "$DIR/config.toml" ]; then
  cp "$DIR/config.example.toml" "$DIR/config.toml"
fi

SDL_LINE=""
if grep -Eq '^\s*type\s*=\s*"screen"' "$DIR/config.toml"; then
  # Draw straight to the screen with no desktop. Remove this line if you
  # run Raspberry Pi OS with the desktop and start the clock from there.
  SDL_LINE="Environment=SDL_VIDEODRIVER=kmsdrm"
fi

echo "==> Service"
sudo tee /etc/systemd/system/author-clock.service >/dev/null <<EOF
[Unit]
Description=Author clock
After=time-sync.target network-online.target
Wants=time-sync.target

[Service]
User=$USER_NAME
WorkingDirectory=$DIR
ExecStart=$DIR/.venv/bin/python -m authorclock
Restart=always
RestartSec=10
$SDL_LINE

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable author-clock.service

echo
echo "Done. Edit $DIR/config.toml if needed, then reboot (SPI needs one the first time):"
echo "  sudo reboot"
echo "After that:  journalctl -u author-clock -f   to watch it."

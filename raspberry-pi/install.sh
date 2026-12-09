#!/usr/bin/env bash
# Installs the author clock on Raspberry Pi OS (Bookworm or later) and starts it at boot.
# Run from inside this folder as your normal user:  ./install.sh
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
USER_NAME="$(id -un)"
QUOTES_URL="https://raw.githubusercontent.com/JohannesNE/literature-clock/master/litclock_annotated.csv"
EPD_PIP="git+https://github.com/waveshareteam/e-Paper.git#subdirectory=RaspberryPi_JetsonNano/python"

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
"$DIR/.venv/bin/pip" install --upgrade pip
"$DIR/.venv/bin/pip" install "$EPD_PIP"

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

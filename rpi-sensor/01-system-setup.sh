#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sudo apt update
sudo apt install -y nftables vim iw
sudo raspi-config nonint do_spi 0
boot=/boot/firmware/config.txt
sudo cp -an "$boot" "$boot.pre-rpi-sensor"
if ! grep -qxF 'dtoverlay=dht11,gpiopin=4' "$boot"; then
    printf '\n[all]\ndtoverlay=dht11,gpiopin=4\n' | sudo tee -a "$boot" >/dev/null
fi
profile=$(nmcli -g GENERAL.CONNECTION device show wlan0)
[[ -n "$profile" && "$profile" != -- ]]
sudo nmcli connection modify "$profile" 802-11-wireless.powersave 2
sudo install -m 644 config/99-wifi-powersave.conf /etc/NetworkManager/conf.d/
sudo iw dev wlan0 set power_save off
printf 'Setup complete. Reboot with sudo reboot, then reconnect over SSH.\n'

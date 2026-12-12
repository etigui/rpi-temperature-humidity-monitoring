#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ $(id -un) == rpi ]] || { echo 'Run as rpi'; exit 1; }
[[ -c /dev/spidev0.0 ]] || { echo 'SPI unavailable; run system setup and reboot.'; exit 1; }
[[ -r /sys/bus/iio/devices/iio:device0/in_temp_input && -r /sys/bus/iio/devices/iio:device0/in_humidityrelative_input ]] || { echo 'Expected IIO sensor unavailable; check config.py and wiring.'; exit 1; }
sudo apt update
sudo apt install -y git python3 python3-pil python3-numpy python3-spidev python3-gpiozero python3-lgpio python3-prometheus-client fonts-dejavu-core curl
sudo install -d -o rpi -g rpi -m 755 /opt/rpi-sensor
if [[ ! -d /opt/rpi-sensor/e-Paper ]]; then git clone --depth 1 https://github.com/waveshareteam/e-Paper.git /opt/rpi-sensor/e-Paper; fi
sudo install -m 644 ./*.py /opt/rpi-sensor/
cd /opt/rpi-sensor
[[ -e waveshare_epd ]] || ln -s e-Paper/RaspberryPi_JetsonNano/python/lib/waveshare_epd waveshare_epd
python3 -m py_compile ./*.py
cd - >/dev/null
sudo install -m 644 tmpfiles.d/rpi-sensor.conf /etc/tmpfiles.d/
sudo systemd-tmpfiles --create /etc/tmpfiles.d/rpi-sensor.conf
sudo install -m 644 systemd/*.service /etc/systemd/system/
sudo systemctl daemon-reload
echo 'Installation complete. Stop any old monitor services and verify wiring before enabling the new services:'
echo 'sudo systemctl enable --now rpi-sensor-collector rpi-sensor-display'

# Raspberry Pi environmental monitor

Two independent systemd processes: collector (AM2302 + Prometheus HTTP exporter) and display (WeAct 2.13-inch monochrome e-paper, Waveshare epd2in13_V3 driver). Shared atomic JSON files in /run/rpi-sensor survive service restarts, not reboot. No local historical database. Last valid sensor values remain exposed on failure; check success and timestamp metrics before using them. Display refresh uses 0.3°C / 1 percentage point thresholds, 120-second minimum and 900-second maximum between attempts. Hardware operations time out after 45 seconds; physical display failures are not always detectable.

## Raspberry Pi OS installation

Use the `rpi` account and clone the repository anywhere in your home directory. Enable SPI (`sudo raspi-config nonint do_spi 0`) and add `dtoverlay=dht11,gpiopin=4` to `/boot/firmware/config.txt`, then reboot. Verify `/dev/spidev0.0` and the IIO files configured in config.py. If IIO enumeration differs, adjust SENSOR_PATH. Stop any previous monitor before starting these services.

Physical header pins (power off before wiring): AM2302 VCC 1, GND 6, DATA 7 (BCM4); e-paper VCC 17, GND 20, SDA 19, SCL 23, CS 24, DC 22, RES 11, BUSY 18. Use 3.3 V and a sensor pull-up if required.

Run `bash 03-app-setup.sh` (installs dependencies and units, does not start them). The external Waveshare driver is fetched from upstream, not bundled or pinned; retain your already tested driver if available. Test `python3 collector.py` and `python3 display.py` in separate terminals, then stop both before enabling services:

```sh
sudo systemctl enable --now rpi-sensor-collector rpi-sensor-display
curl -s localhost:9101/metrics
journalctl -u rpi-sensor-collector -u rpi-sensor-display -f
```

Stop the display service and verify metrics remain available; after 60 seconds its heartbeat should expire. Restart it afterwards. Set DISPLAY_ENABLED=False for a sensor-only station and disable its display service. Configure each machine's unique hostname and stable DNS or DHCP reservation. Exporter listens on all interfaces without authentication; restrict port 9101 to the trusted monitoring host. Prometheus and alert rules belong on the central server, not these stations. Use stable target labels; avoid attaching changing IP labels to environmental series. The station_info metric already exports hostname; use a distinct target label such as instance or station_id to avoid collisions.

Example alert expressions: `up{job="environment"} == 0`, `sensor_read_success == 0`, `time() - sensor_last_success_timestamp_seconds > 120`, `epaper_worker_up == 0 and on(instance) epaper_enabled == 1`. Add suitable alert durations. A Prometheus outage does not stop the station but causes historical gaps.

## Development

Replit can store and edit this project, but cannot access the physical Raspberry Pi GPIO or IIO devices. For simulated tests install requirements.txt and run `python -m unittest discover -s tests`. Actual hardware and systemd behavior must be validated on the Pi. The sensor interval is a target; retries and network lookup can extend a cycle. Logs may be persisted by journald.

## Automated setup

From this directory, run `./01-system-setup.sh`, then `sudo reboot`. Reconnect via SSH and verify `ls /dev/spidev*`, `iw dev wlan0 get power_save`, and the IIO readings (allow three seconds between reads). Edit `config/nftables.conf` to match your actual LAN and central server IPv4 address before running `./02-security-setup.sh`. Test key-only SSH from a second terminal first; keep the original session open. Run `./03-app-setup.sh` and follow its service activation instructions. No additional reboot is normally needed. DHCPv4 remains available; no dedicated inbound exceptions for HTTP, HTTPS, mDNS or DHCPv6. Outbound traffic remains allowed. Fail2ban is not installed by these scripts because it was not in the supplied baseline. The firewall replaces existing nftables rules; do not use it alongside another firewall manager without adapting it. No automatic rollback timer is configured; ensure local console access before changing security settings. The application is installed under /opt/rpi-sensor; rerun 03-app-setup.sh after source updates and restart both services. The driver is unpinned. If migrating from the previous application, stop and disable its old services before enabling these.

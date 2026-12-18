# Sensor stations

Deploy with the root Ansible playbook. Raspberry Pi Zero W v1.1, AM2302 and WeAct 2.13-inch monochrome display. Physical pins: AM2302 VCC 1, GND 6, DATA 7; display VCC 17, GND 20, MOSI 19, SCLK 23, CS 24, DC 22, RES 11, BUSY 18. Use 3.3 V and a data pull-up if not integrated. The application uses the kernel IIO driver and Waveshare epd2in13_V3 driver.

Check `systemctl status rpi-sensor-collector rpi-sensor-display` and `curl http://localhost:9101/metrics`. Node Exporter uses port 9100. Remote exporter access is restricted to the monitor. For local tests install Python dependencies and run `python3 -m unittest discover -s tests` from this directory.

## Wiring reference

![Physical GPIO header](../docs/images/sensor-wiring.svg)

| Component | Signal | Physical pin | BCM / supply |
|---|---|---:|---|
| AM2302 | VCC | 1 | 3.3 V |
| AM2302 | GND | 6 | GND |
| AM2302 | DATA | 7 | BCM 4 |
| E-paper | RESET | 11 | BCM 17 |
| E-paper | VCC | 17 | 3.3 V |
| E-paper | BUSY | 18 | BCM 24 |
| E-paper | MOSI | 19 | BCM 10 |
| E-paper | GND | 20 | GND |
| E-paper | DC | 22 | BCM 25 |
| E-paper | SCLK | 23 | BCM 11 |
| E-paper | CS | 24 | BCM 8 |

Disconnect power before wiring. Use a 4.7-10 kOhm pull-up between DATA and 3.3 V if not already integrated in the AM2302 module. SPI is enabled and the kernel overlay is `dtoverlay=dht11,gpiopin=4`. Check `/dev/spidev0.0` and `/sys/bus/iio/devices/iio:device0/` after reboot.

![Example display](../docs/images/epaper-display.svg)

The illustration is schematic and shows example values, not a hardware photograph.

Place the tested Waveshare Python files in `vendor/waveshare_epd/` as described in the root README before deployment. No GitHub access is required on the sensor for the driver.

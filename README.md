# Raspberry Pi Temperature & Humidity Monitoring

This project consists of three independent Raspberry Pi Zero W (v1.1) stations, each equipped with an AM2302 (DHT22) temperature and humidity sensor and a WeAct Studio 2.13-inch monochrome e-paper display (250 × 122 pixels).

Each station collects temperature and humidity measurements, displays them locally, and exposes metrics through a Prometheus endpoint.

A fourth Raspberry Pi runs Prometheus and Grafana for centralized metrics collection, long-term storage, visualization, and alerting.

## Getting Started

### 1. Raspberry Pi Imager Setup

- OS: Raspberry Pi OS (other) -> Raspberry Pi OS Lite (32-bit)
- Storage: SD card
- Customisation:
    - Hostname: rpi-sen[1-3] or rpi-mon
    - Localisation: Bern (CH)
    - User & password: <redacted>
    - Wifi: <redacted>
    - Remote access:
        - Enable SSH: True
        - Authentication mechanisme : Use public key authentication -> <redacted>

### 2. Connect to the Raspberry Pi via SSH

Once Raspberry Pi OS has been installed, power on the Raspberry Pi and connect to it via SSH:

```bash
ssh -i "./.id_rsa" rpi@<ip-address>
```

> [!NOTE]
> Allow approximately 3–5 minutes for the Raspberry Pi to complete its initial boot and connect to the network before attempting to establish an SSH connection.

### 3. Update the System and Clone the Repository

Update the operating system and install Git:

```bash
sudo apt update
sudo apt full-upgrade -y
sudo apt install -y git
```

Clone this repository:
```bash
git clone git@github.com:etigui/rpi-climate-monitoring.git
cd rpi-climate-monitoring
```

## Installation

Follow the installation instructions corresponding to the role of your Raspberry Pi.

### Raspberry Pi Sensor

Follow the [Raspberry Pi Sensor documentation](rpi-sensor/README.md) to configure each Raspberry Pi Zero W equipped with an AM2302 sensor and an e-paper display.

The installation process consists of three main steps:

- **01 – System Setup** (`01-system-setup.sh`)
  - System updates and package installation
  - SPI and AM2302 kernel driver configuration
  - Wi-Fi power-saving configuration
  - System reboot
- **02 – Security Setup** (`02-security-setup.sh`)
  - SSH hardening
  - nftables firewall configuration
- **03 – Application Setup** (`03-app-setup.sh`)
  - Python dependencies and e-paper driver installation
  - Temperature and humidity data collection
  - E-paper display configuration
  - Prometheus metrics endpoint
  - Systemd service configuration

### Raspberry Pi Monitor

Follow the [Raspberry Pi Monitor documentation](rpi-monitor/README.md) to configure the central monitoring server.

- Prometheus
- Grafana
- Metrics collection
- Long-term data retention
- Dashboards and visualization
- Alerting
- Historical data backup and export

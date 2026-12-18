# Raspberry Pi Temperature & Humidity Monitoring

Three Pi Zero W sensor stations and one Pi 4B monitoring server, deployed from a Linux Ansible controller. Sensor application runs natively; central Prometheus, Grafana, Alertmanager and Blackbox Exporter run in Docker Compose.

## Overview

This project monitors indoor temperature and relative humidity at three independent locations. Each station displays its latest valid measurement locally and exposes environmental and system metrics over the LAN. A central Raspberry Pi stores historical samples, provides dashboards and sends Telegram alerts when readings or infrastructure health fall outside configured limits. Ansible deploys the entire infrastructure from a separate Linux controller.

![Illustrative Raspberry Pi Zero W and e-paper display](docs/images/epaper-display.svg)

### Features

- Native Python sensor collector and independent e-paper worker managed by systemd.
- Temperature, relative humidity, IP address, hostname and last successful reading on a monochrome display.
- Central Prometheus time-series storage, Grafana dashboards and Alertmanager notifications.
- Node Exporter on all four devices; Blackbox Exporter probes SSH reachability.
- Per-station environmental thresholds, SSH key authentication and restricted exporter access.
- Persistent SSD storage, daily encrypted and deduplicated Restic hot backups, and reproducible Ansible deployment.

## Architecture

![Monitoring architecture](docs/images/architecture.svg)

| Host | Hardware | Address | Role |
|---|---|---|---|
| rpi-mon | Pi 4B, 8 GB | 192.168.1.50 | Central monitoring |
| rpi-sen1 | Pi Zero W v1.1 | 192.168.1.51 | Sensor station 1 |
| rpi-sen2 | Pi Zero W v1.1 | 192.168.1.52 | Sensor station 2 |
| rpi-sen3 | Pi Zero W v1.1 | 192.168.1.53 | Sensor station 3 |

Prometheus pulls metrics from exporters; Grafana queries Prometheus, and Alertmanager receives alerts evaluated by Prometheus. Blackbox Exporter performs TCP checks on SSH port 22. Telegram requires outbound Internet access. Node Exporter runs natively; the four central services run in Docker Compose.

![Measurement flow](docs/images/measurement-flow.svg)

## Hardware and wiring

Each station requires a Pi Zero W, microSD, power supply, AM2302 sensor, WeAct Studio 2.13-inch monochrome e-paper module (250 × 122), and suitable wiring. The central Pi requires a 32 GB microSD, 256 GB USB SSD and suitable power supply. See the [sensor wiring and operation guide](rpi-sensor/README.md) for the complete pin table.

![GPIO wiring diagram](docs/images/sensor-wiring.svg)

The collector samples every 15 seconds. The display checks state every 5 seconds and normally refreshes no more often than every 120 seconds, or after 900 seconds at most while the worker and hardware are healthy. Changes of 0.3 °C or 1 percentage point of humidity, or an IP change, trigger a refresh when allowed. Failed reads retain the last valid measurement; the displayed timestamp identifies its age.

## Deployment checklist

1. Wire the stations with power disconnected.
2. Prepare the four operating systems, network reservations and SSH access.
3. Prepare the SSD once, then record its filesystem UUID.
4. Install Ansible on the controller and configure inventory and Vault secrets.
5. Create the Telegram bot and obtain the chat ID.
6. Test SSH, deploy one station, then deploy the monitor and remaining stations.
7. Verify metrics, dashboards, notifications and backups.

## Prepare the devices

Use Raspberry Pi Imager: Lite 32-bit on sensors, Lite 64-bit on monitor. Set hostname, user `rpi`, SSH public key, Wi-Fi, locale and timezone yourself. Keep password-required sudo. Reserve the addresses in your router as listed in `inventory/hosts.yml`. Confirm SSH access and host fingerprints for all four devices. Use a controller on the 192.168.1.0/24 LAN.

## Prepare the monitoring SSD

Use a GPT partition table and one ext4 partition on the 256 GB SSD. Raspberry Pi OS and Docker images remain on the microSD; persistent monitoring data lives on the SSD.

> **Warning:** Partitioning and formatting permanently destroy existing data. Back up the SSD first. Never repeat this procedure on a disk containing monitoring data that you want to retain.

Connect the SSD to `rpi-mon` (preferably using USB 3.0) and identify it:

```bash
lsblk -o NAME,PATH,SIZE,MODEL,TRAN,FSTYPE,UUID,MOUNTPOINTS
```

The commands below assume the SSD is `/dev/sda`. Verify its model and capacity, and substitute the actual device if different. Never select the OS microSD (`/dev/mmcblk0`). Unmount any mounted partitions on the SSD before continuing (for example, `sudo umount /dev/sda1`).

Create a GPT partition table and a single partition:

```bash
sudo fdisk /dev/sda
```

Inside `fdisk`, enter `g`, then `n`, accept the default partition number, first sector and last sector. If prompted to remove an old filesystem signature, confirm only after verifying the target disk. Enter `p` to review the partition table, then `w` to write it (`q` exits without saving).

Verify the new partition with `lsblk` and format it:

```bash
lsblk /dev/sda
sudo mkfs.ext4 -L rpi-monitor-data /dev/sda1
sudo blkid /dev/sda1
```

Copy the **filesystem UUID** (not PARTUUID) into `inventory/group_vars/monitor.yml` on the Ansible controller:

```yaml
ssd_uuid: "REPLACE_WITH_FILESYSTEM_UUID"
monitor_data: /srv/rpi-monitor
```

Ansible mounts the existing filesystem permanently by UUID and creates the required data directories. It never partitions or formats the disk. No manual `/etc/fstab` changes are required. After deployment, verify the mount on `rpi-mon`:

```bash
findmnt --mountpoint /srv/rpi-monitor
df -h /srv/rpi-monitor
```

### Reuse an existing monitoring SSD

If the microSD or monitoring server fails, prepare a replacement OS with Raspberry Pi Imager, reconnect the existing SSD **without formatting it**, keep its filesystem UUID in the inventory, and redeploy the monitor using Ansible. The containers reuse the persistent data directories. Use compatible image versions. Measurements missed while Prometheus is offline are not automatically recovered. See [backup and recovery](rpi-monitor/README.md#backup-and-recovery) for SSD failure recovery.

## Controller setup

```bash
sudo apt update
sudo apt install -y ansible git
ansible-galaxy collection install -r requirements.yml
```

From the repository root, create the four encrypted Vault files directly:

```bash
ansible-vault create inventory/host_vars/rpi-mon/vault.yml
ansible-vault create inventory/host_vars/rpi-sen1/vault.yml
ansible-vault create inventory/host_vars/rpi-sen2/vault.yml
ansible-vault create inventory/host_vars/rpi-sen3/vault.yml
```

Use the same encryption password for all four files. Each sensor Vault must contain its own sudo password:

```yaml
ansible_become_password: "REPLACE_ME"
```

The monitor Vault must contain:

```yaml
ansible_become_password: "REPLACE_ME"
telegram_bot_token: "REPLACE_ME"
telegram_chat_id: 0
grafana_admin_password: "REPLACE_ME"
restic_password: "REPLACE_ME"
```

Replace every placeholder and the chat ID with actual values. The `.example` files are reference templates only. Use `ansible-vault edit` to update encrypted files. Actual `vault.yml` files are ignored by Git. Keep the Vault files and encryption password backed up independently. Choose a unique Restic password of at least 16 characters and store it separately in a password manager; without it the encrypted backups cannot be recovered.

### Telegram

Create a bot with @BotFather using `/newbot`. Suggested display name: `RPi Monitor Bot`. Choose a unique username ending in `bot`, for example `rpi_monitor_bot` (subject to availability). Save its token privately. Open the bot chat and send `/start`. On a trusted Linux machine, use the following to retrieve your chat ID without putting the token into shell history:

```bash
read -rs -p 'Bot token: ' TOKEN; echo
printf 'url = "https://api.telegram.org/bot%s/getUpdates"\n' "$TOKEN" | curl -fsS --config -
unset TOKEN
```

Find `message.chat.id` in the JSON. Enter the numeric ID, token and a strong Grafana admin password in the monitor Vault using `ansible-vault edit inventory/host_vars/rpi-mon/vault.yml`. The Telegram bot API is not end-to-end encrypted. Do not publish the token or response. If the bot uses a webhook, getUpdates will not work until it is removed.

## Deploy

```bash
ansible all -m ping -e ansible_become=false --ask-vault-pass
ansible-playbook playbooks/deploy.yml --ask-vault-pass
```

For initial testing, deploy one station first with `ansible-playbook playbooks/deploy-sensors.yml --limit rpi-sen1 --ask-vault-pass`. Deploy the monitor independently using `playbooks/deploy-monitor.yml`. The sensor role reboots when boot or Wi-Fi configuration changes. Keep physical access available when changing firewall/SSH settings. Existing unmanaged firewall rules may conflict; inspect them before migrating existing devices. Do not run the previous shell installers alongside Ansible.

## Interfaces

- Grafana: https://192.168.1.50:3000 (admin, Vault password on first initialization)
- Prometheus: https://192.168.1.50:9090
- Alertmanager: https://192.168.1.50:9093

LAN only; do not forward these ports on the router. Prometheus and Alertmanager have no authentication in this configuration. All three LAN interfaces use HTTPS with a self-signed certificate. See [monitor documentation](rpi-monitor/README.md) and [sensor documentation](rpi-sensor/README.md).

## Settings and limitations

Edit `inventory/group_vars/monitor.yml` for SSD UUID, image versions, retention, backup destination and per-station environmental thresholds. Humidity thresholds are percentages. Set `enabled`, `temperature_enabled` or `humidity_enabled` to false to disable environmental alerts. Technical alerts remain active. Redeploy the monitor to apply changes. Telegram silences can also temporarily suppress notifications.

Ten-year retention is a target, subject to the 100 GB size limit and available disk space. Local backups are not independent copies. Configure a separate mounted destination for external backups. Monitoring cannot alert when the central server or its internet connection fails; use an independent heartbeat service if required.

This configuration is not yet hardware-tested. Docker image tags, distribution packages and ARMv6 Node Exporter availability must be verified on the target OS. The display driver is prepared on the controller before sensor deployment; its upstream commit is recorded. No automatic OS full-upgrade is performed; schedule maintenance separately.

## Verify and maintain

On the monitor, check `findmnt --mountpoint /srv/rpi-monitor`, `systemctl status rpi-monitor`, `sudo docker-compose -f /opt/rpi-monitor/compose.yaml ps` and `systemctl list-timers`. In Prometheus, inspect **Status → Targets** and confirm all expected targets are up. From the monitor, request `curl http://192.168.1.51:9101/metrics`. On each station, inspect `systemctl status rpi-sensor-collector rpi-sensor-display` and `journalctl -u rpi-sensor-collector -u rpi-sensor-display`.

Grafana provisions Infrastructure Overview, Environmental Monitoring and System Health dashboards. Actual screenshots can be added after deployment; no live dashboard screenshots are included here. Test Telegram delivery by temporarily setting a safe environmental threshold that the current reading exceeds, waiting for the configured alert duration, then restoring the threshold and checking the resolved notification.

## Configure and verify backups

In `inventory/group_vars/monitor.yml`, review the default retention settings:

```yaml
backup_keep_daily: 7
backup_keep_weekly: 4
backup_keep_monthly: 12
backup_keep_yearly: 10
external_backup_dir: ''
```

Ansible installs Restic and the daily 03:00 backup timer. The first successful backup initializes the encrypted repository. For an independent copy, mount a separate filesystem and set `external_backup_dir` to its absolute mount point before redeploying. An empty value means local backups only; these do not protect against SSD failure.

On `rpi-mon`, run the first backup manually and verify it:

```bash
sudo systemctl start rpi-monitor-backup.service
sudo journalctl -u rpi-monitor-backup.service -n 100 --no-pager
sudo restic -r /srv/rpi-monitor/backups/restic --password-file /opt/rpi-monitor/restic-password snapshots
sudo restic -r /srv/rpi-monitor/backups/restic --password-file /opt/rpi-monitor/restic-password check --read-data
```

Check `monitor_backup_success` (expected value: 1) and `monitor_backup_last_success_timestamp_seconds` in Prometheus. Verify that metrics continue arriving during a backup. Test a restore into a separate directory before relying on the repository. See the [monitor guide](rpi-monitor/README.md#backup-and-recovery) for restoration and limitations. Retention is not a storage quota; monitor free space and allow headroom for compaction and pruning.

## Repository layout

- `inventory/`: hosts, settings and Vault examples.
- `playbooks/`, `roles/`: deployment and service configuration.
- `rpi-sensor/`: Python application and station documentation.
- `rpi-monitor/`: dashboard provisioning and monitoring documentation.
- `docs/images/`: self-contained SVG illustrations.

For backup and recovery, see the [monitor guide](rpi-monitor/README.md#backup-and-recovery). Daily backups use online Prometheus snapshots and SQLite backups without stopping the stack. Restic encrypts, compresses and deduplicates the backups; retention defaults to 7 daily, 4 weekly, 12 monthly and 10 yearly snapshots. The LAN Prometheus endpoint is a read-only HTTPS proxy; the administrative endpoint is bound to host loopback. Missed samples during unrelated outages are not backfilled. The stack is supervised by systemd, not by Docker restart policies.

## HTTPS and manual certificate renewal

Ansible generates one ECDSA P-256 self-signed certificate directly on `rpi-mon`, valid for 1,825 days by default. It includes the monitor IP and `rpi-mon` in its SAN. No CA, DNS change, external service or automatic renewal is required. Nginx terminates TLS on the existing LAN ports (3000, 9090, 9093); backend traffic and the loopback backup API remain HTTP. Direct backend ports are not published on the LAN. Prometheus remains read-only through the proxy. HTTPS does not add authentication to Prometheus or Alertmanager.

The private key and certificate are stored on the mounted SSD under `/srv/rpi-monitor/tls/current/`, with root-only access to the key. Ansible preserves the pair on redeployment. No key or certificate is stored in Git. Restic backs up the active pair in its encrypted repository. The public certificate is copied separately for Blackbox Exporter.

Browsers will warn about the untrusted certificate. No CA import is required if your browser permits an exception. Before accepting an exception, compare the SHA-256 fingerprint displayed by the browser with the fingerprint obtained through your trusted SSH connection:

```bash
ssh rpi@192.168.1.50
sudo openssl x509 -in /srv/rpi-monitor/tls/current/cert.pem -noout -fingerprint -sha256 -dates
```

Some browsers or managed devices may not permit exceptions or may ask again. Encryption alone does not authenticate an unverified certificate; do not blindly bypass warnings.

### Renew the certificate

From the Ansible controller, at the repository root, run:

```bash
ansible-playbook playbooks/renew-certificate.yml --ask-vault-pass
```

The playbook generates a new key and certificate on the monitor, checks the certificate, switches the active pair and validates/reloads Nginx without restarting the monitoring stack. It prints the new fingerprint and validity dates. If the Nginx configuration test or reload command fails, it restores the previous pair. Verify the new fingerprint in the browser and accept the new exception if required. Run a backup after renewal. The initial deployment or migration still recreates the monitoring stack.

The validity and alert thresholds are configurable in `inventory/group_vars/monitor.yml` (`tls_validity_days`, `tls_warning_days`, `tls_critical_days`). Redeploy after changing these settings; existing certificates are not replaced until explicit renewal.

Blackbox Exporter probes all three HTTPS proxy listeners inside the Docker network, including certificate verification against the public certificate and a separate expiry probe that can observe expired certificates. Telegram alerts warn at 90 days, become critical below 30 days, report expiry, failed HTTPS verification or missing expiry metrics. Internal probes do not prove LAN firewall or client connectivity; verify all three URLs from a LAN client after deployment and renewal. No automatic renewal is configured.

## Prepare the display driver

Before deploying sensors, extract the previously prepared, tested driver archive on the controller: `tar -xzf rpi-sensor/vendor/waveshare_epd.tar.gz -C rpi-sensor/vendor`. The resulting `waveshare_epd/` directory must contain `__init__.py`, `epd2in13_V3.py`, `epdconfig.py` and `UPSTREAM_COMMIT`. Keep these files in Git, subject to upstream license notices. Ansible copies the directory directly over SSH; no archive extraction or GitHub access is required on the sensor. No controller sudo is required. The old checkout is retained for rollback.

SSH uses pipelining, five-minute connection reuse, keepalives every 15 seconds and three connection retries. These settings do not guarantee recovery of an interrupted APT operation.

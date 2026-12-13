# Monitoring server

See the root README for deployment and secrets. The SSD is mounted by UUID and never formatted. The systemd stack service requires the mount and checks it before starting Compose. Check `systemctl status rpi-monitor` and `docker-compose -f /opt/rpi-monitor/compose.yaml ps`.

## Backup and recovery

A daily 03:00 systemd timer creates a hot encrypted, deduplicated Restic backup without stopping any service. Prometheus creates a native TSDB snapshot including the head block. Grafana uses SQLite's online backup API and integrity check. Alertmanager's persisted `silences` and `nflog` files are copied when present; recent in-memory changes may be missing. The active TLS certificate and private key are included in encrypted snapshots; Grafana plugins and other custom files are not included; reinstall them separately. The services are not captured at a single shared instant.

The administrative Prometheus API is available on host loopback (`127.0.0.1:19090`) and inside the trusted Compose network. The LAN HTTPS endpoint on port 9090 uses an Nginx proxy allowing GET/HEAD only and denying administrative paths. POST-based queries through the LAN endpoint are not supported; Grafana queries Prometheus directly. Do not expose either endpoint to the internet. Verify network isolation after deployment.

Run manually with `sudo systemctl start rpi-monitor-backup.service`. Inspect `journalctl -u rpi-monitor-backup` and `systemctl list-timers`. Node Exporter exposes backup success and last-success timestamp; Prometheus alerts on failures or stale/missing metrics. An initial missing-metrics alert may occur before the first backup. Run a manual backup after deployment. Restic stores encrypted, compressed, deduplicated snapshots in `/srv/rpi-monitor/backups/restic`. The retention policy keeps 7 daily, 4 weekly, 12 monthly and 10 yearly snapshots by default. Retention and pruning run after each successful backup, followed by a repository metadata check. Deduplication reduces repeated storage but does not guarantee a fixed size: TSDB compaction, new samples and pruning require free space. Interrupted jobs may leave staging files; inspect them only when no backup is running. A metadata check is not a full data verification.

Set `external_backup_dir` to an independently mounted filesystem (absolute path) for a second independent Restic repository. Both repositories use the same password and retention policy. A missing external mount fails the job rather than writing to the OS disk. Keep the Restic password and encrypted Vault files separately from the SSD. Existing TAR archives are not migrated or deleted automatically.

### Restore

On a replacement monitor, mount the SSD or external backup, install Restic and recover the password file from Vault (or enter the password interactively). List snapshots and verify the repository:

```bash
sudo restic -r /srv/rpi-monitor/backups/restic --password-file /opt/rpi-monitor/restic-password snapshots
sudo restic -r /srv/rpi-monitor/backups/restic --password-file /opt/rpi-monitor/restic-password check --read-data
```

Stop `rpi-monitor-backup.timer`, ensure no backup job is running, and stop `rpi-monitor.service` before replacing live data. Restore a selected snapshot into a new empty directory on a mounted disk with sufficient space:

```bash
sudo restic -r /srv/rpi-monitor/backups/restic --password-file /opt/rpi-monitor/restic-password restore SNAPSHOT_ID --target /srv/rpi-monitor/restore-test
```

Inspect the restored `prometheus`, `grafana`, `alertmanager` and (for TLS-enabled snapshots) `tls` directories. Restore `tls` to the SSD with root ownership and mode 0700, preserving its relative `current` symlink and key mode 0600. Redeploy Ansible to recreate the public certificate copy and proxy configuration before starting the stack. Older snapshots without TLS material require a new certificate. Move existing live directories aside, then move the restored directories into their original locations. Ensure ownership is 65534:65534 for Prometheus and Alertmanager and 472:472 for Grafana. Start the stack and backup timer again. Use compatible image versions and test recovery before relying on backups. For an external repository, substitute `<external_backup_dir>/rpi-monitor-restic` in the commands. Recreate configuration from the matching Git revision and Vault files; these are not included in the Restic snapshot. Before moving restored data, verify the actual directory layout under the restore target and keep the old data until the restored services and historical queries have been validated.

Raw environmental exports are not implemented in this release; TSDB backups retain original samples and can be restored into Prometheus. No guarantee of unlimited retention is made. Deployment itself still restarts the stack; scheduled backups do not.

## Alerting

Prometheus evaluates technical and per-station environmental rules. Alertmanager sends Telegram notifications including resolved alerts. SSH TCP probes measure reachability of port 22, not proof of power state. Node Exporter metrics depend on the platform. A failed Alertmanager cannot notify about its own failure. Use the Grafana dashboards and Prometheus targets page to verify all exporters.

## Architecture

![Central monitoring architecture](../docs/images/architecture.svg)

The systemd service supervises Compose and requires the SSD mount. A container exit causes the stack to restart under systemd. The dashboard screenshots should be captured from the actual installation after validation.

## TLS maintenance

See the [HTTPS and manual certificate renewal guide](../README.md#https-and-manual-certificate-renewal) for certificate fingerprints, browser exceptions, alerts and the renewal playbook. The TLS private key stays on the monitor SSD and in encrypted Restic backups.

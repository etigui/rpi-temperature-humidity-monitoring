# Waveshare driver

The upstream source files are not bundled in this archive. Extract your previously tested archive once on the controller:

```sh
tar -xzf rpi-sensor/vendor/waveshare_epd.tar.gz -C rpi-sensor/vendor
```

Keep the three Python modules and UPSTREAM_COMMIT in `waveshare_epd/` with their original license notices. Ansible copies these files directly. The archive is no longer needed after extraction.

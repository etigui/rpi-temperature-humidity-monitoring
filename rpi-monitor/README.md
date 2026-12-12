# Central monitoring server

Dedicated Raspberry Pi for Prometheus and Grafana. Deployment is planned, not yet implemented in this repository. The server scrapes each sensor station on TCP 9101; stations operate independently of the server. Use stable IPv4 addresses or DNS names, configure the sensor firewalls with the server's IPv4 address, and plan persistent storage, backups, retention and alerting.

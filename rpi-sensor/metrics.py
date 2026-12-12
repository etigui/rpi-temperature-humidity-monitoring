import time
from prometheus_client import REGISTRY, start_http_server
from prometheus_client.core import GaugeMetricFamily, CounterMetricFamily, InfoMetricFamily
import config
from common import read_json, get_hostname


class StationCollector:
    def collect(self):
        s = read_json(config.SENSOR_STATE_FILE)
        d = read_json(config.DISPLAY_STATE_FILE)
        info = InfoMetricFamily('station', 'Station information')
        info.add_metric([], {'hostname': get_hostname(), 'version': config.VERSION})
        yield info
        info = InfoMetricFamily('station_network', 'Network information')
        info.add_metric([], {'interface': config.NETWORK_INTERFACE, 'ipv4': s.get('ipv4', 'Unknown')})
        yield info
        nan = float('nan')
        t, h = s.get('temperature'), s.get('humidity')
        heartbeat = d.get('heartbeat', 0)
        gauges = {
            'ambient_temperature_celsius': nan if t is None else t,
            'ambient_humidity_ratio': nan if h is None else h / 100,
            'sensor_read_success': int(s.get('success', False)),
            'sensor_last_success_timestamp_seconds': s.get('last_success', 0),
            'sensor_last_attempt_timestamp_seconds': s.get('last_attempt', 0),
            'epaper_enabled': int(config.DISPLAY_ENABLED),
            'epaper_worker_up': int(config.DISPLAY_ENABLED and heartbeat > 0 and 0 <= time.time()-heartbeat <= config.DISPLAY_HEARTBEAT_TIMEOUT),
            'epaper_refresh_in_progress': int(d.get('refresh_in_progress', False)),
            'epaper_last_refresh_success': int(d.get('last_refresh_success', False)),
            'epaper_last_refresh_timestamp_seconds': d.get('last_refresh', 0),
            'epaper_last_refresh_duration_seconds': d.get('refresh_duration') if d.get('refresh_duration') is not None else nan,
            'epaper_worker_heartbeat_timestamp_seconds': heartbeat,
        }
        for name, value in gauges.items():
            yield GaugeMetricFamily(name, name.replace('_', ' '), value=value)
        for name, value in {
            'sensor_read_errors': s.get('read_errors_total', 0),
            'sensor_collection_failures': s.get('collection_failures_total', 0),
            'epaper_refresh': d.get('refresh_total', 0),
            'epaper_refresh_errors': d.get('refresh_errors_total', 0),
        }.items():
            yield CounterMetricFamily(name, name.replace('_', ' '), value=value)


def start_metrics_server():
    REGISTRY.register(StationCollector())
    return start_http_server(config.METRICS_PORT, addr=config.METRICS_ADDRESS)

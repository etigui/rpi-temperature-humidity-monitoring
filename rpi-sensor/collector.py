import logging
import time
import config
from common import setup_logging, get_hostname, get_ip_address, read_json, write_json
from sensor import read_sensor
from metrics import start_metrics_server


def main():
    setup_logging()
    state = read_json(config.SENSOR_STATE_FILE)
    state.update(hostname=get_hostname(), ipv4=get_ip_address(), success=False)
    write_json(config.SENSOR_STATE_FILE, state)
    start_metrics_server()
    logging.info('Exporter listening on port %d', config.METRICS_PORT)
    while True:
        start = time.monotonic()
        t, h, errors = read_sensor()
        state.update(last_attempt=time.time(), ipv4=get_ip_address(), hostname=get_hostname(), success=t is not None)
        state['read_errors_total'] = state.get('read_errors_total', 0) + errors
        if t is not None:
            state.update(temperature=t, humidity=h, last_success=time.time())
            logging.info('Temperature %.1f C | Humidity %.1f %%', t, h)
        else:
            state['collection_failures_total'] = state.get('collection_failures_total', 0) + 1
            logging.warning('Keeping last valid readings')
        write_json(config.SENSOR_STATE_FILE, state)
        time.sleep(max(0, config.SENSOR_INTERVAL - (time.monotonic()-start)))


if __name__ == '__main__':
    main()

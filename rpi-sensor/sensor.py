import logging
import time
import config


def read_sensor():
    errors = 0
    for attempt in range(config.SENSOR_RETRIES):
        try:
            t = float((config.SENSOR_PATH / 'in_temp_input').read_text()) / 1000
            h = float((config.SENSOR_PATH / 'in_humidityrelative_input').read_text()) / 1000
            if not (-40 <= t <= 80 and 0 <= h <= 100):
                raise ValueError('Invalid sensor reading')
            return t, h, errors
        except (OSError, ValueError) as exc:
            errors += 1
            logging.warning('Sensor attempt %d failed: %s', attempt + 1, exc)
            if attempt + 1 < config.SENSOR_RETRIES:
                time.sleep(config.SENSOR_RETRY_DELAY)
    return None, None, errors

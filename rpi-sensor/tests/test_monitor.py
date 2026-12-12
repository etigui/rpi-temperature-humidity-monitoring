import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import config
from common import read_json, write_json
from sensor import read_sensor
from display import refresh_reason, create_image
from metrics import StationCollector


class MonitorTests(unittest.TestCase):
    def test_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'state.json'
            write_json(p, {'temperature':21.7})
            self.assertEqual(read_json(p), {'temperature':21.7})

    def test_sensor(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/'in_temp_input').write_text('21700')
            (p/'in_humidityrelative_input').write_text('46900')
            with patch.object(config,'SENSOR_PATH',p):
                self.assertEqual(read_sensor(),(21.7,46.9,0))
                (p/'in_temp_input').unlink()
                with patch.object(config,'SENSOR_RETRIES',1):
                    self.assertEqual(read_sensor(),(None,None,1))

    def test_refresh(self):
        old={'temperature':21.7,'humidity':46.9,'ipv4':'a'}
        new=dict(old,temperature=22.0)
        self.assertIsNone(refresh_reason(new,old,119))
        self.assertIsNotNone(refresh_reason(new,old,120))
        self.assertIsNone(refresh_reason(old,old,899))
        self.assertIsNotNone(refresh_reason(old,old,900))
        self.assertIsNotNone(refresh_reason(dict(old,ipv4='b'),old,120))

    def test_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sensor.json'
            write_json(p,{'temperature':21.7,'humidity':46.9,'success':False})
            with patch.object(config,'SENSOR_STATE_FILE',p), patch.object(config,'DISPLAY_STATE_FILE',Path(tmp)/'missing'):
                samples={s.name:s.value for m in StationCollector().collect() for s in m.samples}
                self.assertEqual(samples['ambient_temperature_celsius'],21.7)
                self.assertAlmostEqual(samples['ambient_humidity_ratio'],.469)
                self.assertEqual(samples['sensor_read_success'],0)
                self.assertEqual(samples['epaper_worker_up'],0)

    def test_image(self):
        if not config.FONT_DIR.exists():
            self.skipTest('DejaVu fonts unavailable')
        self.assertEqual(create_image({'temperature':21.7,'humidity':46.9}).size,(122,250))

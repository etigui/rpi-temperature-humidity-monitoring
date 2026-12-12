import logging
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import config
from common import setup_logging, get_hostname, get_ip_address, read_json, write_json


def centered_text(draw, text, y, size, bold=False):
    while True:
        font = ImageFont.truetype(str(config.FONT_DIR / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')), size)
        if draw.textlength(text, font=font) <= config.DISPLAY_WIDTH-12 or size <= 6:
            break
        size -= 1
    l, top, r, bottom = draw.textbbox((0, 0), text, font=font)
    draw.text(((config.DISPLAY_WIDTH-(r-l))//2-l, y-top), text, font=font, fill=0)


def create_image(s):
    image = Image.new('1', (config.DISPLAY_WIDTH, config.DISPLAY_HEIGHT), 255)
    draw = ImageDraw.Draw(image)
    t, h = s.get('temperature'), s.get('humidity')
    stamp = s.get('last_success', 0)
    for text, y, size, bold in [
        (s.get('hostname', get_hostname()),9,16,True), ('TEMPERATURE',44,10,False),
        (f'{t:.1f}°C' if t is not None else '--.-°C',62,30,True), ('HUMIDITY',114,10,False),
        (f'{h:.1f}%' if h is not None else '--.-%',132,34,True), ('IP ADDRESS',181,9,False),
        (s.get('ipv4','Offline'),195,13,True), ('LAST UPDATE',224,9,False),
        (datetime.fromtimestamp(stamp).strftime('%d.%m.%y %H:%M') if stamp else 'Never',237,10,False)]:
        centered_text(draw,text,y,size,bold)
    for y in (33,102,172,215):
        draw.line((8,y,config.DISPLAY_WIDTH-9,y),fill=0)
    return image.rotate(config.DISPLAY_ROTATION, expand=True) if config.DISPLAY_ROTATION else image


def hardware_refresh(path):
    from waveshare_epd import epd2in13_V3
    with Image.open(path) as source:
        image = source.convert('1')
    epd = epd2in13_V3.EPD()
    if epd.init() not in (None,0):
        raise RuntimeError('E-paper initialization failed')
    try:
        epd.display(epd.getbuffer(image))
    finally:
        epd.sleep()


def refresh_reason(s, old, elapsed, success=True):
    if elapsed < config.DISPLAY_MIN_REFRESH_INTERVAL:
        return None
    if old is None or not success:
        return 'Initial refresh or retry'
    for key in ('ipv4','hostname'):
        if s.get(key) != old.get(key):
            return key + ' changed'
    for key, threshold in [('temperature',config.TEMPERATURE_THRESHOLD),('humidity',config.HUMIDITY_THRESHOLD)]:
        a,b = s.get(key),old.get(key)
        if (a != b if a is None or b is None else abs(a-b)+1e-9 >= threshold):
            return key + ' threshold reached'
    if elapsed >= config.DISPLAY_MAX_REFRESH_INTERVAL:
        return 'Maximum interval reached'
    return None


def main():
    setup_logging()
    if not config.DISPLAY_ENABLED:
        return
    state = read_json(config.DISPLAY_STATE_FILE)
    state.update(refresh_in_progress=False, heartbeat=time.time())
    while True:
        s = read_json(config.SENSOR_STATE_FILE)
        s.update(hostname=get_hostname(),ipv4=get_ip_address())
        last = state.get('last_attempt_monotonic')
        elapsed = float('inf') if last is None else time.monotonic()-last
        reason = refresh_reason(s,state.get('last_displayed'),elapsed,state.get('last_refresh_success',False))
        if reason:
            logging.info('Refreshing: %s',reason)
            start = time.monotonic()
            state.update(last_attempt_monotonic=start,refresh_in_progress=True,heartbeat=time.time())
            write_json(config.DISPLAY_STATE_FILE,state)
            try:
                path = config.STATE_DIR / 'display.png'
                create_image(s).save(path)
                subprocess.run([sys.executable,str(Path(__file__).resolve()),'--hardware-refresh',str(path)],check=True,timeout=config.DISPLAY_OPERATION_TIMEOUT)
                state.update(last_displayed=s,last_refresh=time.time(),refresh_duration=time.monotonic()-start,last_refresh_success=True,refresh_total=state.get('refresh_total',0)+1)
            except Exception:
                logging.exception('Display refresh failed')
                state.update(last_refresh_success=False,refresh_errors_total=state.get('refresh_errors_total',0)+1)
            finally:
                state['refresh_in_progress']=False
        state['heartbeat']=time.time()
        write_json(config.DISPLAY_STATE_FILE,state)
        time.sleep(config.DISPLAY_CHECK_INTERVAL)


if __name__ == '__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--hardware-refresh':
        hardware_refresh(sys.argv[2])
    else:
        main()

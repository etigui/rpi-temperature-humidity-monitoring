import json
import logging
import os
import socket
import subprocess
import tempfile
import config


def setup_logging():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')


def get_hostname():
    return socket.gethostname()


def get_ip_address():
    try:
        fields = subprocess.check_output(['ip', '-4', '-o', 'addr', 'show', 'dev', config.NETWORK_INTERFACE, 'scope', 'global'], text=True, timeout=3).split()
        if 'inet' in fields:
            return fields[fields.index('inet') + 1].split('/')[0]
    except (OSError, subprocess.SubprocessError):
        pass
    return 'Offline'


def read_json(path):
    try:
        data = json.loads(path.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def write_json(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
            temporary = f.name
            json.dump(data, f, allow_nan=False)
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)

"""
Shared MQTT configuration for the Smart Home hands-on exercises.

Defaults to the public HiveMQ broker. Every value can be overridden with an
environment variable, e.g. to run against a local Mosquitto broker:

    MQTT_BROKER=localhost python test1_dht_collector.py
"""
import os

# 0 - HIT course broker, 1 - public HiveMQ broker
BROKER_PROFILES = [
    {"host": "vmm1.saaintertrade.com", "port": 80,   "user": "MATZI", "password": "MATZI", "prefix": "matzi/"},
    {"host": "broker.hivemq.com",      "port": 1883, "user": "",      "password": "",      "prefix": ""},
]
nb = int(os.getenv("MQTT_PROFILE", "1"))
_profile = BROKER_PROFILES[nb]

broker_ip = os.getenv("MQTT_BROKER", _profile["host"])
broker_port = os.getenv("MQTT_PORT", str(_profile["port"]))  # kept as str for the course GUIs
port = broker_port
username = os.getenv("MQTT_USER", _profile["user"])
password = os.getenv("MQTT_PASSWORD", _profile["password"])
conn_time = 0  # 0 stands for endless

sub_topic = _profile["prefix"] + "#"
pub_topic = _profile["prefix"] + "test"

# ---- Personal namespace (keeps my topics separate from other students on the public broker)
STUDENT_TAG = "IG"                 # Ido Goldman
HOME_ID = os.getenv("HOME_ID", "IG_7970")
BASE = f"pr/home/{HOME_ID}"

DHT_TOPIC = f"{BASE}/dht/sts"      # DHT emulator publishes "Temperature: x Humidity: y"
RELAY_TOPIC = f"{BASE}/relay/sts"  # RELAY emulator listens here for JSON commands
BUTTON_TOPIC = f"{BASE}/button/sts"  # BUTTON emulator publishes presses here


def relay_command(on: bool) -> dict:
    """JSON command understood by the White-Cube RELAY (per the course manual)."""
    return {"type": "set_state", "action": "set_value", "addr": 0, "cname": "ONOFF", "value": 1 if on else 0}

"""
Hands-On 7 - push Smart Home data to ThingsBoard.

Two sources (choose with --source):
  bridge    (default) listens to the DHT and RELAY emulators on the course MQTT
            broker (HiveMQ) and forwards every reading to ThingsBoard
  simulate  generates temperature/humidity readings by itself, including a
            heat wave every few minutes so the alarm rule fires

What is sent to ThingsBoard (device MQTT API, username = device access token):
  v1/devices/me/telemetry   {"temperature": 22.4, "humidity": 75.1, "relay": 0}
  v1/devices/me/attributes  client attributes (model, location, owner, fw ...)
It also answers RPC calls from the dashboard:
  setRelay(true/false) -> forwarded as a JSON command to the RELAY emulator
  getRelay()           -> current relay state

Usage:
    export TB_TOKEN=<device access token>          # never commit the token
    python thingsboard_bridge.py                   # bridge DHT.py -> ThingsBoard
    python thingsboard_bridge.py --source simulate --interval 5
"""
import argparse
import json
import math
import os
import random
import re
import sys
import time
import urllib.request
from datetime import datetime

import paho.mqtt.client as mqtt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "HandsOn4"))
from mqtt_init import DHT_TOPIC, RELAY_TOPIC, broker_ip, broker_port, relay_command  # noqa: E402

TB_HOST = os.getenv("TB_HOST", "thingsboard.cloud")  # or demo.thingsboard.io / your own server
TB_PORT = int(os.getenv("TB_PORT", "1883"))
TELEMETRY = "v1/devices/me/telemetry"
ATTRIBUTES = "v1/devices/me/attributes"
RPC_REQUEST = "v1/devices/me/rpc/request/+"
DHT_PATTERN = re.compile(r"Temperature:\s*(-?\d+(?:\.\d+)?)\s+Humidity:\s*(-?\d+(?:\.\d+)?)")

CLIENT_ATTRIBUTES = {
    "model": "DHT22 (emulated) + relay",
    "location": "Living room",
    "owner": "Ido Goldman",
    "course": "IoT Smart City - HIT",
    "fw_version": "1.7.0",
    "temperature_unit": "C",
}


def ts():
    return datetime.now().strftime("%H:%M:%S")


class ThingsBoardBridge:
    def __init__(self, token: str, source: str, interval: float, transport: str = "mqtt"):
        self.token = token
        self.transport = transport
        self.source = source
        self.interval = interval
        self.relay = 0
        self.sent = 0

        # --- connection to ThingsBoard (the access token is the MQTT username)
        self.tb = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"IG_TB_{random.randrange(10**6)}")
        self.tb.username_pw_set(token)
        self.tb.on_connect = self.on_tb_connect
        self.tb.on_message = self.on_tb_rpc
        self.tb.reconnect_delay_set(1, 30)

        # --- connection to the emulators' broker (only in bridge mode, also used for RPC -> relay)
        self.home = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"IG_TB_home_{random.randrange(10**6)}")
        self.home.on_connect = self.on_home_connect
        self.home.on_message = self.on_home_message

    # ------------------------------------------------------------------ ThingsBoard side
    def on_tb_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            print(f"[{ts()}] ThingsBoard refused the connection: {reason_code} (check TB_TOKEN / TB_HOST)")
            return
        print(f"[{ts()}] Connected to ThingsBoard {TB_HOST}:{TB_PORT}")
        client.publish(ATTRIBUTES, json.dumps(CLIENT_ATTRIBUTES), qos=1)
        print(f"[{ts()}] attributes -> {json.dumps(CLIENT_ATTRIBUTES, ensure_ascii=False)}")
        client.subscribe(RPC_REQUEST, qos=1)

    def on_tb_rpc(self, client, userdata, msg):
        request_id = msg.topic.rsplit("/", 1)[-1]
        request = json.loads(msg.payload or b"{}")
        method, params = request.get("method"), request.get("params")
        print(f"[{ts()}] RPC <- {method}({params})")
        if method == "setRelay":
            self.set_relay(bool(params))
        response = {"relay": bool(self.relay)}
        client.publish(f"v1/devices/me/rpc/response/{request_id}", json.dumps(response), qos=1)

    def http_post(self, kind: str, data: dict):
        """ThingsBoard HTTP device API (for networks where MQTT port 1883 is blocked)."""
        url = f"https://{TB_HOST}/api/v1/{self.token}/{kind}"
        req = urllib.request.Request(url, data=json.dumps(data).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status

    def push(self, data: dict):
        data = {**data, "relay": self.relay}
        if self.transport == "http":
            self.http_post("telemetry", data)
        else:
            self.tb.publish(TELEMETRY, json.dumps(data), qos=1)
        self.sent += 1
        alarm = "  <-- above 30 °C" if data.get("temperature", 0) > 30 else ""
        print(f"[{ts()}] telemetry #{self.sent:<4} -> {json.dumps(data)}{alarm}")

    # ------------------------------------------------------------------ Smart-home side
    def on_home_connect(self, client, userdata, flags, reason_code, properties):
        print(f"[{ts()}] Connected to home broker {broker_ip}:{broker_port}")
        if self.source == "bridge":
            client.subscribe([(DHT_TOPIC, 0), (RELAY_TOPIC, 0)])
            print(f"[{ts()}] Bridging {DHT_TOPIC} + {RELAY_TOPIC} -> ThingsBoard")

    def on_home_message(self, client, userdata, msg):
        text = msg.payload.decode("utf-8", "ignore")
        if msg.topic == RELAY_TOPIC:
            try:
                value = int(json.loads(text).get("value", self.relay))
            except (ValueError, AttributeError):
                return
            if value != self.relay:  # report only real changes (our own RPC commands echo back)
                self.relay = value
                self.push({})
            return
        match = DHT_PATTERN.search(text)
        if match:
            self.push({"temperature": float(match.group(1)), "humidity": float(match.group(2))})

    def set_relay(self, on: bool):
        self.relay = int(on)
        self.home.publish(RELAY_TOPIC, json.dumps(relay_command(on)))
        print(f"[{ts()}] RELAY {'ON' if on else 'OFF'} -> {RELAY_TOPIC}")
        self.push({})

    # ------------------------------------------------------------------ main loop
    def simulated_reading(self, t: float) -> dict:
        # slow day/night wave + noise + a heat wave for 60 s every 5 minutes
        base = 24 + 2 * math.sin(t / 300)
        heat = 8 if (t % 300) > 240 else 0
        return {"temperature": round(base + heat + random.uniform(-0.4, 0.4), 1),
                "humidity": round(60 - heat + random.uniform(-2, 2), 1)}

    def run(self):
        if self.transport == "http":
            status = self.http_post("attributes", CLIENT_ATTRIBUTES)
            print(f"[{ts()}] ThingsBoard HTTP API https://{TB_HOST} - attributes sent ({status})")
            print(f"[{ts()}] attributes -> {json.dumps(CLIENT_ATTRIBUTES, ensure_ascii=False)}")
        else:
            self.tb.connect(TB_HOST, TB_PORT, keepalive=60)
            self.tb.loop_start()
        try:
            if self.source == "bridge" or self.transport == "mqtt":  # needed for bridging / RPC -> relay
                self.home.connect(broker_ip, int(broker_port), keepalive=60)
                self.home.loop_start()
        except OSError as e:
            if self.source == "bridge":
                raise
            print(f"[{ts()}] home broker not reachable ({e}) - RPC to the relay emulator disabled")
        start = time.time()
        try:
            while True:
                if self.source == "simulate":
                    self.push(self.simulated_reading(time.time() - start))
                time.sleep(self.interval)
        except KeyboardInterrupt:
            print(f"\n[{ts()}] stopped - {self.sent} telemetry messages sent")
        finally:
            self.tb.loop_stop()
            self.tb.disconnect()
            self.home.loop_stop()
            self.home.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Push Smart Home data to ThingsBoard")
    parser.add_argument("--source", choices=["bridge", "simulate"], default="bridge")
    parser.add_argument("--interval", type=float, default=5.0, help="seconds between simulated readings")
    parser.add_argument("--transport", choices=["mqtt", "http"], default="mqtt",
                        help="mqtt (port 1883, supports RPC) or http (HTTPS device API)")
    parser.add_argument("--token", default=os.getenv("TB_TOKEN"), help="device access token (or set TB_TOKEN)")
    args = parser.parse_args()
    if not args.token:
        sys.exit("Missing ThingsBoard access token: set TB_TOKEN or pass --token")
    ThingsBoardBridge(args.token, args.source, args.interval, args.transport).run()

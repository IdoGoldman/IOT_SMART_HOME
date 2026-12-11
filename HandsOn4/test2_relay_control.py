"""
Hands-On 4a - Test 2: remote control of the RELAY emulator.

Publishes JSON ON/OFF commands to the relay's topic. The RELAY emulator turns
red (ON) / gray (OFF) according to the "value" field.

Run:  python RELAY.py          (click Enable/Connect)
      python test2_relay_control.py [--cycles 3] [--interval 2]
"""
import argparse
import json
import random
import time

import paho.mqtt.client as mqtt

from mqtt_init import RELAY_TOPIC, STUDENT_TAG, broker_ip, broker_port, password, relay_command, username


def main(cycles: int, interval: float):
    client_id = f"IOT_{STUDENT_TAG}_T2_{random.randrange(10**6)}"
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=True)
    client.username_pw_set(username, password)
    client.on_connect = lambda c, u, f, rc, p: print(f"Connected to {broker_ip}:{broker_port} ({rc})")
    client.connect(broker_ip, int(broker_port), keepalive=60)
    client.loop_start()  # network loop in a background thread
    time.sleep(1)

    for i in range(1, cycles + 1):
        for state in (True, False):
            payload = json.dumps(relay_command(state))
            info = client.publish(RELAY_TOPIC, payload, qos=1)
            info.wait_for_publish()  # QoS 1 -> broker acknowledged (PUBACK)
            print(f"[cycle {i}] RELAY -> {'ON ' if state else 'OFF'}  {RELAY_TOPIC}  {payload}")
            time.sleep(interval)

    client.loop_stop()
    client.disconnect()
    print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycles", type=int, default=3)
    parser.add_argument("--interval", type=float, default=2.0)
    args = parser.parse_args()
    main(args.cycles, args.interval)

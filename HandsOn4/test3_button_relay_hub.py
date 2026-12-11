"""
Hands-On 4a - Test 3: event-driven hub - BUTTON controls RELAY.

Listens to the BUTTON emulator; every press toggles the relay state and the hub
publishes the matching JSON command to the RELAY emulator.

Run:  python BUTTON.py  and  python RELAY.py   (connect both)
      python test3_button_relay_hub.py
"""
import json
import random

import paho.mqtt.client as mqtt

from mqtt_init import BUTTON_TOPIC, RELAY_TOPIC, STUDENT_TAG, broker_ip, broker_port, password, relay_command, username


class ButtonRelayHub:
    def __init__(self):
        self.relay_on = False
        self.presses = 0
        client_id = f"IOT_{STUDENT_TAG}_T3_{random.randrange(10**6)}"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=True)
        self.client.username_pw_set(username, password)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, reason_code, properties):
        print(f"Connected to {broker_ip}:{broker_port} ({reason_code})")
        # subscribe here so the subscription is restored after any reconnect
        client.subscribe(BUTTON_TOPIC, qos=1)
        print(f"Hub ready: {BUTTON_TOPIC}  ->  {RELAY_TOPIC}")

    @staticmethod
    def is_press(payload: str) -> bool:
        try:
            return int(json.loads(payload).get("value", 0)) == 1
        except (ValueError, AttributeError):
            return '"value":1' in payload.replace(" ", "")  # original template format

    def on_message(self, client, userdata, msg):
        payload = msg.payload.decode("utf-8", "ignore")
        if not self.is_press(payload):
            print(f"Ignored: {payload}")
            return
        self.presses += 1
        self.relay_on = not self.relay_on
        command = json.dumps(relay_command(self.relay_on))
        client.publish(RELAY_TOPIC, command, qos=1)
        print(f"[press #{self.presses}] BUTTON {payload}  =>  RELAY {'ON' if self.relay_on else 'OFF'}  {command}")

    def run(self):
        self.client.connect(broker_ip, int(broker_port), keepalive=60)
        try:
            self.client.loop_forever()
        except KeyboardInterrupt:
            print("Stopping hub.")
            self.client.disconnect()


if __name__ == "__main__":
    ButtonRelayHub().run()

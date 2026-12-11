"""
Hands-On 3 - MQTT client: QoS, Clean Session, Retained messages and Last Will.

The client:
  * sets a Last Will (LWT) on its status topic before connecting,
  * subscribes to its sensor topic inside on_connect (so the subscription is
    restored after every reconnect),
  * replies to every received message with a RETAINED message on the test topic,
  * can be started with any Clean Session / QoS combination.

Use the HiveMQ web client (https://www.hivemq.com/demos/websocket-client/) to
publish to SENSOR_TOPIC and to watch TEST_TOPIC / STATUS_TOPIC.

Examples:
    python handson3_client.py --test 4                # predefined test
    python handson3_client.py --clean 0 --sub-qos 1 --pub-qos 1 --seconds 30
    python handson3_client.py --test 1 --crash        # exit without DISCONNECT -> LWT is sent
"""
import argparse
import os
import time

import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
PORT = int(os.getenv("MQTT_PORT", "1883"))

SIGNATURE = "IG"  # Ido Goldman
CLIENT_ID = f"IoT_{SIGNATURE}_HO3_7970"   # fixed ID - required for persistent (clean_session=False) sessions
SENSOR_TOPIC = f"iot/home_{SIGNATURE}/sensor_7970"
TEST_TOPIC = f"iot/home_{SIGNATURE}/test"
STATUS_TOPIC = f"iot/home_{SIGNATURE}/status"
RETAIN_MESSAGE = f"Hello, I am Ido Goldman. Client ID: {CLIENT_ID}"
LAST_WILL_MESSAGE = f"{CLIENT_ID} went offline unexpectedly (Last Will)"

# The predefined tests from the assignment: (clean_session, publish QoS, subscribe QoS)
TESTS = {
    1: (True, 0, 0),
    2: (False, 0, 0),
    3: (True, 1, 1),
    4: (False, 1, 1),
    5: (False, 0, 1),
}


class IoTClient:
    def __init__(self, *, clean_session: bool, qos_publish: int, qos_subscribe: int):
        self.qos_publish = qos_publish
        self.qos_subscribe = qos_subscribe
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=CLIENT_ID, clean_session=clean_session)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        # Last Will must be registered BEFORE connect(); it is stored by the broker
        self.client.will_set(STATUS_TOPIC, LAST_WILL_MESSAGE, qos=1, retain=True)
        print(f"Client {CLIENT_ID}: clean_session={clean_session}, pub QoS={qos_publish}, sub QoS={qos_subscribe}")

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code != 0:
            print(f"Connection failed: {reason_code}")
            return
        # session_present=True means the broker kept our old session (only possible with clean_session=False)
        print(f"Connected to {BROKER}. session_present={flags.session_present}")
        client.publish(STATUS_TOPIC, f"{CLIENT_ID} online", qos=1, retain=True)
        client.subscribe(SENSOR_TOPIC, qos=self.qos_subscribe)
        print(f"Subscribed to {SENSOR_TOPIC} (QoS {self.qos_subscribe})")

    def on_message(self, client, userdata, message):
        print(f"<- {message.topic} | QoS {message.qos} | retained={message.retain} | {message.payload.decode()}")
        client.publish(TEST_TOPIC, RETAIN_MESSAGE, qos=self.qos_publish, retain=True)
        print(f"-> {TEST_TOPIC} (retained, QoS {self.qos_publish}): {RETAIN_MESSAGE}")

    def on_disconnect(self, client, userdata, flags, reason_code, properties):
        print(f"Disconnected ({reason_code})")

    def run(self, seconds: int, crash: bool = False):
        self.client.connect(BROKER, PORT, keepalive=10)
        self.client.loop_start()
        time.sleep(seconds)
        if crash:
            # drop the TCP connection without sending DISCONNECT -> broker publishes the Last Will
            print("Simulating a crash (no DISCONNECT packet)...")
            self.client.loop_stop()
            self.client.socket().close()
            os._exit(0)
        self.client.publish(STATUS_TOPIC, f"{CLIENT_ID} offline (clean disconnect)", qos=1, retain=True)
        self.client.disconnect()  # clean disconnect -> Last Will is NOT sent
        self.client.loop_stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hands-On 3 MQTT client")
    parser.add_argument("--test", type=int, choices=TESTS.keys(), help="run one of the predefined tests")
    parser.add_argument("--clean", type=int, choices=[0, 1], default=1)
    parser.add_argument("--pub-qos", type=int, choices=[0, 1, 2], default=0)
    parser.add_argument("--sub-qos", type=int, choices=[0, 1, 2], default=0)
    parser.add_argument("--seconds", type=int, default=15)
    parser.add_argument("--crash", action="store_true", help="exit without DISCONNECT to trigger the Last Will")
    args = parser.parse_args()

    if args.test:
        clean, pub_qos, sub_qos = TESTS[args.test]
        print(f"===== TEST {args.test} =====")
    else:
        clean, pub_qos, sub_qos = bool(args.clean), args.pub_qos, args.sub_qos
    IoTClient(clean_session=clean, qos_publish=pub_qos, qos_subscribe=sub_qos).run(args.seconds, args.crash)

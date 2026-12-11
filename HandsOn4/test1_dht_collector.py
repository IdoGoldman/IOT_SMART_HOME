"""
Hands-On 4a - Test 1: collect data from the DHT (temperature & humidity) emulator.

Subscribes to the DHT topic, parses N samples ("Temperature: 22.4 Humidity: 75.1"),
then saves them to CSV/Excel and draws a graph of both curves.

Run:  python DHT.py            (click Enable/Connect)
      python test1_dht_collector.py [--samples 20]
"""
import argparse
import os
import random
import re
from datetime import datetime

import paho.mqtt.client as mqtt

from mqtt_init import DHT_TOPIC, STUDENT_TAG, broker_ip, broker_port, password, username

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output")
PATTERN = re.compile(r"Temperature:\s*(-?\d+(?:\.\d+)?)\s+Humidity:\s*(-?\d+(?:\.\d+)?)")


class DhtCollector:
    def __init__(self, samples: int):
        self.samples = samples
        self.records = []
        client_id = f"IOT_{STUDENT_TAG}_T1_{random.randrange(10**6)}"
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=True)
        self.client.username_pw_set(username, password)
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print(f"Connected to {broker_ip}:{broker_port}")
            client.subscribe(DHT_TOPIC, qos=0)
            print(f"Subscribed to '{DHT_TOPIC}' - waiting for {self.samples} samples...")
        else:
            print(f"Connection failed: {reason_code}")

    def on_message(self, client, userdata, msg):
        payload = msg.payload.decode("utf-8", "ignore")
        match = PATTERN.search(payload)
        if not match:
            print(f"Skipping unparsable message: {payload!r}")
            return
        temp, hum = float(match.group(1)), float(match.group(2))
        self.records.append({"time": datetime.now().strftime("%H:%M:%S"), "temperature": temp, "humidity": hum})
        print(f"[{len(self.records):2d}/{self.samples}] Temperature: {temp:5.1f} °C | Humidity: {hum:5.1f} %")
        if len(self.records) >= self.samples:
            print("All samples collected - disconnecting.")
            client.disconnect()

    def run(self):
        self.client.connect(broker_ip, int(broker_port), keepalive=60)
        self.client.loop_forever()  # returns after disconnect()

    def save(self):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import pandas as pd

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        df = pd.DataFrame(self.records)
        df.index = df.index + 1
        df.to_csv(os.path.join(OUTPUT_DIR, "dht_samples.csv"), index_label="sample")
        df.to_excel(os.path.join(OUTPUT_DIR, "dht_samples.xlsx"), index_label="sample")

        fig, ax_t = plt.subplots(figsize=(10, 5))
        ax_h = ax_t.twinx()  # two y-axes: temperature and humidity have different ranges
        ax_t.plot(df.index, df["temperature"], color="tab:red", marker="o", label="Temperature (°C)")
        ax_h.plot(df.index, df["humidity"], color="tab:blue", marker="s", label="Humidity (%)")
        ax_t.set_xlabel("Sample #")
        ax_t.set_ylabel("Temperature (°C)", color="tab:red")
        ax_h.set_ylabel("Humidity (%)", color="tab:blue")
        ax_t.set_xticks(df.index)
        ax_t.grid(alpha=0.3)
        ax_t.set_title(f"DHT emulator - {len(df)} samples  |  "
                       f"T avg {df['temperature'].mean():.2f} °C, H avg {df['humidity'].mean():.2f} %")
        lines = ax_t.get_lines() + ax_h.get_lines()
        ax_t.legend(lines, [l.get_label() for l in lines], loc="upper left")
        fig.tight_layout()
        path = os.path.join(OUTPUT_DIR, "DHT_Curves.png")
        fig.savefig(path, dpi=120)
        print("Saved output/DHT_Curves.png, output/dht_samples.csv, output/dht_samples.xlsx")
        print(df.describe().loc[["mean", "min", "max"]].round(2).to_string())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--samples", type=int, default=20)
    args = parser.parse_args()
    collector = DhtCollector(args.samples)
    collector.run()
    collector.save()

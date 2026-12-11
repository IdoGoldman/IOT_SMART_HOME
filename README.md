# IOT_SMART_HOME

Hands-on assignments for the course **Software Development for IoT Systems in a Smart City Environment** (HIT).
**Author:** Ido Goldman

A small smart home built on MQTT: a temperature/humidity sensor (DHT), a push button and a relay are
emulated with PyQt5 apps. Python clients collect the data, control the devices, react to events
and push everything to a ThingsBoard dashboard.

```
            ┌──────────┐  "Temperature: 22.4 Humidity: 75.1"      ┌───────────────────────┐
            │  DHT.py  │ ───────────────────────────────────────▶ │                       │
            └──────────┘                                          │                       │
            ┌──────────┐  {"event":"pressed","value":1}           │      MQTT broker      │
            │BUTTON.py │ ───────────────────────────────────────▶ │  (broker.hivemq.com)  │
            └──────────┘                                          │                       │
            ┌──────────┐  {"type":"set_state",...,"value":1}      │                       │
            │ RELAY.py │ ◀─────────────────────────────────────── │                       │
            └──────────┘                                          └──────────┬────────────┘
                                                                             │
          Hands-On 4: collectors / controller / hub     Hands-On 6: MonitorGUI (alarm → relay)
                                                                             │
                                                     Hands-On 7: thingsboard_bridge.py ──▶ ThingsBoard
```

| Folder | Assignment | What's inside |
|---|---|---|
| [`HandsOn3`](HandsOn3) | Assignment #1 | MQTT client with QoS / Clean Session / Retain / Last Will + an automated experiment covering all 16 combinations |
| [`HandsOn4`](HandsOn4) | Assignment #2 | Test 1 – DHT data collection + graph, Test 2 – relay remote control, Test 3 – button → relay hub |
| [`HandsOn6`](HandsOn6) | Assignment #3 | PyQt5 Monitor GUI with an automatic temperature alarm (popup + relay, with hysteresis) |
| [`HandsOn7`](HandsOn7) | Assignment #4 | Bridge that pushes telemetry and attributes to ThingsBoard, with RPC control of the relay |

## Quick start

```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

All scripts use the public HiveMQ broker by default. To use another broker (a local Mosquitto, for example):

```bash
MQTT_BROKER=localhost python HandsOn4/test1_dht_collector.py
```

Topics are kept under a personal namespace (`pr/home/IG_7970/...`), configured in `mqtt_init.py`
(`HOME_ID`), so they don't clash with other students on the public broker.

## Notes
* Uses `paho-mqtt` 2.x (`CallbackAPIVersion.VERSION2`).
* No secrets in the repo: the ThingsBoard access token is read from the `TB_TOKEN` environment variable.

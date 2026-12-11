# Hands-On 4a: Smart Home emulators over MQTT

## Files
| File | Purpose |
|---|---|
| `DHT.py`, `RELAY.py`, `BUTTON.py` | Course PyQt5 device emulators (with small fixes below) |
| `mqtt_init.py` | Broker settings and topics (overridable with environment variables) |
| `test1_dht_collector.py` | **Test 1**: collects 20 DHT samples, saves CSV/Excel and draws `output/DHT_Curves.png` |
| `test2_relay_control.py` | **Test 2**: sends JSON ON/OFF commands to the relay (QoS 1, waits for PUBACK) |
| `test3_button_relay_hub.py` | **Test 3**: hub that toggles the relay on every button press |

## Running
```bash
python DHT.py      # click Enable/Connect
python test1_dht_collector.py --samples 20

python RELAY.py    # click Enable/Connect
python test2_relay_control.py --cycles 3 --interval 2

python BUTTON.py   # plus RELAY.py, connect both
python test3_button_relay_hub.py      # press the button: relay toggles ON/OFF
```

## Changes to the course emulators
* **RELAY** sets its state from the `value` field of the JSON command. The template just toggled on every message, so two ON commands in a row turned it OFF. The GUI is now updated through a Qt signal (thread-safe).
* **DHT**: new *Heat offset* field to raise the temperature (used to test the alarms in Hands-On 6/7).
* **BUTTON** publishes valid JSON: `{"event": "pressed", "value": 1}`.
* Host field accepts host names (the template's IP input mask rejected `broker.hivemq.com`), fixed client-ID setter and `CONNECTED` flag bugs.

## Results
![Test 1](screenshots/test1_dht_collector.png)
![Graph](output/DHT_Curves.png)
![Test 3](screenshots/test3_button_press1.png)

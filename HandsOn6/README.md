# Hands-On 6: Monitor GUI with automatic temperature alarm

`MonitorGUI.py` is the course PyQt5 template (Connect / Publish / Subscribe docks) plus my addition,
a **Temperature Alarm** dock that runs the logic automatically:

| Condition | Action |
|---|---|
| temperature **> 30.0 °C** (alarm ON threshold) | relay **ON** command (JSON) + popup alarm, **once** per event |
| temperature **< 28.0 °C** (alarm OFF threshold) | relay **OFF** command, alarm cleared |

* **Hysteresis (30/28 °C):** no relay flapping and no new popup on every message while it stays hot. The template version sent ON and opened a popup on *every* sample above 30.
* **Thread safety:** paho callbacks run in the network thread, so every message is passed to the Qt thread with a `pyqtSignal`. The popup is non-modal, so data keeps flowing while it is open.
* Both thresholds can be changed at runtime from the GUI. The dock shows live temperature, humidity, alarm and relay state, and an event log.

## Running
```bash
python DHT.py        # Enable/Connect
python RELAY.py      # Enable/Connect
python MonitorGUI.py # Connect -> Subscribe
```
To trigger the alarm, set **Heat offset** in the DHT emulator to ~9 °C. Set it back to 0 and the relay turns OFF.

## Screenshots
| Normal | Alarm | Back to normal |
|---|---|---|
| ![](screenshots/1_normal.png) | ![](screenshots/2_alarm.png) | ![](screenshots/3_back_to_normal.png) |

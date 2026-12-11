# Hands-On 7: ThingsBoard dashboard

`thingsboard_bridge.py` pushes the smart-home data to ThingsBoard through the device MQTT API.

| Direction | Topic | Content |
|---|---|---|
| → ThingsBoard | `v1/devices/me/telemetry` | `{"temperature": 22.4, "humidity": 75.1, "relay": 0}` |
| → ThingsBoard | `v1/devices/me/attributes` | client attributes: model, location, owner, fw_version… |
| ← ThingsBoard | `v1/devices/me/rpc/request/+` | `setRelay(true/false)`, `getRelay()` from a dashboard switch |

Two sources (and two transports: `--transport mqtt` (default, port 1883, supports RPC) or `--transport http` (HTTPS device API, for networks that block 1883)):
* `--source bridge` (default): forwards the readings of `HandsOn4/DHT.py` and the relay state from the MQTT broker.
* `--source simulate`: generates readings by itself, with a heat wave (~32 °C) for 1 minute every 5 minutes, so the alarm rule fires.

## ThingsBoard setup
1. Sign in at [thingsboard.cloud](https://thingsboard.cloud) (or `demo.thingsboard.io`).
2. **Device profiles → +**: name it `Smart Home DHT`.
3. **Devices → +**: name it `IG-LivingRoom-DHT` with the profile above. Open it, then **Copy access token**.
4. **Alarms → Alarm rules → Add alarm rule** (ThingsBoard 4.4; older versions: inside the device profile):
   * Alarm type `High Temperature`, entity: device profile `Smart Home DHT`, argument `temperature` (latest telemetry)
   * Trigger: `temperature greater than 30`, severity **Critical**. Clear: `temperature less than 28`
5. Run:
   ```bash
   export TB_TOKEN=<access token>          # Windows PowerShell: $env:TB_TOKEN="<token>"
   export TB_HOST=thingsboard.cloud        # or demo.thingsboard.io
   python thingsboard_bridge.py --source simulate --interval 5
   ```
6. **Dashboards → +** `Smart Home - Ido Goldman`: value cards (temperature / humidity / relay), thermometer,
   time-series chart, alarms table and an attributes card. Optional: a *Single Switch* (RPC `setRelay` / `getRelay`).
7. The device's **Attributes** tab (Client attributes) shows the attributes the bridge sent.

## Screenshots
![Dashboard](screenshots/dashboard.jpg)
| Devices | Alarm rule | Attributes |
|---|---|---|
| ![](screenshots/devices.jpg) | ![](screenshots/alarm_rule_detail.jpg) | ![](screenshots/device_attributes.jpg) |

> The token is a device credential: never commit it. Use only the `TB_TOKEN` environment variable.

End-to-end run (DHT -> Monitor GUI -> RELAY -> bridge -> ThingsBoard Cloud):

![Terminal](screenshots/terminal_bridge.png)

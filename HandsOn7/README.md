# Hands-On 7: ThingsBoard dashboard

`thingsboard_bridge.py` pushes the smart-home data to ThingsBoard through the device MQTT API.

| Direction | Topic | Content |
|---|---|---|
| → ThingsBoard | `v1/devices/me/telemetry` | `{"temperature": 22.4, "humidity": 75.1, "relay": 0}` |
| → ThingsBoard | `v1/devices/me/attributes` | client attributes: model, location, owner, fw_version… |
| ← ThingsBoard | `v1/devices/me/rpc/request/+` | `setRelay(true/false)`, `getRelay()` from a dashboard switch |

Two sources:
* `--source bridge` (default): forwards the readings of `HandsOn4/DHT.py` and the relay state from the MQTT broker.
* `--source simulate`: generates readings by itself, with a heat wave (~32 °C) for 1 minute every 5 minutes, so the alarm rule fires.

## ThingsBoard setup
1. Sign in at [thingsboard.cloud](https://thingsboard.cloud) (or `demo.thingsboard.io`).
2. **Device profiles → +**: name it `Smart Home DHT`. Under **Alarm rules → Add alarm rule**:
   * Alarm type `High Temperature`, *Create* condition `temperature > 30`, severity **Critical**
   * *Clear* condition `temperature < 28`
3. **Devices → +**: name it `IG-LivingRoom-DHT` with the profile above. Open it, then **Copy access token**.
4. Run:
   ```bash
   export TB_TOKEN=<access token>          # Windows PowerShell: $env:TB_TOKEN="<token>"
   export TB_HOST=thingsboard.cloud        # or demo.thingsboard.io
   python thingsboard_bridge.py --source simulate --interval 5
   ```
5. **Dashboards → +** `Smart Home - Ido Goldman`, then add widgets:
   * *Time series chart*: `temperature`, `humidity`
   * *Analog gauge / Thermometer*: `temperature`
   * *Alarms table*: device `IG-LivingRoom-DHT`
   * *Switch control* (RPC): set value method `setRelay`, get value method `getRelay`
6. In the device's **Attributes** tab (Client attributes) you can see the attributes the bridge sent.

> The token is a device credential: never commit it. Use only the `TB_TOKEN` environment variable.

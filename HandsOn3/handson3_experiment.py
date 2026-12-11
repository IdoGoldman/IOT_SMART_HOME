"""
Hands-On 3 - automated experiment for the 16-row results table.

Question: "Is a message that was published while the subscriber was OFFLINE
always received when the subscriber comes back?"

For every combination of  Clean Session x Retain x Subscribe QoS x Publish QoS:
  1. subscriber connects (fixed client ID), subscribes with <sub QoS>, disconnects
  2. publisher sends ONE message with <pub QoS> and <retain> while subscriber is offline
  3. subscriber reconnects with the same Clean Session flag and waits
       mode A - re-subscribes in on_connect (normal paho practice, as in handson3_client.py)
       mode B - does NOT re-subscribe (relies only on the session stored in the broker)
  4. clean-up: retained message cleared, persistent session wiped

Every combination uses its own topic, so tests cannot influence each other.

    python handson3_experiment.py                 # HiveMQ
    MQTT_BROKER=localhost python handson3_experiment.py
"""
import csv
import os
import threading
import time
import uuid

import paho.mqtt.client as mqtt

BROKER = os.getenv("MQTT_BROKER", "broker.hivemq.com")
PORT = int(os.getenv("MQTT_PORT", "1883"))
WAIT = float(os.getenv("WAIT", "2.0"))
RUN_ID = uuid.uuid4().hex[:6]
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")


def new_client(client_id, clean):
    return mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=clean)


def connect_and_wait(client):
    ready = threading.Event()
    client.on_connect = lambda c, u, f, rc, p: ready.set()
    client.connect(BROKER, PORT, keepalive=30)
    client.loop_start()
    if not ready.wait(5):
        raise RuntimeError("connect timeout")


def stop(client):
    client.disconnect()
    client.loop_stop()


def run_case(idx, clean, retain, sub_qos, pub_qos, resubscribe):
    topic = f"iot/home_IG/ho3/{RUN_ID}/{idx}{'A' if resubscribe else 'B'}"
    sub_id = f"IoT_IG_HO3_{RUN_ID}_{idx}{'A' if resubscribe else 'B'}"
    payload = f"offline-msg #{idx} (CS={clean}, R={retain}, subQoS={sub_qos}, pubQoS={pub_qos})"

    # 1. first connection: create the subscription, then go offline
    sub = new_client(sub_id, clean)
    subscribed = threading.Event()
    sub.on_subscribe = lambda c, u, mid, rc, p: subscribed.set()
    connect_and_wait(sub)
    sub.subscribe(topic, qos=sub_qos)
    subscribed.wait(5)
    stop(sub)

    # 2. publish while the subscriber is offline
    pub = new_client(f"IoT_IG_HO3_pub_{RUN_ID}_{idx}", True)
    connect_and_wait(pub)
    pub.publish(topic, payload, qos=pub_qos, retain=retain).wait_for_publish(5)
    stop(pub)

    # 3. reconnect and listen
    received = []
    sub = new_client(sub_id, clean)
    sub.on_message = lambda c, u, m: received.append((m.qos, bool(m.retain)))
    session = {}

    def on_connect(c, u, flags, rc, p):
        session["present"] = flags.session_present
        if resubscribe:
            c.subscribe(topic, qos=sub_qos)

    sub.on_connect = on_connect
    sub.connect(BROKER, PORT, keepalive=30)
    sub.loop_start()
    time.sleep(WAIT)
    stop(sub)

    # 4. clean-up: clear retained message + wipe the persistent session
    pub = new_client(f"IoT_IG_HO3_clr_{RUN_ID}_{idx}", True)
    connect_and_wait(pub)
    pub.publish(topic, b"", qos=1, retain=True).wait_for_publish(5)
    stop(pub)
    wipe = new_client(sub_id, True)
    connect_and_wait(wipe)
    stop(wipe)

    return {
        "received": bool(received),
        "copies": len(received),
        "how": ", ".join(("retained" if r else "queued") + f"/QoS{q}" for q, r in received) or "-",
        "session_present": session.get("present"),
    }


def main():
    combos = [(cs, r, sq, pq) for r in (False, True) for cs in (True, False) for sq in (0, 1) for pq in (0, 1)]
    rows = []
    print(f"Broker {BROKER}:{PORT}  run {RUN_ID}\n")
    print(f"{'#':>2} {'Clean':6} {'Retain':6} {'SubQoS':6} {'PubQoS':6} | {'A: re-subscribe':28} | B: no re-subscribe")
    for i, (cs, r, sq, pq) in enumerate(combos, 1):
        a = run_case(i, cs, r, sq, pq, resubscribe=True)
        b = run_case(i, cs, r, sq, pq, resubscribe=False)
        rows.append({"#": i, "clean_session": cs, "retain": r, "sub_qos": sq, "pub_qos": pq,
                     "A_received": a["received"], "A_how": a["how"],
                     "B_received": b["received"], "B_how": b["how"],
                     "session_present": a["session_present"]})
        fmt = lambda x: ("YES " if x["received"] else "no  ") + x["how"]
        print(f"{i:>2} {str(cs):6} {str(r):6} {sq:^6} {pq:^6} | {fmt(a):28} | {fmt(b)}")

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "results.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(OUT_DIR, "results.md"), "w") as f:
        f.write(f"Broker: `{BROKER}` - run `{RUN_ID}`\n\n")
        f.write("| # | Clean Session | Retain | Sub QoS | Pub QoS | Received (re-subscribe) | How | Received (no re-subscribe) | How |\n")
        f.write("|---|---|---|---|---|---|---|---|---|\n")
        for x in rows:
            f.write(f"| {x['#']} | {x['clean_session']} | {x['retain']} | {x['sub_qos']} | {x['pub_qos']} | "
                    f"{'YES' if x['A_received'] else 'no'} | {x['A_how']} | "
                    f"{'YES' if x['B_received'] else 'no'} | {x['B_how']} |\n")
    print(f"\nSaved results/results.csv and results/results.md")


if __name__ == "__main__":
    main()

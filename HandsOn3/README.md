# Hands-On 3: MQTT QoS, Clean Session, Retain and Last Will

## Files
| File | Purpose |
|---|---|
| `handson3_client.py` | The assignment client: Last Will, subscription in `on_connect`, retained reply on every message, the 5 predefined tests |
| `handson3_experiment.py` | Automated experiment: all **16** combinations of Clean Session × Retain × Sub QoS × Pub QoS |
| `results/` | Experiment output (`results.md`, `results.csv`) and logs of the client demo |
| `screenshots/` | Terminal screenshots |

## Running
```bash
python handson3_client.py --test 4                 # predefined tests 1-5
python handson3_client.py --test 1 --crash         # drop the connection -> broker publishes the Last Will
python handson3_experiment.py                      # 16 combinations, ~1.5 minutes
```
Watch the topics with the [HiveMQ web client](https://www.hivemq.com/demos/websocket-client/) by subscribing to `iot/home_IG/#`.

## Experiment
*"A message is published while the subscriber is **offline**. Does it receive the message when it reconnects?"*

1. The subscriber connects with a fixed client ID, subscribes with *Sub QoS* and disconnects.
2. The publisher sends one message with *Pub QoS* and the *Retain* flag.
3. The subscriber reconnects with the same Clean Session flag.
   **A**: subscribes again in `on_connect` (as the assignment client does). **B**: does not subscribe again.
4. Clean-up: the retained message is cleared and the stored session is wiped. Each case uses its own topic.

| # | Clean Session | Retain | Sub QoS | Pub QoS | A: re-subscribe | B: no re-subscribe |
|---|---|---|---|---|---|---|
| 1-7 | any except (False, 1, 1) | False | | | no | no |
| 8 | False | False | 1 | 1 | **YES** (queued) | **YES** (queued) |
| 9-15 | any | True | | | **YES** (retained) | no |
| 16 | False | True | 1 | 1 | **YES ×2** (queued + retained) | **YES** (queued) |

The full table is in [`results/results.md`](results/results.md).

## Conclusions
* **Offline queueing requires all three:** a persistent session (`clean_session=False`) **and** QoS ≥ 1 on the subscription **and** on the publish. The broker queues for the session only messages whose effective QoS (min(pub, sub)) is ≥ 1.
* **Retain** stores only the *last* message on a topic and sends it on every new **SUBSCRIBE**, whatever the session or QoS. It is delivered with QoS = min(pub, sub).
* **Re-subscribing after reconnect** matters for retained messages: a client that only relies on its stored session (B) does not get the retained copy.
* **Case 16:** with re-subscribe the message arrives **twice**, once from the session queue and once as the retained message. The application must be idempotent or deduplicate.
* **Last Will** is published by the broker only when the connection drops without a DISCONNECT packet (`--crash`), not on a clean disconnect.

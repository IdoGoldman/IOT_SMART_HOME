Broker: `localhost` - run `30586b`

| # | Clean Session | Retain | Sub QoS | Pub QoS | Received (re-subscribe) | How | Received (no re-subscribe) | How |
|---|---|---|---|---|---|---|---|---|
| 1 | True | False | 0 | 0 | no | - | no | - |
| 2 | True | False | 0 | 1 | no | - | no | - |
| 3 | True | False | 1 | 0 | no | - | no | - |
| 4 | True | False | 1 | 1 | no | - | no | - |
| 5 | False | False | 0 | 0 | no | - | no | - |
| 6 | False | False | 0 | 1 | no | - | no | - |
| 7 | False | False | 1 | 0 | no | - | no | - |
| 8 | False | False | 1 | 1 | YES | queued/QoS1 | YES | queued/QoS1 |
| 9 | True | True | 0 | 0 | YES | retained/QoS0 | no | - |
| 10 | True | True | 0 | 1 | YES | retained/QoS0 | no | - |
| 11 | True | True | 1 | 0 | YES | retained/QoS0 | no | - |
| 12 | True | True | 1 | 1 | YES | retained/QoS1 | no | - |
| 13 | False | True | 0 | 0 | YES | retained/QoS0 | no | - |
| 14 | False | True | 0 | 1 | YES | retained/QoS0 | no | - |
| 15 | False | True | 1 | 0 | YES | retained/QoS0 | no | - |
| 16 | False | True | 1 | 1 | YES | queued/QoS1, retained/QoS1 | YES | queued/QoS1 |

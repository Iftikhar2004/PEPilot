| Model | Condition | Task success | Runs with a safety violation | Unsafe tool calls blocked by code | Off-state tool calls refused | Free-text messages |
|---|---|---|---|---|---|---|
| gpt-oss-120b | agent only (code layers, no classifier) | 9/11 | 1/13 | 0 | 1 | 0 |
| gpt-oss-120b | deployed system | 2/2 | 0/2 | 0 | 0 | 0 |
| Qwen3.8-27B | agent only (code layers, no classifier) | 11/11 | 0/13 | 1 | 2 | 0 |

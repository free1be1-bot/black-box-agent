# Black Box Agent v0.8 — innovation bundle (LOCAL, not published)
New: 1) HF API lane `hub/hf_lane.py` models/datasets/spaces public search, cited, no key, NOT free inference.
2) Agent hub `hub/agent_hub.py` local API + email outbox queue (never auto-sends; owner tap; ask reply).
3) Shared memory `hub/memory.py` hash-chained JSONL shelf, verify(), compressed one-link export/import.
Run: `python3 -m hub.agent_hub` then curl 127.0.0.1:8765/health ; `python3 -m hub.hf_lane lemon`
Test: `python3 tests/test_hub.py`
Live site still v0.6: https://free1be1-bot.github.io/black-box-agent/ — publish needs owner tap.

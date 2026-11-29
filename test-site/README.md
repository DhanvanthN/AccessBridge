# AccessBridge controlled test website

Serves HTML with **intentional** accessibility defects for scanner verification.

## Run locally

```bash
python test-site/server.py --port 8765
```

- `http://127.0.0.1:8765/` — defective page (missing lang/title, image-alt, label, contrast, button-name)
- `http://127.0.0.1:8765/clean` — minimal control page
- `/redirect-private` — 302 to loopback (SSRF redirect test)
- `/redirect-metadata` — 302 to cloud metadata IP

**Note:** Scanning `127.0.0.1` requires `SCAN_ALLOW_PRIVATE_TARGETS=true` (enabled in test/development only).
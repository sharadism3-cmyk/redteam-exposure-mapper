#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR="${1:-lab_target}"
OUT_DIR="${2:-lab_reports}"
mkdir -p "$OUT_DIR"
OUT_FILE="$OUT_DIR/snapshot.json"

WORLD_WRITABLE="$(find "$TARGET_DIR" -type f -perm -0002 2>/dev/null || true)"
SUID_BINS="$(find /usr/bin /bin -type f -perm -4000 2>/dev/null | head -n 30 || true)"
ENV_FLAGS="$(grep -rnE --exclude-dir=.git '(DEBUG=true|API_KEY=|SECRET=|TOKEN=|PASSWORD=)' "$TARGET_DIR" 2>/dev/null || true)"

if command -v ss >/dev/null 2>&1; then
  LISTENERS="$(ss -tuln 2>/dev/null | head -n 30 || true)"
else
  LISTENERS="ss unavailable in container"
fi

python3 - <<'PY' "$OUT_FILE" "$TARGET_DIR" "$WORLD_WRITABLE" "$SUID_BINS" "$ENV_FLAGS" "$LISTENERS"
import datetime, json, sys

out_file, target_dir, ww, suid, env_flags, listeners = sys.argv[1:]
lines = lambda s: [x for x in s.splitlines() if x.strip()]

data = {
    "generated_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "target_dir": target_dir,
    "world_writable_files": lines(ww),
    "suid_binaries": lines(suid),
    "config_exposure_hits": lines(env_flags),
    "listeners_raw": listeners,
}
with open(out_file, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
print(f"[+] Saved {out_file}")
PY
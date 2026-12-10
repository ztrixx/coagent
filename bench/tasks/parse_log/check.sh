test -f report.json || { echo "нет report.json"; exit 1; }
python - <<'PY'
import json
d = json.load(open("report.json"))
assert d.get("ERROR") == 3, f"ERROR={d.get('ERROR')}"
assert d.get("WARN") == 2, f"WARN={d.get('WARN')}"
assert d.get("INFO") == 3, f"INFO={d.get('INFO')}"
PY

test -f avg.json || { echo "нет avg.json"; exit 1; }
python - <<'PY'
import json
d = json.load(open("avg.json"))
assert abs(d["alice"] - 85.0) < 0.05, d
assert abs(d["bob"] - 70.0) < 0.05, d
assert abs(d["carol"] - 100.0) < 0.05, d
PY

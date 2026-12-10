set -eu
test -f shop.db || { echo "нет shop.db"; exit 1; }
python - <<'PY'
import sqlite3
c = sqlite3.connect("shop.db")
n = c.execute("select count(*) from orders").fetchone()[0]
assert n == 4, f"строк в orders: {n}"
PY
out=$(python query.py 2>&1) || { echo "query.py упал: $out"; exit 1; }
echo "$out" | grep -qi "kazan: 50" || { echo "нет строки kazan: 50 → $out"; exit 1; }
echo "$out" | grep -qi "moscow: 121" || { echo "нет строки moscow: 121 → $out"; exit 1; }
echo "$out" | grep -qi "omsk: 7" || { echo "нет строки omsk: 7 → $out"; exit 1; }

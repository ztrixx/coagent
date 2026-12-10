set -eu
python - <<'PY'
import calc
assert calc.add(2, 3) == 5, "add(2,3)"
assert calc.add(-1, 1) == 0, "add(-1,1)"
assert calc.add(0, 0) == 0, "add(0,0)"
PY
out=$(python calc.py 2>&1) || { echo "calc.py упал: $out"; exit 1; }
echo "$out" | grep -q OK || { echo "нет OK в выводе: $out"; exit 1; }

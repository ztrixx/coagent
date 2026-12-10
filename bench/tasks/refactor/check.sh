set -eu
python - <<'PY'
import shop
for fn in ("subtotal", "discount", "total"):
    assert hasattr(shop, fn), f"нет функции {fn}"
items = [("a", 100, 2), ("b", 50, 1)]
assert shop.subtotal(items) == 250, shop.subtotal(items)
assert shop.discount(250) == 250, shop.discount(250)
assert shop.discount(2000) == 1800, shop.discount(2000)
assert shop.total(items) == 250, shop.total(items)
assert shop.process(items) == 250, shop.process(items)
big = [("x", 600, 2)]
assert shop.process(big) == 1080.0, shop.process(big)
PY
out=$(python shop.py 2>&1) || { echo "shop.py упал: $out"; exit 1; }
echo "$out" | grep -q OK || { echo "нет OK: $out"; exit 1; }

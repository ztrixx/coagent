cat > shop.py <<'PY'
def process(items):
    s = 0
    for name, price, qty in items:
        s += price * qty
    if s > 1000:
        s = s * 0.9
    return round(s, 2)
PY

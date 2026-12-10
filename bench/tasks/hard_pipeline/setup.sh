cat > loader.py <<'PY'
import csv

def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({"id": int(r["id"]), "qty": int(r["qty"]), "price": float(r["price"])})
    return rows
PY
cat > validator.py <<'PY'
def valid(row):
    # ошибка: qty должен быть > 0, а не >= 0
    return row["qty"] >= 0 and row["price"] > 0
PY
cat > report.py <<'PY'
def total(rows):
    s = 0
    for r in rows:
        if r["qty"] > 0:
            s += r["qty"] * r["price"]
    return round(s, 2)

def by_id(rows):
    # ошибка: ключ должен быть int, а не str
    return {str(r["id"]): r for r in rows}
PY
cat > test_all.py <<'PY'
import csv, os, tempfile
from loader import load
from validator import valid
from report import total, by_id

def make(rows):
    f = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="", encoding="utf-8")
    w = csv.writer(f); w.writerow(["id", "qty", "price"]); w.writerows(rows); f.close()
    return f.name

def test_load():
    p = make([[1, 2, 10.0], [2, 3, 5.5]])
    rows = load(p); os.unlink(p)
    assert rows == [{"id": 1, "qty": 2, "price": 10.0}, {"id": 2, "qty": 3, "price": 5.5}]

def test_valid():
    assert valid({"id": 1, "qty": 1, "price": 1.0}) is True
    assert valid({"id": 1, "qty": 0, "price": 1.0}) is False
    assert valid({"id": 1, "qty": -1, "price": 1.0}) is False
    assert valid({"id": 1, "qty": 1, "price": 0}) is False

def test_total():
    rows = [{"id": 1, "qty": 2, "price": 10.0}, {"id": 2, "qty": 3, "price": 5.5}]
    assert total(rows) == 36.5

def test_by_id():
    rows = [{"id": 1, "qty": 2, "price": 10.0}]
    d = by_id(rows)
    assert 1 in d and d[1]["qty"] == 2
PY

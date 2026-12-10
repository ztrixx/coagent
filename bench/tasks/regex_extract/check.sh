test -f found.json || { echo "нет found.json"; exit 1; }
python - <<'PY'
import json
d = json.load(open("found.json"))
urls, emails = d.get("urls", []), d.get("emails", [])
assert len(urls) == 3, f"urls={urls}"
assert len(emails) == 2, f"emails={emails}"
assert "https://example.com/page?a=1" in urls, urls
assert "admin@example.com" in emails, emails
PY

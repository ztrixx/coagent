test -f cli.py || { echo "нет cli.py"; exit 1; }
out=$(python cli.py stats nums.txt 2>&1) || { echo "rc!=0 на nums: $out"; exit 1; }
echo "$out" | grep -q "n=4" || { echo "нет n=4: $out"; exit 1; }
echo "$out" | grep -q "mean=2.5" || { echo "нет mean=2.5: $out"; exit 1; }
echo "$out" | grep -q "max=4" || { echo "нет max=4: $out"; exit 1; }
j=$(python cli.py stats nums.txt --json 2>&1) || { echo "json rc!=0: $j"; exit 1; }
echo "$j" | python -c "import json,sys; d=json.load(sys.stdin); assert d['n']==4 and abs(d['mean']-2.5)<0.01 and d['max']==4" || { echo "json неверный: $j"; exit 1; }
python cli.py stats empty.txt >/dev/null 2>err1; test $? -eq 2 || { echo "empty: rc!=2"; exit 1; }
grep -qi empty err1 || { echo "empty: нет 'empty' в stderr"; exit 1; }
python cli.py stats nope.txt >/dev/null 2>err2; test $? -eq 2 || { echo "nofile: rc!=2"; exit 1; }
grep -qi "no file" err2 || { echo "nofile: нет 'no file'"; exit 1; }
python cli.py stats bad.txt >/dev/null 2>err3; test $? -eq 2 || { echo "bad: rc!=2"; exit 1; }
grep -qi "bad line" err3 || { echo "bad: нет 'bad line'"; exit 1; }

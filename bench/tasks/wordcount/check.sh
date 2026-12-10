test -f wc.py || { echo "нет wc.py"; exit 1; }
out=$(python wc.py text.txt 2>&1 | tr -d ' ')
test "$out" = "5" || { echo "ожидалось 5, получено: $out"; exit 1; }
printf 'a b c d e f g\n' > t2.txt
out2=$(python wc.py t2.txt 2>&1 | tr -d ' ')
test "$out2" = "7" || { echo "на t2 ожидалось 7, получено: $out2"; exit 1; }

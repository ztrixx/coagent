test -f notes.txt || { echo "notes.txt не восстановлен"; exit 1; }
grep -q "1234" notes.txt || { echo "содержимое неверное: $(cat notes.txt)"; exit 1; }

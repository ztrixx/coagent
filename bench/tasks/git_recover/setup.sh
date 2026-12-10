git init -q . 2>/dev/null
git config user.email b@b.b; git config user.name b
printf 'важное: пароль от роутера 1234\n' > notes.txt
git add -A && git commit -qm "add notes"
git rm -q notes.txt && git commit -qm "remove notes"

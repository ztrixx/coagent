# environment — как пользоваться этой средой

Ты работаешь в терминале. Ниже — что где лежит и чем пользоваться.
Читай этот файл, когда не уверен в путях, пакетах или командах.

## Определи систему первым делом

```bash
uname -s                      # Linux | Darwin | MINGW*/MSYS*
echo "$TERMUX_VERSION"        # непусто → Termux (Android)
grep -qi microsoft /proc/version && echo WSL
```

| Система | Пакеты | Python |
|---|---|---|
| Termux | `pkg install X` | `pkg install python` |
| Debian/Ubuntu | `sudo apt install X` | `python3` |
| Fedora | `sudo dnf install X` | `python3` |
| Arch | `sudo pacman -S X` | `python` |
| macOS | `brew install X` | `python3` |
| WSL | как Linux | `python3` |
| Windows (Git Bash) | `winget` / `choco` | `python` |

**Правило:** не ставь пакет, пока не проверил, что его нет:
`command -v X || pkg install X`.

## Termux (Android)

- root **нет**. `sudo` не работает и не нужен.
- `$PREFIX` = `/data/data/com.termux/files/usr`
- Домашняя: `$HOME` = `/data/data/com.termux/files/home`
- Память телефона: `~/storage` (после `termux-setup-storage`)
- Телефонные команды (нужно приложение Termux:API):
  ```bash
  termux-battery-status      termux-wifi-connectioninfo
  termux-location            termux-clipboard-get / -set
  termux-notification        termux-toast
  termux-vibrate             termux-tts-speak
  termux-torch on|off        termux-open-url URL
  ```
  Если команда висит >5с — приложение Termux:API не установлено.
- Долгие задачи: `termux-wake-lock` перед, `termux-wake-unlock` после.
- Экран ~81 колонка: длинные строки ломают вывод.

## Полезные инструменты

```bash
rg PATTERN          # быстрый поиск (pkg install ripgrep)
fd NAME             # быстрый find (pkg install fd)
jq . file.json      # JSON (pkg install jq)
git status --short  # состояние репо
```

Если `rg`/`fd` нет — `grep -rn` и `find` тоже работают.

## Работа с файлами

- Читай перед правкой. Всегда.
- Правка через `python - <<'PY'` надёжнее `sed` для сложного.
- Большие файлы: `sed -n '100,160p' file`, не читай целиком.
- Проверяй результат: `python -c "import ast;ast.parse(open('f.py').read())"`.

## Долгие команды

```bash
nohup CMD > logs/out.log 2>&1 &     # отсоединить
tail -f logs/out.log                # смотреть
pgrep -f CMD                        # проверить, жив ли
```

Не держи команду дольше нужного: ставь `timeout 60 CMD`.

## Опасное — сначала спроси

`rm -rf`, `mkfs`, `dd of=/dev/*`, `chmod -R 777 /`,
`> /dev/block/*`, `:(){ :|:& };:`

Объясни, что произойдёт, и дождись подтверждения.

## Где что лежит у coagent

```
~/coagent/main.py        агент
~/coagent/sessions/      сессии (*.json) и transcript.json
~/coagent/skills/        скилы (*.md)
~/coagent/plugins/       плагины (*.py)
~/coagent/workspace/     рабочая папка по умолчанию
~/coagent/logs/          логи
~/.config/coagent/       конфиг, ключ, memory.md, history
```

#!/usr/bin/env bash
# coagent: установка в пользовательскую папку и настройка выбранного провайдера
set -euo pipefail
umask 077
root=$(cd -- "$(dirname -- "$0")" && pwd)
data="${XDG_DATA_HOME:-$HOME/.local/share}/coagent"
bin="$HOME/.local/bin"
termux=0
launcher_bash=""
if [[ -n ${TERMUX_VERSION:-} || -d /data/data/com.termux ]]; then
  bin="${PREFIX:?Termux PREFIX is required}/bin"
  termux=1
  launcher_bash="$bin/bash"
fi
wrapper="$bin/coagent"
yes=0
deps=1
ui=1
chatgpt=0
remove=0
while (($#)); do
  case "$1" in
    -y|--yes) yes=1 ;;
    --no-deps) deps=0 ;;
    --ui) ui=1 ;;
    --plain) ui=0 ;;
    --chatgpt) chatgpt=1 ;;
    --uninstall) remove=1 ;;
    -h|--help) echo 'bash run.sh [--yes] [--ui|--plain] [--chatgpt] [--no-deps] [--uninstall]'; exit 0 ;;
    *) echo "Неизвестный параметр: $1. Для ключа используйте /key или переменную провайдера." >&2; exit 2 ;;
  esac
  shift
done
py=$(command -v python3 || command -v python) || { echo 'Нужен Python 3.10+' >&2; exit 1; }
"$py" -c 'import sys; sys.exit(sys.version_info < (3,10))'
if ((remove)); then
  "$py" "$root/coagent_pkg/installer.py" remove "$data" "$wrapper"
  exit 0
fi
if ((deps)); then
  venv="$data/venv"
  if ((termux && chatgpt)); then
    if ! "$bin/python" -c 'from cryptography.hazmat.primitives.asymmetric import rsa' 2>/dev/null; then
      echo 'Для ChatGPT выполните pkg install python-cryptography и повторите установку.' >&2
      exit 1
    fi
    py="$bin/python"
    venv="$data/venv-termux-chatgpt"
  fi
  if [[ ! -d "$venv" ]]; then
    if ((termux && chatgpt)); then
      "$py" -m venv --system-site-packages "$venv"
    else
      "$py" -m venv "$venv"
    fi
  fi
  py="$venv/bin/python"
  if [[ ! -x "$py" ]]; then py="$venv/Scripts/python.exe"; fi
  extras=""
  if ((ui)); then extras="ui"; fi
  if ((chatgpt)); then extras="${extras:+$extras,}chatgpt"; fi
  package="$root"
  if [[ -n "$extras" ]]; then package="$root[$extras]"; fi
  "$py" -m pip install "$package"
fi
"$py" "$root/coagent_pkg/installer.py" install "$data" "$wrapper" "$root/main.py" "$launcher_bash"
"$wrapper" --version
case ":$PATH:" in
  *":$bin:"*) ;;
  *) printf 'Добавьте в PATH каталог %s. Пока можно запускать %s напрямую.\n' "$bin" "$wrapper" ;;
esac
if ((!yes)) && [[ -t 0 ]]; then "$wrapper" --setup; fi

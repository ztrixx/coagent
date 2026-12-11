# Установка и обновление coagent

[English](installation.md) · [Русский](installation.ru.md) · [简体中文](installation.zh-CN.md)

## Требования по платформам

| Платформа | Оболочка и зависимости |
| --- | --- |
| Linux | Установи Bash, Git, Python 3.10+ и модуль venv через пакетный менеджер. На Debian и Ubuntu подойдёт `sudo apt install bash git python3 python3-venv`. |
| macOS | Используй системный Bash и Python 3.10+. Через Homebrew зависимости ставятся командой `brew install python git`. Вне виртуального окружения запускай `python3`. |
| Windows | Установи [Git for Windows](https://gitforwindows.org/) и [Python 3.10+](https://www.python.org/downloads/windows/). Добавь Python в PATH при установке. Команды для Windows выполняются в **Git Bash**. |
| WSL | Открой Bash внутри своего Linux-дистрибутива и установи Python и Git там. Для Ubuntu в WSL подойдут пакеты из строки Linux. Храни репозиторий в домашней папке дистрибутива. |
| Termux | В Termux запусти `pkg install bash git python`. Храни репозиторий под `$HOME`, где приложения Termux могут запускать файлы. |

## Получи исходники

```bash
git clone https://github.com/ztrixx/coagent.git
cd coagent
```

Если GitHub просит авторизацию, войди аккаунтом с доступом. Если скачал ZIP с GitHub, распакуй его и перейди в распакованную папку. Дальнейшая установка одинакова.

## Linux, macOS и WSL

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
coagent --about
coagent
```

Можно также запустить `bash run.sh --yes`. Установщик создаёт Bash-обёртку `~/.local/bin/coagent`. Добавь каталог в PATH, если установщик сообщит, что его там нет.

## Windows с Git Bash

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -e '.[ui]'
coagent --about
coagent
```

Проверь Bash командой `command -v bash`. Если используешь WSL, выполни шаги для WSL в Linux-терминале и создай отдельное виртуальное окружение там.

## Termux

```bash
bash run.sh --yes
coagent --about
coagent
```

Обёртка устанавливается в `$PREFIX/bin`. Для входа через ChatGPT нужен нативный пакет криптографии и дополнительная зависимость coagent.

```bash
pkg install python-cryptography
bash run.sh --yes --chatgpt
```

## Подключи модель

- **API-ключ.** Запусти `coagent --setup` или выбери провайдера через `/connect` и введи ключ через `/key`.
- **Локальная модель.** Запусти Ollama или LM Studio, затем выбери `/connect ollama` или `/connect lmstudio`. Через `/model` выбери доступную модель. Локальный сервер на loopback может работать без ключа.
- **Аккаунт ChatGPT.** На компьютере выполни `python -m pip install -e '.[ui,chatgpt]'` в активном окружении. В Termux используй команды выше. В coagent введи `/connect chatgpt new`, отправь Ctrl+D и заверши вход в браузере.

## Обновление через GitHub

В клонированном репозитории выполни `git pull --ff-only`. Если устанавливал через `pip install -e`, активируй прежнее виртуальное окружение и повтори команду установки, чтобы обновить зависимости. Если ставил через `run.sh`, повтори установку с теми же параметрами. ZIP из GitHub распаковывай в отдельную папку. Чтобы найти каталог старых данных, используй `coagent --about`. Через `COAGENT_DATA_DIR` можно указать этот каталог новой копии.

[Руководство](usage.md) · [На главную](../README.ru.md)

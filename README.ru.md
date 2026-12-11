# coagent

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

coagent — терминальный кодинг-агент для **Linux, macOS, Windows, WSL и Android через Termux**. Через Bash он изучает проекты, редактирует файлы и запускает тесты. Переписка, заметки по проекту и результаты команд хранятся локально. Можно подключить облачный API, локальную модель или подходящий аккаунт ChatGPT.

## Быстрый старт

Нужны **Python 3.10+**, **Git** и **Bash**. В [инструкции по установке](docs/installation.ru.md) собраны требования и команды для каждой платформы.

```bash
git clone https://github.com/ztrixx/coagent.git
cd coagent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
coagent
```

Команды выше рассчитаны на Bash в Linux, macOS и WSL. В Git Bash на Windows окружение активируется через `source .venv/Scripts/activate`. Для Termux есть отдельный раздел установки. Если GitHub просит войти, используй аккаунт с доступом к репозиторию.

При первом запуске выбери рабочую папку. Команда `/connect` покажет провайдеров, а `coagent --setup` откроет мастер настройки API-ключа. В редакторе Enter добавляет строку, Ctrl+D отправляет черновик или команду.

## Документация

- [Установка и обновление через GitHub](docs/installation.ru.md)
- [Руководство и команды](docs/usage.md)
- [Настройки](docs/config.md) · [Скилы](docs/skills.md) · [Плагины](docs/plugins.md)
- [Разработка и тесты](CONTRIBUTING.md) · [Журнал изменений](CHANGELOG.md)

## Платформы и проверки

GitHub Actions запускает тесты на Ubuntu, macOS и Windows. Терминальный тест Termux также проходит на Linux с временным окружением, похожим на Termux. Полный сценарий Android проверяется на устройстве. Актуальные результаты видны в [GitHub Actions](https://github.com/ztrixx/coagent/actions/workflows/tests.yml).

Лицензия [MIT](LICENSE).

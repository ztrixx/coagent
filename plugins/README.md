# Плагины coagent

Плагин — это Python-файл в `~/coagent/plugins/` (или
`~/.config/coagent/plugins/`), который добавляет агенту **новые тулы**.

## Минимальный плагин

```python
# plugins/weather.py
def register(tool):
    @tool("weather", "Погода в городе (wttr.in)",
          {"city": {"type": "string"}}, ["city"])
    def weather(city):
        import subprocess
        r = subprocess.run(["curl", "-s", f"wttr.in/{city}?format=3"],
                           capture_output=True, text=True, timeout=20)
        return r.stdout.strip() or "нет данных"
```

## Правила

- Файл **обязан** определить `register(tool)`.
- `tool` — декоратор из харнесса, сигнатура:
  `tool(name, description, params, required, danger=False, needs=None)`
- `params` — JSON Schema свойств, `required` — список обязательных.
- `danger=True` → вызов спросит подтверждение (если не `--yolo`).
- `needs="curl"` → тул скрыт, если команды нет в PATH.
- Файлы на `_` (например `_draft.py`) не загружаются.
- Ошибка в плагине не роняет агент — печатается предупреждение.

## Проверка

```bash
coagent --new          # при старте: «плагины: weather(weather)»
```

Внутри агента: `/plugins` — список загруженных тулов.

## Идеи для плагинов

| Плагин | Что даёт |
|---|---|
| `weather` | погода через wttr.in |
| `git_smart` | коммит с автогенерируемым сообщением |
| `notes` | быстрые заметки в `~/coagent/notes/` |
| `translate` | перевод через публичный API |
| `screenshot` | скриншот экрана (Termux:API) |
| `ocr` | распознать текст с картинки |

Плагин можно писать прямо из агента: он создаст файл,
перезапустится и тул появится.

# Конфиг

Файл: `~/.config/coagent/arena.json`
(или `$XDG_CONFIG_HOME/coagent/arena.json`)

На POSIX новый конфиг записывается атомарно с правами `0600`. Менять можно вручную —
агент перечитывает при старте. Команды внутри агента
(`/model`, `/theme`, `/effort`, …) пишут сюда же.

## Поля

| Поле | По умолчанию | Смысл |
|---|---|---|
| `api_key` | `""` | ключ API |
| `base_url` | `https://api.arena.ai/v1` | любой OpenAI-совместимый `/v1` |
| `key_env` | `ARENA_API_KEY` | переменная окружения с ключом |
| `provider` | `arena` | `arena` или `openai` |
| `model` | `coding-router-preview` | ID модели |
| `profile` | `default` | активный профиль |
| `profiles` | `{}` | `{имя: {api_key, model, agent_name}}` |
| `effort` | `auto` | `auto` `minimal` `low` `medium` `high` |
| `temperature` | `0.3` | `null` — не отправлять |
| `theme` | `aurora` | оформление |
| `yolo` | `false` | устаревшее поле. Для текущего процесса используйте `-y` |
| `max_steps` | `25` | жёсткий максимум шагов генерации на запрос пользователя |
| `show_think` | `false` | показывать рассуждения |
| `buzz` | `true` | вибро/уведомление после долгих задач |
| `anim` | `true` | анимация запуска |
| `extra_prompt` | `""` | добавка к системному промпту |
| `agent_name` | `coagent` | имя агента |
| `efforts` | `{}` | `{модель: усилие}` |
| `max_tokens` | `8192` | лимит ответа |
| `budgets` | `{}` | `{провайдер: $}` |
| `budget_since` | `{}` | `{провайдер: дата}` |
| `prices` | `{}` | `{модель: [вход, выход]}` $ за 1M |
| `tool_mode` | `freehand` | `freehand` (1 bash) или `full` |

## Провайдеры

По умолчанию Arena.ai. Любой OpenAI-совместимый API:

```
/provider                       список пресетов
/provider openai                OpenAI
/provider deepseek              DeepSeek
/provider openrouter            OpenRouter
/provider groq                  Groq
/provider ollama                локальный Ollama
/provider lmstudio              локальный LM Studio
/provider https://host/v1 MY_KEY_ENV   свой адрес и переменная
```

Пресеты: `arena` `openai` `deepseek` `openrouter` `groq`
`ollama` `lmstudio`.

## Ключ API

Источники ключа, по приоритету:

1. переменная из `key_env` (по умолчанию `ARENA_API_KEY`)
2. `api_key` в конфиге

При активации профиля загружается его настройка ключа и адреса. Смена адреса сбрасывает текущие модель и записанный ключ. Для custom endpoint можно указать отдельную переменную.

Ввести внутри агента: `/key` (ввод скрыт).

## Другие файлы

```
~/.config/coagent/arena.json    конфиг
~/.config/coagent/memory.md     долгая память
~/.config/coagent/history       история ввода (prompt_toolkit)
~/.config/coagent/usage.json    учёт токенов и расходов
~/.config/coagent/skills/       свои скилы
~/.config/coagent/plugins/      свои плагины
```

## Пример

```json
{
  "api_key": "sk-...",
  "model": "deepseek-v4p1-flash-1017",
  "effort": "medium",
  "theme": "matrix",
  "max_steps": 40,
  "tool_mode": "freehand",
  "budgets": {"arena": 5.0},
  "prices": {"deepseek-v4p1-flash-1017": [0.14, 0.28]}
}
```

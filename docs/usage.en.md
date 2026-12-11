# Use coagent

[English](usage.en.md) · [Русский](usage.md) · [简体中文](usage.zh-CN.md)

## Start a session

Choose a [platform installation](installation.md), then run `coagent` from an activated virtual environment or use the installed launcher. Choose a workspace and connect a model. The workspace is where Bash commands run and where coagent looks for recent sessions and project notes.

```bash
coagent --about
coagent -C ./my-project --new
coagent --sessions
coagent --resume ID
coagent "List the files in this project"
```

| Option | Behavior |
| --- | --- |
| `-C PATH` | Start with a particular workspace. |
| `-m ID` | Choose a model for this launch. |
| `--base-url URL` | Use a compatible API endpoint. |
| `--key-env VAR` | Read an API key from the named variable. |
| `--protocol chat\|responses\|anthropic` | Select the API protocol. |
| `--no-save` | Use temporary session files and clean them up on normal exit. |
| `-y` | Enable full tool permissions until this process exits. |
| `--help` | Show the complete command-line reference. |

## Enter and review text

Enter inserts a newline and Ctrl+D submits the draft. A terminal that supports bracketed paste delivers pasted text as a single edit. In the optional editor, Alt+V folds a multiline paste. In script mode, a prompt argument or the complete stdin stream is sent as one message.

## Connect a provider

| Command | Behavior |
| --- | --- |
| `/connect` | List providers and supported protocol modes. |
| `/connect refresh` | Refresh compatible entries from models.dev. |
| `/connect URL ENV PROTOCOL` | Add a custom endpoint with an API-key environment variable and a protocol. |
| `/key` and `/model` | Set the active provider's key and choose a model. |
| `/connect chatgpt new` | Authorize use of an eligible ChatGPT plan through the browser. |
| `/connect chatgpt reauth` and `/connect chatgpt signout` | Reauthorize or revoke the current ChatGPT connection. |

The optional ChatGPT dependency is covered in the [installation guide](installation.md). Remote endpoints require HTTPS. Loopback HTTP is available for local models.

## Workspaces, history, and memory

- `/workspace` chooses a project. `/history` displays the conversation, and `/history tools` includes tool calls and results.
- `/continue` resumes an interrupted turn using saved tool results. `/compact SUMMARY` updates the model's working context while preserving the visible conversation.
- `/memory` lists project notes. Use `/memory search QUERY`, `/memory add TEXT`, `/memory edit ID TEXT`, and `/memory delete ID` to manage them.
- `/settings` and `/theme` configure colors, animation, and notifications. `/changes` shows Git changes observed during the turn, and `/changes diff` shows the diff when available.

Session files and tool logs are stored locally. `coagent --about` shows which checkout or installation owns the data directory. The configuration directory defaults to `~/.config/coagent` and follows `XDG_CONFIG_HOME` when set. `COAGENT_DATA_DIR` can select a different directory for sessions and logs.

## Permissions and extensions

`/permissions ask` asks for approval before tool execution. `/permissions full` gives tools the current user's permissions for the process. Bash can access files outside the workspace in this mode. On Linux, `/permissions workspace` requires working Bubblewrap and runs Bash in a workspace sandbox with networking disabled.

`/plugins` lists available Python plugins. `/plugins enable PATH` displays the proposed source and records the approved version for the next launch. Plugin code runs with your user account's permissions.

`/update PATH` verifies a selected local checkout and starts it in the current session. `/update rollback` switches back to the prior version. For routine Git updates, see the [installation guide](installation.md).

[Back to the project](../README.md)

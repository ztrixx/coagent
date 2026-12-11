# Install and update coagent

[English](installation.md) · [Русский](installation.ru.md) · [简体中文](installation.zh-CN.md)

## Prerequisites

| Platform | Shell and prerequisites |
| --- | --- |
| Linux | Install Bash, Git, Python 3.10+, and the Python venv component from your distribution. On Debian or Ubuntu, run `sudo apt install bash git python3 python3-venv`. |
| macOS | Use the system Bash and Python 3.10+. With Homebrew, run `brew install python git`. Use `python3` outside the virtual environment. |
| Windows | Install [Git for Windows](https://gitforwindows.org/) and [Python 3.10+](https://www.python.org/downloads/windows/). Add Python to PATH during installation. Run the Windows commands below in **Git Bash**. |
| WSL | Open Bash inside your Linux distribution and install Python and Git there. For Ubuntu under WSL, use the Linux packages above. Keep the checkout in the distribution's home directory. |
| Termux | In Termux, run `pkg install bash git python`. Keep the checkout under `$HOME`, where Termux can run files. |

## Get the source

```bash
git clone https://github.com/ztrixx/coagent.git
cd coagent
```

Authenticate with an account that can read the repository if GitHub prompts you. If you downloaded a ZIP from GitHub, extract it and go to the extracted directory. Installing from source works with either copy.

## Linux, macOS, and WSL

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
coagent --about
coagent
```

`bash run.sh --yes` is also available. It installs a Bash launcher at `~/.local/bin/coagent`. Add that directory to PATH if the installer says it is missing.

## Windows with Git Bash

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -e '.[ui]'
coagent --about
coagent
```

Use `command -v bash` to confirm Bash is available. If you choose WSL, follow the WSL instructions from the Linux shell instead of sharing the Windows virtual environment.

## Termux

```bash
bash run.sh --yes
coagent --about
coagent
```

The launcher is installed under `$PREFIX/bin`. For ChatGPT account sign-in, install the native crypto package and the optional integration.

```bash
pkg install python-cryptography
bash run.sh --yes --chatgpt
```

## Connect a model

- **API key.** Start `coagent --setup`, or choose a provider using `/connect` and set its key using `/key`.
- **Local model.** Start Ollama or LM Studio, then use `/connect ollama` or `/connect lmstudio`. Use `/model` to select an available model. A loopback endpoint can run without a key.
- **ChatGPT account.** On desktop, install `python -m pip install -e '.[ui,chatgpt]'` in the active virtual environment. On Termux, use the commands above. In coagent, enter `/connect chatgpt new` and submit with Ctrl+D. Complete the sign-in in your browser.

## Update through GitHub

From a Git checkout, run `git pull --ff-only`. For an editable install, reactivate its virtual environment and rerun the same `pip install -e` command to pick up dependency changes. For an installation managed by `run.sh`, rerun the installer with the same options. Keep GitHub ZIP downloads in a separate location when replacing an older copy. Before moving between copies, use `coagent --about` to find your data directory and use `COAGENT_DATA_DIR` if you need both copies to read the same sessions.

[User guide](usage.en.md) · [Back to the project](../README.md)

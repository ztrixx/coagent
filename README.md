# coagent

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

coagent is a terminal coding agent for **Linux, macOS, Windows, WSL, and Android via Termux**. It uses Bash to inspect projects, edit files, and run tests. Conversations, project notes, and tool results are stored locally. You can connect a hosted API, a local model, or an eligible ChatGPT account.

## Get started

You need **Python 3.10+**, **Git**, and **Bash**. See the [platform installation guide](docs/installation.md) for prerequisites and the Windows and Termux setup.

```bash
git clone https://github.com/ztrixx/coagent.git
cd coagent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
coagent
```

The block above is for Bash on Linux, macOS, and WSL. Git Bash on Windows uses `source .venv/Scripts/activate`. Termux has its own installer instructions. If GitHub asks for authentication, use an account with access to the repository.

On first launch, choose a workspace. Enter `/connect` to see providers, or use `coagent --setup` for the API-key setup wizard. In the editor, Enter inserts a newline and Ctrl+D submits the draft or command.

## Documentation

- [Installation and updates from GitHub](docs/installation.md)
- [User guide and command reference](docs/usage.en.md)
- [Contributing and tests](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

## Platform status

GitHub Actions runs the test suite on Ubuntu, macOS, and Windows. The Termux terminal smoke test also runs on Linux with a temporary Termux-style prefix. A physical Android device is needed to verify the complete Termux experience. See the [latest workflow runs](https://github.com/ztrixx/coagent/actions/workflows/tests.yml) for current results.

Licensed under [MIT](LICENSE).

# 安装和更新 coagent

[English](installation.md) · [Русский](installation.ru.md) · [简体中文](installation.zh-CN.md)

## 系统要求

| 平台 | Shell 和依赖 |
| --- | --- |
| Linux | 通过发行版的包管理器安装 Bash、Git、Python 3.10 或更高版本以及 venv。在 Debian 或 Ubuntu 上运行 `sudo apt install bash git python3 python3-venv`。 |
| macOS | 使用系统自带的 Bash 和 Python 3.10 或更高版本。使用 Homebrew 时，运行 `brew install python git`。在虚拟环境外使用 `python3`。 |
| Windows | 安装 [Git for Windows](https://gitforwindows.org/) 和 [Python 3.10 或更高版本](https://www.python.org/downloads/windows/)。安装 Python 时将其加入 PATH。请在 **Git Bash** 中执行下方的 Windows 命令。 |
| WSL | 在 Linux 发行版内打开 Bash 并安装 Python 和 Git。在 Ubuntu 上可以使用 Linux 一栏中的命令。将仓库放在该发行版的主目录中。 |
| Termux | 在 Termux 中运行 `pkg install bash git python`。将仓库放在 `$HOME` 下，以便 Termux 能执行文件。 |

## 获取源代码

```bash
git clone https://github.com/ztrixx/coagent.git
cd coagent
```

如果 GitHub 要求进行身份验证，请使用有仓库读取权限的账号。如果使用从 GitHub 下载的 ZIP，解压后进入源代码目录即可。

## Linux、macOS 和 WSL

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
coagent --about
coagent
```

也可以运行 `bash run.sh --yes`。安装脚本会在 `~/.local/bin/coagent` 创建启动脚本。如果提示该目录不在 PATH 中，请将其加入 PATH。

## Windows 上的 Git Bash

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -e '.[ui]'
coagent --about
coagent
```

使用 `command -v bash` 检查 Bash 是否可用。如果选择 WSL，请在 Linux 终端中按 WSL 的方式建立独立的虚拟环境。

## Termux

```bash
bash run.sh --yes
coagent --about
coagent
```

启动脚本安装在 `$PREFIX/bin` 下。使用 ChatGPT 账号登录时，安装 Termux 原生加密包和可选依赖。

```bash
pkg install python-cryptography
bash run.sh --yes --chatgpt
```

## 连接模型

- **API 密钥。** 运行 `coagent --setup`，或者用 `/connect` 选择服务商，再用 `/key` 输入密钥。
- **本地模型。** 启动 Ollama 或 LM Studio，然后输入 `/connect ollama` 或 `/connect lmstudio`。用 `/model` 选择可用模型。仅监听回环地址的服务可配置为无需密钥。
- **ChatGPT 账号。** 在桌面平台的虚拟环境中运行 `python -m pip install -e '.[ui,chatgpt]'`。Termux 请使用上面的命令。在 coagent 中输入 `/connect chatgpt new`，按 Ctrl+D 提交，然后在浏览器中完成登录。

## 通过 GitHub 更新

在克隆得到的仓库中运行 `git pull --ff-only`。使用可编辑安装时，重新激活原来的虚拟环境，并再次执行原先的 `pip install -e` 命令以更新依赖。通过 `run.sh` 安装时，请使用相同选项重新运行安装脚本。将新下载的 ZIP 解压到独立目录。使用 `coagent --about` 查看旧版本的数据目录，必要时通过 `COAGENT_DATA_DIR` 让新版本读取同一批会话。

[用户指南](usage.zh-CN.md) · [返回项目首页](../README.zh-CN.md)

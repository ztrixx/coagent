# coagent

[English](README.md) · [Русский](README.ru.md) · [简体中文](README.zh-CN.md)

coagent 是一个终端编程助手，面向 **Linux、macOS、Windows、WSL 和 Android（通过 Termux）**。它使用 Bash 查看项目、编辑文件和运行测试。聊天记录、项目笔记和工具执行结果保存在本地。你可以连接云端 API、本地模型或符合条件的 ChatGPT 账号。

## 快速开始

需要 **Python 3.10 或更高版本**、**Git** 和 **Bash**。各平台的依赖安装方法见[安装指南](docs/installation.zh-CN.md)。

```bash
git clone https://github.com/ztrixx/coagent.git
cd coagent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[ui]'
coagent
```

上述命令适用于 Linux、macOS 和 WSL 的 Bash。Windows 用户请在 Git Bash 中使用 `source .venv/Scripts/activate`，Termux 用户请参阅安装指南中的对应章节。如果 GitHub 提示验证身份，请使用有仓库访问权限的账号。

首次启动时选择工作区。输入 `/connect` 可查看服务商，也可以运行 `coagent --setup` 打开 API 密钥配置向导。在编辑器中，Enter 换行，Ctrl+D 提交草稿或命令。

## 文档

- [安装及通过 GitHub 更新](docs/installation.zh-CN.md)
- [用户指南和命令参考](docs/usage.zh-CN.md)
- [贡献与测试指南（俄语）](CONTRIBUTING.md)
- [更新日志（俄语）](CHANGELOG.md)

## 平台测试

GitHub Actions 在 Ubuntu、macOS 和 Windows 上运行测试。Termux 终端冒烟测试也会在 Linux 中使用临时的 Termux 风格目录运行。验证完整的 Android 使用流程需要实体设备。当前结果可见 [GitHub Actions](https://github.com/ztrixx/coagent/actions/workflows/tests.yml)。

许可协议为 [MIT](LICENSE)。

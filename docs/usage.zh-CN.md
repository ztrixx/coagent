# 使用 coagent

[English](usage.en.md) · [Русский](usage.md) · [简体中文](usage.zh-CN.md)

## 启动会话

完成[平台安装](installation.zh-CN.md)后，在已激活的虚拟环境中运行 `coagent`，也可以使用安装脚本生成的启动命令。选择工作区并连接模型。Bash 命令在工作区中运行，coagent 也会在这里查找最近的会话和项目笔记。

```bash
coagent --about
coagent -C ./my-project --new
coagent --sessions
coagent --resume ID
coagent "列出项目中的文件"
```

| 选项 | 作用 |
| --- | --- |
| `-C PATH` | 指定启动时使用的工作区。 |
| `-m ID` | 指定本次启动使用的模型。 |
| `--base-url URL` | 指定兼容的 API 地址。 |
| `--key-env VAR` | 从指定环境变量读取 API 密钥。 |
| `--protocol chat\|responses\|anthropic` | 选择 API 协议。 |
| `--no-save` | 使用临时会话文件，正常退出时清理。 |
| `-y` | 在当前进程运行期间启用完整工具权限。 |
| `--help` | 查看完整的命令行参考。 |

## 输入和检查文本

Enter 换行，Ctrl+D 提交草稿。支持括号粘贴的终端会把粘贴内容作为一次编辑插入。安装可选编辑器后，可以按 Alt+V 折叠多行粘贴。在脚本中，可以传入一个提示词参数，也可以通过标准输入发送整条消息。

## 连接服务商

| 命令 | 作用 |
| --- | --- |
| `/connect` | 查看服务商和可选的协议。 |
| `/connect refresh` | 从 models.dev 刷新兼容条目。 |
| `/connect URL ENV PROTOCOL` | 添加自定义地址，指定存放密钥的环境变量和协议。 |
| `/key` 和 `/model` | 设置当前服务商的密钥并选择模型。 |
| `/connect chatgpt new` | 在浏览器中授权使用符合条件的 ChatGPT 方案。 |
| `/connect chatgpt reauth` 和 `/connect chatgpt signout` | 重新授权或撤销当前的 ChatGPT 连接。 |

ChatGPT 登录所需的可选依赖见[安装指南](installation.zh-CN.md)。远程地址必须使用 HTTPS。本地模型可以使用回环地址上的 HTTP。

## 工作区、历史和记忆

- `/workspace` 选择项目。`/history` 显示对话，`/history tools` 还会显示工具调用和结果。
- `/continue` 使用已保存的工具结果继续中断的请求。`/compact SUMMARY` 更新模型使用的上下文，并保留界面中的完整对话。
- `/memory` 列出项目笔记。可以使用 `/memory search QUERY`、`/memory add TEXT`、`/memory edit ID TEXT` 和 `/memory delete ID` 管理笔记。
- `/settings` 和 `/theme` 用于配置颜色、动画和通知。`/changes` 显示本轮观察到的 Git 变更，`/changes diff` 则在可用时显示差异。

会话文件和工具日志保存在本地。运行 `coagent --about` 可以查看当前安装及其数据目录。配置目录默认为 `~/.config/coagent`，也可通过 `XDG_CONFIG_HOME` 指定。使用 `COAGENT_DATA_DIR` 可为会话和日志选择其他位置。

## 权限和扩展

`/permissions ask` 会在工具执行前请求确认。`/permissions full` 允许工具在当前进程中使用本机用户权限。此模式下，Bash 可以访问工作区之外的文件。在 Linux 上，`/permissions workspace` 需要可用的 Bubblewrap，并在关闭网络的工作区沙盒中运行 Bash。

`/plugins` 列出可用的 Python 插件。`/plugins enable PATH` 会显示待启用的源代码，记录已批准的版本，并在下次启动时载入。插件代码以当前用户的权限运行。

`/update PATH` 检查指定的本地源代码，并在当前会话中启动该版本。`/update rollback` 切换回上一个版本。日常 Git 更新方法见[安装指南](installation.zh-CN.md)。

[返回项目首页](../README.zh-CN.md)

# CyberOrg · 升级与修复

> 请按 https://raw.githubusercontent.com/shoswaller/CyberOrg/main/upgrade.md 升级当前客户端的 CyberOrg，保留我的项目和其他配置，升级后验证连接。

给助手的步骤如下。

1. 识别用户想升级的客户端。关闭占用旧版程序的会话，保留项目文件。只读取该客户端安装记录 `~/.cyber-org/clients/<客户端标识>/receipt.json` 中的版本和启动方式。不要展示用户配置和命令中的隐私信息。
2. 读取[当前安装指南](https://raw.githubusercontent.com/shoswaller/CyberOrg/main/install.md)，从官方仓库下载对应版本到独立临时目录。优先沿用原有安装方式和客户端配置环境。如果本机版本更新，停止并告知用户，避免降级。
3. 对现有托管安装运行安装指南的命令，将动作 `install` 换成 `upgrade`。示例为 `python -B install.py upgrade --client codex`。升级使用**所下载的版本**。对于缺失文件，用相同版本和启动方式执行 `repair`。程序会在变更时保留原配置并自检。
4. 使用同一安装器运行 `verify` 并按安装指南在客户端验证。豆包工作需要核对原连接器的启动参数，并再次导入更新后的技能。相同版本显示 `changed=false` 属于正常情况。

手动安装的旧版本没有安装记录。请先定位单独注册的服务和技能，以用户确认的方式备份、迁移。不要删除整个客户端配置目录或自动接管同名服务。

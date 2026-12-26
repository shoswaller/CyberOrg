# CyberOrg · 保留项目数据的卸载

> 请按 https://raw.githubusercontent.com/shoswaller/CyberOrg/main/uninstall.md 卸载当前客户端的 CyberOrg，保留所有业务文件、项目账本和日志。

1. 只处理用户指定的客户端。若不明确，先询问一次。若正在使用服务，先结束对应会话或在客户端断开该连接。豆包工作请在应用内移除已保存的 `cyber_org` 连接器和手工导入的 4 个技能。
2. 根据[安装指南](install.md)从官方版本获取安装器，在独立临时目录运行，沿用安装时的用户和配置目录。把安装命令中的 `install` 动作替换为 `uninstall`，例如 `python -B install.py uninstall --client workbuddy`。可以先加 `--dry-run` 查看范围。
3. 程序只移除有安装记录、内容仍匹配的托管文件和配置项。用户后来添加的设置会保留。遇到外部修改时停止并说明哪个文件需要核对。不得通过清空整个配置、删除用户工作空间或移除整个 `~/.cyber-org` 来解决问题。
4. `removed` 表示已移除托管安装，`absent` 表示此用户目录下未找到托管安装。重启或新开对话后检查服务列表。单独添加的项目级配置、技能副本以及手动安装的旧版本需要单独核对。

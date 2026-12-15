# 02 · 插件工作流可视化（架构图与流程图）

本文档用可视化流程图完整呈现 CyberOrg 的 4 条核心工作流与实时看板数据流。

---

## 一、全局能力全景（思维导图式总览）

```mermaid
flowchart LR
  Root["CyberOrg 架构引擎"]

  Root --> Boot["1. 冷启动建制 (org-bootstrap)"]
  Boot --> BootA["空项目: 商谈目标与分层风格"]
  Boot --> BootB["存量项目: scan_project_skeleton 轻量扫描"]
  BootA --> Init["用户确认 -> init_org_ledger 一键落盘"]
  BootB --> Init

  Root --> Daily["2. 日常需求前台分诊"]
  Daily --> Green["绿灯 (1 部门): dept-dev 原地隔离施工"]
  Daily --> Yellow["黄灯 (2 部门): 轻量 Subagent 联调"]
  Daily --> Red["红灯 (>=3 部门/改底座): pmo-dispatch 全力模式"]

  Root --> Reorg["3. 架构演进重组 (org-reorg)"]
  Reorg --> ReorgAct["拆分 / 合并 / 新增 / 共享组件下沉中台"]
  ReorgAct --> ReorgSafe["归档旧卡至 _archive + 写 CHANGELOG + 边界校验"]

  Root --> Guard["4. 质量门禁与可视化"]
  Guard --> Check["check_boundaries (冲突/漏网/Git越界检查)"]
  Guard --> Logs["append_dept_log (结构化排坑日志沉淀)"]
  Guard --> Board["实时双模看板 (Antigravity 侧边栏 / 浏览器 --web)"]
```

---

## 二、日常开发：前台三档分诊与多部门协作流程

```mermaid
flowchart TD
  Start["用户提出新需求"] --> ReadOrg["首轮读取 PROJECT_MODULES.json + 打开看板"]
  ReadOrg --> Triage{"前台三档分诊"}

  Triage -->|"绿灯: 仅 1 部门、不改公共契约"| DeptDev["进入 dept-dev"]
  DeptDev --> LoadLight["仅读本部门边界卡 + 最近 5 条日志"]
  LoadLight --> MarkWork["set_dept_status(working)"]
  MarkWork --> EditOwn["仅修改本部门 files 范围内代码"]
  EditOwn --> Drift{"是否触发跨部门共享/边界变化?"}
  Drift -->|"是"| StopAsk["暂停并提示用户: 下沉中台或走 org-reorg"]
  Drift -->|"否"| SingleQA["跑单测 + check_boundaries(deptId)"]
  SingleQA --> SingleLog["append_dept_log + set_dept_status(idle)"]

  Triage -->|"黄灯: 2 部门简单联调"| LightSub["轻量 Subagent / 顺序执行 + 各自写日志"]

  Triage -->|"红灯: >=3 部门或改表/改公共协议"| PMO["进入 pmo-dispatch (总控不写业务代码)"]
  PMO --> WriteRFC["落盘 1 页纸契约 docs/rfcs/YYYYMMDD-xxx.md"]
  WriteRFC --> AskAdd{"展示拟拉起专员名单，请用户同意"}
  AskAdd -->|"用户同意"| StageInfra["阶段 1: 公共中台专员先铺路 (改表/API/类型)"]
  StageInfra --> StageBiz["阶段 2: 业务部门专员并行施工 (workspace: share)"]
  StageBiz --> StageQA["阶段 3: 全局 @qa 跑测试 + check_boundaries"]
  StageQA --> QAPass{"验收是否通过?"}
  QAPass -->|"发现 Bug"| WakeFix["唤醒对应 waiting 专员返工 (零冷启动成本)"]
  WakeFix --> StageQA
  QAPass -->|"全绿通过"| MergeLog["合并代码 + 各部门 append_dept_log + 标 idle"]
  MergeLog --> AskKill{"展示拟裁撤名单，请用户同意"}
  AskKill -->|"用户同意"| KillAll["卸磨杀驴: 裁撤临时专员，清理 share 副本"]
```

---

## 三、跨部门并行协作时序图（以“一部门一专员 + QA”为例）

```mermaid
sequenceDiagram
  actor User as 用户 (老板/PM)
  participant PMO as 总控 (PMO / Coordinator)
  participant Infra as 技术中台专员 (Storage/API)
  participant BizA as 业务部专员 A
  participant BizB as 业务部专员 B
  participant QA as 全局验收 (@qa)
  participant Board as CyberOrg 看板

  User->>PMO: 提出跨部门需求
  PMO->>Board: 读取 PROJECT_MODULES.json & 部门卡
  PMO->>PMO: 编写 1 页纸 RFC 契约 (docs/rfcs/)
  PMO->>User: 列出拟拉起名单，请求同意开启并发
  User->>PMO: 同意

  PMO->>Infra: 派单 (仅按 RFC 改底座)
  Infra->>Board: set_dept_status(working)
  Infra->>PMO: 底座契约就绪 (进入 waiting)
  Infra->>Board: set_dept_status(idle)

  par 业务部并行施工 (上下文完全隔离)
    PMO->>BizA: 派单 (RFC + A部门卡)
    BizA->>Board: set_dept_status(working)
    BizA->>PMO: A 部分完工 (进入 waiting)
  and
    PMO->>BizB: 派单 (RFC + B部门卡)
    BizB->>Board: set_dept_status(working)
    BizB->>PMO: B 部分完工 (进入 waiting)
  end

  PMO->>QA: 派单全量联调 + check_boundaries
  QA->>PMO: 测试全绿、0 冲突、0 未映射
  PMO->>Board: 各部门 append_dept_log & 标 idle
  PMO->>User: 汇报验收结果，请求同意裁撤临时专员
  User->>PMO: 同意
  PMO->>PMO: kill 所有临时专员，释放资源
```

---

## 四、实时看板双模同步原理

```mermaid
flowchart LR
  Agent["任意 Agent / Subagent / Swarm 专员"] -->|"set_dept_status / append_dept_log / reorg_dept"| Disk["磁盘真相源\nPROJECT_MODULES.json + docs/logs/*.md"]
  Server["server.py (零依赖 Python)"] -->|"app_poll_board (仅查 mtime 指纹)"| Disk
  Server -->|"模式 1: MCP App postMessage (Antigravity)"| UI1["侧边栏实时看板 (ui.html)"]
  Server -->|"模式 2: HTTP /api/tool (--web 模式)"| UI2["浏览器实时看板 (ui.html)"]
```

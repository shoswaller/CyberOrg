# 03 · 端到端实战案例：从探测项目到跨部门交付验收

下面以一个虚构但非常典型的全栈项目 **`TaskFlow`（任务管理 Web 应用）** 为例，完整演示 CyberOrg 在真实开发中的每一步运作。

---

## 第一幕：存量项目冷启动（探测文件夹 → 商谈划分部门）

### 1. 用户的第一句话
用户在 `TaskFlow` 根目录打开新对话，对 Agent 说：
> **「用 `org-bootstrap` 扫描当前项目，帮我规划一下部门架构。」**

### 2. Agent 轻量扫描（绝不通读业务代码）
Agent 调用 `scan_project_skeleton(projectPath="/path/to/TaskFlow")`，1 秒内拿到目录骨架：

```text
TaskFlow/
├── README.md
├── backend/
│   ├── pyproject.toml
│   └── app/
│       ├── db.py, models.py, config.py
│       ├── main.py, schemas.py
│       ├── routers/ (auth.py, tasks.py, reports.py)
│       └── services/ (mailer.py, export_pdf.py)
└── frontend/
    ├── package.json
    └── src/
        ├── api.ts, App.tsx, components/ui.tsx
        └── pages/ (LoginPage.tsx, BoardPage.tsx, ReportsPage.tsx)
```

Agent 只读了 `README.md`、`pyproject.toml` 和 `package.json`，随后向用户提出划分草案：

| 层级（自定义 `layers`） | 部门 ID | 部门名称 | 归属文件范围 |
| :--- | :--- | :--- | :--- |
| **总控与验收层** | `pmo` | 架构总控部 | `AGENTS.md`, `docs/rfcs/**` |
| **总控与验收层** | `qa` | 测试与验收部 | `backend/tests/**` |
| **公共技术中台** | `storage` | 数据存储部 | `backend/app/db.py`, `models.py`, `config.py` |
| **公共技术中台** | `bus` | 接口与协议部 | `backend/app/main.py`, `schemas.py`, `frontend/src/api.ts`, `App.tsx`, `components/ui.tsx` |
| **公共技术中台** | `notify` | 通知与导出中台 | `backend/app/services/mailer.py`, `export_pdf.py` |
| **垂直业务研发** | `auth` | 用户认证部 | `backend/app/routers/auth.py`, `frontend/src/pages/LoginPage.tsx` |
| **垂直业务研发** | `board` | 任务看板部 | `backend/app/routers/tasks.py`, `frontend/src/pages/BoardPage.tsx` |
| **垂直业务研发** | `reports` | 报表统计部 | `backend/app/routers/reports.py`, `frontend/src/pages/ReportsPage.tsx` |

### 3. 用户确认 → 一键建制
用户回复：「很好，把 `notify` 和 `reports` 分开我赞成，确认建制吧。」

Agent 调用 `init_org_ledger(...)`，自动完成：
1. 生成 `PROJECT_MODULES.json`（含 `layers`、`scanRoots`、`departments`）；
2. 生成 `.agents/rules/project-architecture.md` 和通用 `AGENTS.md`；
3. 生成 8 份部门边界卡（`docs/departments/*.md`）与 8 份日志文件（`docs/logs/*.md`）；
4. 自动运行 `check_boundaries`：`扫描 14 个文件 / 8 个部门 | 冲突: 0 | 未映射: 0`；
5. 调用 `open_org_board` 展示实时部门看板。

---

## 第二幕：提出跨部门复杂需求（分诊 → 写 RFC → 审批拉人）

### 1. 用户提出需求
> **「我想加一个新功能：用户可以在报表页把本周完成任务一键导出 PDF，并且能设置每周五自动发邮件把 PDF 寄给自己。」**

### 2. 前台三档分诊
总控先读 `PROJECT_MODULES.json`，立刻判定为 **🔴 红灯（全力模式）**：
- 需要改数据库新增“定时周报订阅表” → 涉及 **`storage`**；
- 需要新增 PDF 生成与邮件发送能力 → 涉及 **`notify`**；
- 需要新增前后端接口类型 → 涉及 **`bus`**；
- 需要在报表页加“导出 PDF + 开启周五邮件提醒”界面 → 涉及 **`reports`**；
- 共计 **4 个部门 + 1 个 QA**，属于典型跨部门需求。

### 3. PMO 落盘 1 页纸契约（不写业务代码）
PMO 在 `docs/rfcs/20261214-weekly-pdf-report.md` 写清契约：
- **表结构变更（`storage`）**：新增 `report_subscriptions(user_id, email, enabled, weekday)`。
- **接口契约（`bus`）**：
  - `POST /api/reports/export-pdf` → 返回 PDF 二进制流
  - `PUT /api/reports/subscription` → `{email: string, enabled: boolean}`
- **分阶段工单**：
  - 阶段 1（中台铺路）：`storage` 建表、`notify` 实现 `render_weekly_pdf()` 与 `send_report_email()`、`bus` 补齐 `schemas.py` 和 `api.ts`。
  - 阶段 2（业务施工）：`reports` 在 `routers/reports.py` 和 `ReportsPage.tsx` 接入按钮与订阅开关。
  - 阶段 3（全局验收）：`qa` 跑全量测试 + `check_boundaries`。

### 4. 拉人前请示用户同意
总控回复用户：
> 本次需求涉及 4 个部门，已落盘 RFC 契约。拟拉起以下 5 名临时专员：
> `@storage`、`@notify`、`@bus`、`@reports`、`@qa`（一部门一专员，各只加载本部门边界卡与 RFC）。
> **是否同意拉起并开始执行？**（在 Antigravity 中请确保已开启 `/swarm`）

用户回复：**「同意」**。

---

## 第三幕：分阶段施工、边界漂移拦截与 QA 验收

### 1. 阶段 1 & 2 施工（上下文彻底隔离）
- 看板实时跳变：`storage`、`notify`、`bus` 依次变为 **`● 开发中`**，完成后自动变回 **`○ 空闲`**；
- 接着 `reports` 变为 **`● 开发中`**——它完全没有读过 `auth`、`board` 或 `mailer.py` 的内部实现，只按 RFC 调用 `api.ts` 和 `notify` 暴露的函数就写完了。

### 2. 真实插曲：边界检查器抓到“未归属新文件”
施工期间，`notify` 顺手新建了一个工具文件 `backend/app/services/pdf_templates.py`，但忘了登记到 `PROJECT_MODULES.json`。
阶段 3 `@qa` 运行 `check_boundaries` 时立刻报警：
```text
⚠ 未映射新文件 (1): backend/app/services/pdf_templates.py
```
总控立即调用 `reorg_dept(action="update", deptId="notify", files=[..., "backend/app/services/pdf_templates.py"], reason="新增周报 PDF 模板文件")`，再次运行 `check_boundaries` 变成 **全绿（0 冲突 / 0 未映射）**！

### 3. QA 验收、写日志与“卸磨杀驴”
1. `@qa` 运行后端 `pytest`（全部通过）、前端 `npm run build`（无类型报错）、`check_boundaries`（全绿）。
2. 各出场部门调用 `append_dept_log` 写下 3 行记录（例如 `notify` 记下“PDF 中文字体回退策略与邮件附件 MIME 踩坑”），并将状态设回 `idle`。
3. 总控向用户汇报验收结果并列出拟裁撤名单：
   > 全部测试与边界检查已通过，改动已合入主工作区且日志已沉淀。
   > 拟裁撤临时专员：`@storage`、`@notify`、`@bus`、`@reports`、`@qa`。**是否同意清理？**
4. 用户回复 **「同意」** → 总控自动清理全部临时专员，任务圆满结束。

下次不管谁新开对话修改 `notify` 部门，打开 `docs/logs/notify.md` 就能直接看到上次留下的 PDF 中文字体排坑经验，完全不需要翻旧聊天记录。

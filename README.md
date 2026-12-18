# 镁学服务 · Meixue

**面向教育机构的 AI 升学咨询、申请办理与学员服务平台**

学生可以比较升学路径、提交申请材料、查看办理进度。顾问接手需要人工跟进的咨询，辅导老师审核材料、处理请假和反馈，主管按渠道追踪签约与流失。各角色共用一套业务记录，学员可以决定家长能看到哪些申请。

[项目提示词](docs/项目提示词.md) · [本地验收与性能](docs/账号与验收.md) · [快速开始](#快速开始) · [页面展示](#页面展示) · [核心功能](#核心功能) · [技术架构](#技术架构) · [目录结构](#目录结构) · [部署与运行](#部署与运行) · [测试与验收](#测试与验收)

![镁学服务访客首页，提供升学评估和智能咨询入口](docs/screenshots/home.jpg)

## 快速开始

在 Windows 上安装 Git 和 **Python 3.10 或 3.11**，确认终端可以运行 `python`。在 PowerShell 中执行以下命令。

```powershell
git clone https://github.com/Auglebaby/mg_study_project.git
cd mg_study_project
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B -m demo
```

首次安装依赖需要联网。以后只需在项目根目录执行最后一行。浏览器会自动打开 [本机演示首页](http://127.0.0.1:18786/)。演示无需 Docker、模型密钥或微信账号。按 `Ctrl+C` 停止服务，重启后保留本机数据。

> [!IMPORTANT]
> 账号须通过管理员审核。每次登录由服务器加载身份。本机服务使用模拟接口和虚构数据。请勿上传真实简历、填写真实联系方式或将演示端口暴露到公网。微信端与网页共用同一个助手，消息只在站内展示。

### 注册与登录

本轮请先查看[管理权限、手动短信与性能复测](docs/管理权限与本机验收.md)。另见[登录与管理员设置、角色权限与逐项验收](docs/账号与验收.md)。访客可浏览和咨询。新用户点「注册」，由管理员在「系统管理 → 注册审核」分配身份并为学员指定老师，之后使用账号和密码登录。[注册页面](docs/screenshots/register.jpg) · [账号审核](docs/screenshots/assign.jpg) · [微信 H5](docs/screenshots/wechat.jpg)

### 主要操作

1. **比较升学路径**　以访客身份进入「升学评估」，保留「按国家评估」和「按材料识别」，粘贴下方示例，确认材料使用授权后生成报告。
   > 19 岁，高中毕业，德语 A2，喜欢机械装配，希望了解德国双元制。
2. **提交院校申请**　登录已开通的学员账号，进入「院校项目」选择一所示范院校并开始申请。在「院校申请」按清单上传虚构材料，送交审核。退出后使用对应的辅导老师账号登录，可以退回补件或推进至「已递交」。
3. **查看主动关怀**　使用学员身份向「咨询助手」发送一句话，展开「学习关怀」，点击「模拟七天未联系」。在微信 H5 的「咨询助手」和「消息待办」可看到同一条提醒。
4. **复盘招生情况**　登录主管账号，进入「经营报告」并选择「客户经营分析」，查看咨询方向、签约数量、流失原因，或导出 CSV。

## 页面展示

以下截图来自 V6.5 本机演示。点击图片可查看原图。

### 升学评估与经营分析

| 访客 · 对比两条升学路径 | 主管 · 查看签约与流失 |
| :--- | :--- |
| [![升学评估按学历、年龄、语言和意向展示匹配情况](docs/screenshots/assessment.jpg)](docs/screenshots/assessment.jpg) | [![经营报告展示新增线索、签约率、咨询方向与流失原因](docs/screenshots/reports.jpg)](docs/screenshots/reports.jpg) |
| 查看匹配依据和待核实项。分值反映规则匹配程度，不代表录取概率。 | 按线索创建日期分组，统计截至期末的结果。图中数字均为演示样本。 |

### 客户跟进

![主管工作台的分组导航与按国家筛选的跟进列表](docs/screenshots/crm.jpg)

### 学员移动端

[查看手机版首页](docs/screenshots/mobile.jpg) · [查看手机经营报告](docs/screenshots/report-mobile.jpg) · [查看助手对话](docs/screenshots/chat.jpg)

| 选择院校与入学季 | 按清单提交材料 | 收到七天关怀 |
| :---: | :---: | :---: |
| [![移动端院校项目列表](docs/screenshots/offers.jpg)](docs/screenshots/offers.jpg) | [![移动端申请材料与家长授权入口](docs/screenshots/application.jpg)](docs/screenshots/application.jpg) | [![微信助手 H5 中的学员关怀留言](docs/screenshots/assistant.jpg)](docs/screenshots/assistant.jpg) |

## 核心功能

| 场景 | 业务规则与操作 |
| --- | --- |
| 智能咨询与转人工 | 根据身份检索可见资料。连续 3 次未解决，或同一问题累计 3 次未获有效答复时，建立人工待办。退费退单、家庭困难和紧急关怀单独分流。 |
| 客户研判与跟进 | 支持文本、PDF、DOCX、XLSX、CSV 和图片。顾问可批量研判、认领线索、记录跟进、登记签约或流失。查看联系号码须取得授权。 |
| 院校项目与申请 | 按国家、院校、专业和入学季管理版本。另一人复核后上架，历史申请保留原版材料、费用和来源。学员可授权家长查看进度，随时撤销，附件不对家长开放。 |
| 学员服务 | 支持成绩、学业进度、请假审批、投诉反馈和活动报名。首次联系助手后开始计时，距最近联系满 168 小时提醒一次，再次联系后重计，可关闭。 |
| 项目交付与费用 | 覆盖国际教育、智慧教育、素质教育和实体教育，支持实训室交接、研学签到、科技赛事、分班排课、考勤和结业。分项费用经审核展示，缴费由人工核验，平台不收款。 |
| 经营与治理 | 支持渠道获客成本、签约周期、报告订阅、模型评测、临时授权、动态验证码、敏感操作审计、风险升级和失败通知补偿。 |

**批量研判**　顾问可在「客户研判」上传 [八国申请人 400 名示例](docs/examples/八国申请人400名.csv)，保留按材料识别目的地。单份文件不超过 6 MB，表格最多 500 行数据、80 列。扫描件识别和语音功能依赖相应的系统组件或已配置的外部服务。

## 技术架构

前端使用原生 HTML、CSS 和 JavaScript，由 FastAPI 同源提供页面与接口，无需单独构建前端。Python 业务模块负责权限判断、状态流转和事务写入。模型参与问答和分析，业务操作仍需通过对应接口校验。

```mermaid
flowchart TD
    UI["访客网页 · 员工工作台 · 学员 H5"] --> API["FastAPI / Uvicorn"]
    API --> AUTH["身份、会话与数据范围"]
    AUTH --> BIZ["研判 · 客户 · 申请 · 教务 · 报告"]
    AUTH --> AI["知识检索 · 输入输出审核 · 模型路由"]
    BIZ --> STORE["存储适配层"]
    AI --> STORE
    BIZ --> QUEUE["服务事件与待办"]
    QUEUE --> JOB["后台投递、重试与超时扫描"]
    AI --> GATE["本机模拟网关或已配置的外部服务"]
    JOB --> GATE
    STORE --> DEMO["演示 · SQLite 与本机缓存"]
    STORE --> PRIVATE["私有部署 · MySQL / Redis / MinIO / Weaviate"]
```

- **数据一致性**　[建表脚本](database/schema.sql) 定义 75 张表。表间采用逻辑关联，无物理外键。应用层通过事务、唯一键、状态和版本检查处理重复提交与并发更新。
- **模型与知识**　[对话模块](backend/dialogue.py) 按任务选择模型，调用失败时尝试下一候选，必要时使用知识片段或兜底回复。[评测模块](backend/evaluation.py) 记录标注命中、引用和转人工判断，缺少用量或价格时不推算账单。
- **通知与恢复**　[投递任务](backend/dispatch.py) 在 API 进程内后台运行。接收端按事件编号去重，连续失败 5 次后转人工补偿。[运维工具](ops/vault65.py) 支持加密归档、隔离恢复和知识索引回退。

## 目录结构

```text
mg_study_project/
├── backend/              FastAPI 入口、业务服务、模型路由与存储适配
│   ├── server.py         HTTP 接口和应用生命周期
│   ├── activity_log.py   业务请求与界面事件记录
│   ├── identity.py       动态码、账号审批与临时权限
│   ├── portfolio.py      院校版本、申请材料与家长授权
│   └── checkin.py        七天关怀计时与去重
├── web/                  响应式页面、H5 助手、样式和静态资源
├── database/             建表脚本、迁移和查询计划
├── demo/                 本机演示、虚构知识、模拟网关与 SQLite
├── deploy/               私有部署、临时测试栈、生产覆盖配置
├── Dockerfile            非 root 的隔离运行镜像
├── ops/                  配置生成、HTTPS、评测与恢复工具
├── tests/                单元测试、HTTP 联调、Edge 回归与恢复演练
├── docs/                 使用说明、示例文件、验收记录和页面截图
├── .github/workflows/    持续集成检查
└── requirements.txt      Python 依赖版本
```

## 部署与运行

以下命令均从仓库根目录执行。GitHub 源码不包含离线发行包中的 `runtime/`、本地配置或运行数据库。

| 模式 | 页面地址 | 数据与依赖 |
| --- | --- | --- |
| 本机演示 | [18786](http://127.0.0.1:18786/) | SQLite、本机缓存与模拟网关，数据保存在 `local/demo/` |
| 私有部署 | [18783](http://127.0.0.1:18783/) | Docker Compose，MySQL 使用持久卷，配置保存在 `.env` |
| 临时联调 | [18779](http://127.0.0.1:18779/) | 独立的 `.env.trial`，MySQL 使用内存文件系统，仅限合成数据 |

### 启动 MySQL 私有环境或临时测试栈

按[项目提示词](docs/项目提示词.md) · [本地验收与性能](docs/账号与验收.md) · [快速开始](#快速开始)创建虚拟环境并安装依赖。启动 Docker Desktop，运行 `docker compose version` 确认 Compose 可用。以下两种环境共用宿主机端口 `23962–23964`，请一次只运行一种。

在新的 PowerShell 窗口中进入仓库根目录，执行以下命令。默认启动私有环境。需要临时联调时，先把第一行改为 `$trial = $true`。

```powershell
$trial = $false
if ($trial) {
    $project = 'mxedu_v65_trial'
    $compose = 'deploy/qa-compose.yaml'
    $env:MX_CONFIG = '.env.trial'
    $env:MX_DB_PORT = '23965'
} else {
    $project = 'mxedu_v65_private'
    $compose = 'deploy/compose.yaml'
    $env:MX_CONFIG = '.env'
    $env:MX_DB_PORT = '23961'
}
if (!(Test-Path -LiteralPath $env:MX_CONFIG)) {
    .\.venv\Scripts\python.exe -B -m ops.init_env $env:MX_CONFIG
    if ($LASTEXITCODE) { throw '配置初始化失败' }
}
docker compose --project-name $project --env-file $env:MX_CONFIG -f $compose up -d
if ($LASTEXITCODE) { throw '基础服务启动失败' }
.\.venv\Scripts\python.exe -B -m ops.launch
```

使用 `admin` 和对应配置文件中的 `MX_ADMIN_PASS` 登录。请妥善备份配置，不要将凭据提交到 Git。停止时先按 `Ctrl+C` 结束 Python 应用，再在同一窗口中执行以下命令。

```powershell
docker compose --project-name $project --env-file $env:MX_CONFIG -f $compose stop
```

### 生产部署与启动入口

[镜像、生产配置与日志说明](docs/部署与日志.md) · [应用配置模板](.env.example)

服务端按操作类型记录成功、失败与耗时，浏览器另记页面、按钮、查询入口和导出意图。日志写入 `local/audit/`，不采集对话或附件原文。

正式部署时，运维人员需单独启动并持久化 MySQL、Redis、MinIO 和 Weaviate，再由进程管理器运行 Python 应用。

服务默认监听本机回环地址。正式环境还需要可信入口、HTTPS 证书、独立凭据、真实供应商接口、审核后的业务资料和经业务确认的评测阈值。请先阅读 [配置生成脚本](ops/init_env.py)、[发布检查](backend/release_gate.py) 和 [操作说明](docs/使用说明.txt)。

在已安装依赖、已注入生产配置的 Python 环境中执行检查，通过后再启动 HTTPS 服务。

```sh
python -B -m ops.serve_https --check && python -B -m ops.serve_https
```

默认演示或私有配置会返回 `BLOCKED` 并列出缺项。配置检查只覆盖启动条件，部署前仍需在目标环境完成模型回归、供应商联调、容量和恢复验收。

## 测试与验收

安装依赖后可直接运行演示回归。测试会在临时副本启动服务，占用本机 `18780` 端口。

```powershell
.\.venv\Scripts\python.exe -B -m tests.e2e.demo_test
```

默认跳过 Windows 语音和 OCR 用例。安装对应组件后可在同一 PowerShell 窗口设置 `$env:TEST_WINDOWS_MEDIA = '1'` 再运行。追加 `--edge` 可执行桌面与移动端回归，需要 Node.js、可供 Node 加载的 Playwright 和 Microsoft Edge。

| 验证范围 | 入口 |
| --- | --- |
| 前端静态检查、单元测试、临时容器联调 | [GitHub Actions 工作流](.github/workflows/check.yml) |
| 申请版本、撤权与主动关怀 | [业务验收](tests/integration/acceptance65.py) |
| 并发领取、退避重试与告警边界 | [可靠性测试](tests/unit/reliability_test.py) |
| 多角色、窄屏与异常重试 | [移动端回归](tests/e2e/mobile65.cjs) |
| HTTPS、数据恢复与索引回退 | [HTTPS 演练](tests/integration/https_rehearsal.py) · [恢复演练](tests/integration/restore_rehearsal.py) |

见 [本地验收与性能](docs/账号与验收.md)。真实供应商、微信账号和生产负载仍待验证。

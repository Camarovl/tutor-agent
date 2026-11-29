# 学习辅导 AI 助教 · 高等数学

面向大学《高等数学》课程的智能辅导应用：把做错的题沉淀成知识点画像，再按薄弱环节给出讲解与练习。

## 项目简介

直接拿通用对话模型当助教，效果往往停留在「这道题答案是什么」。真正的学习需要一个闭环：

```
讲懂一个知识点 → 记下做错的题 → 针对薄弱环节再练 → 看到自己的进度
```

学科限定为**高等数学**（同济教材章节体系）。收窄范围才能把知识点组织起来、让错题归类合理、
使生成的练习真正落在薄弱点上。

### 四个功能板块

| # | 功能 | 说明 |
|---|---|---|
| ① | **知识点问答** | 结构化讲解（定义 / 通俗解释 / 例子 / 常见误区），回答限定在高等数学范围内 |
| ② | **错题录入与自动归类** | 手输或拍照 → 抽取题干、判定错因、挂载知识点 → 人工确认后入库 |
| ③ | **掌握度分析** | 按知识点统计正确率，结合难度与时间衰减给出掌握度估计，标出薄弱点 |
| ④ | **针对性练习** | 依据薄弱知识点出题，作答后判分并回写；做错的题自动回流错题本 |

### 核心设计

**知识点库不预先穷举，而是从真实错题里长出来。**

- 第一层：15 个教材章节（`data/chapters.json`，一次性写死）—— 只是归类抽屉的名字
- 第二层：具体知识点（洛必达法则、分部积分法…）由系统在错题归类时自动创建并挂靠

新建知识点前必须查重（精确 → 包含关系 → 关键词重叠），否则会出现「不定积分」「不定的积分」
两条并存，掌握度统计失去意义。

**大模型只负责两件事**：解释知识点、把非结构化输入转成结构化 JSON。
统计、判分、分级全部是普通 Python + SQL —— 结果可复现、成本低、出错易定位。

> ✅ **无需 API Key 也能验证**：`python tests/offline_check.py` 不联网即可跑通 19 项检查；
> 设置 `TUTOR_BACKEND=stub` 后启动页面，可用内置示例数据完整走一遍界面流程。

---

## 技术栈与架构

```
Python 3.11+     运行环境
Streamlit        界面（纯 Python，无前端框架）
SQLite           单文件数据库，裸 SQL，不用 ORM
openai SDK       走 OpenAI 兼容协议对接任意模型服务
Altair           掌握度对比图表（Streamlit 官方图表栈）
Docker           容器化交付
```

不使用 LangChain / LlamaIndex 等 AI 框架，直接调用 openai SDK。

### 分层

```
streamlit_app.py    界面入口，只做展示交互
                    🔴 不含业务逻辑、不发网络请求、不写 SQL
app/
  llm_client.py     🔴 全项目唯一允许发网络请求的文件
  prompts.py        所有提示词集中在这里
  schemas.py        校验大模型返回的 JSON 是否合规
  db.py             🔴 全项目唯一碰数据库的文件，SQL 一律 ? 参数化
  knowledge.py      知识点的查找 / 相似度匹配 / 新建挂靠
  qa.py             ① 知识点问答
  intake.py         ② 错题录入与归类
  profile.py        ③④ 掌握度与练习
  stubs.py          统一入口 + 示例实现（无模型时离线演示界面）
  ui_theme.py       视觉层：CSS 与主题，只做外观，可整段删除回退
```

工程约束：换模型供应商时只改 `.env` 三个变量，代码不用动。详细设计取舍见
[docs/design.md](docs/design.md)。

### 目录结构

```
├── streamlit_app.py        界面入口（四个标签页）
├── app/                    业务模块（见上方分层）
├── data/
│   ├── chapters.json       15 个教材章节（归类抽屉）
│   ├── question_bank.json  练习题库（30 道，覆盖各知识点）
│   └── demo_wrong_questions.json  演示错题（30 道）
├── docs/
│   ├── README.md           文档导航（四份文档各读什么）
│   ├── design.md           方案设计与取舍
│   ├── interfaces.md       模块接口（函数名 / 参数 / 返回值）
│   ├── issues.md           开发中遇到的问题与解决方式
│   └── limitations.md      已知问题与未完成部分
├── tests/offline_check.py  离线自检（19 项，不需要联网）
├── schema.sql              建表语句
├── seed_data.py            演示数据一键灌入
├── Dockerfile / .dockerignore
├── requirements.txt
├── .env.example            环境变量模板
└── .streamlit/config.toml  主题配置
```

---

## 环境搭建与启动

### 1. 安装依赖

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows PowerShell
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt
```

### 2. 配置模型服务

代码里没有默认地址，需要显式配置：

```powershell
Copy-Item .env.example .env     # Linux/macOS 用 cp .env.example .env
```

编辑 `.env`，填写：

```ini
LLM_BASE_URL=                   # API 地址，以 /v1 结尾
LLM_API_KEY=                    # 密钥
LLM_MODEL=                      # 模型名，与供应商文档写法一致
LLM_MAX_TOKENS=4000             # 带思维链的模型需要较大值
```

也可以直接导出环境变量：

```powershell
$env:LLM_BASE_URL="https://api.deepseek.com/v1"
$env:LLM_API_KEY="sk-你的密钥"
$env:LLM_MODEL="deepseek-chat"
```

🔴 `.env` 已被 `.gitignore` 排除，请勿提交真实密钥。

### 3. 初始化演示数据

```bash
python seed_data.py                 # 建表 + 章节 + 演示数据
python seed_data.py --reset-demo    # 删库重灌（会打印警告）
python seed_data.py --skip-demo     # 只建表与章节，不灌演示数据
```

脚本幂等：库里已有知识点时跳过，不覆盖已有记录。运行结束会打印掌握度分布与最薄弱的三个知识点。

### 4. 启动

```bash
streamlit run streamlit_app.py
```

浏览器打开 <http://localhost:8501>，四个标签页对应上方四个功能。

### 5. 离线自检

```bash
python tests/offline_check.py
```

不需要 API Key、不联网，19 项检查覆盖数据完整性、掌握度查询、校验器、判分与落库。

---

## Docker 运行

镜像内置了数据初始化：**容器启动时会自动建库并灌入演示数据**（`seed_data.py` 幂等，
库里已有知识点时自动跳过），不需要再手动执行 seed 命令。

```powershell
# PowerShell
docker build -t tutor-agent .
docker run -d -p 8501:8501 `
           -e LLM_BASE_URL="https://..." -e LLM_API_KEY="sk-..." -e LLM_MODEL=xxx `
           -v "${PWD}\data:/app/data" --name tutor tutor-agent
```

```bash
# Linux / macOS
docker build -t tutor-agent .
docker run -d -p 8501:8501 \
           -e LLM_BASE_URL="https://..." -e LLM_API_KEY="sk-..." -e LLM_MODEL=xxx \
           -v "$(pwd)/data:/app/data" --name tutor tutor-agent
```

打开 <http://localhost:8501> 即可使用。没有 API Key 时可以加 `-e TUTOR_BACKEND=stub`，
页面会用内置示例数据跑通流程。

| 项 | 值 |
|---|---|
| 端口 | 8501 |
| 持久化路径 | 容器内 `/app/data/app.db`，通过 `-v` 映射到宿主机 `./data`；不挂卷则数据随容器删除 |
| 环境变量 | `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` 用 `-e` 传入，镜像内不含任何密钥 |
| 数据初始化 | 启动时自动执行 `python seed_data.py`（幂等）；要重灌演示数据用 `docker exec tutor python seed_data.py --reset-demo` |
| 容器内自检 | `docker exec tutor python tests/offline_check.py`（镜像内含 `tests/`，不联网即可跑 19 项） |
| 健康检查 | 镜像内置 `HEALTHCHECK`，探测 `/_stcore/health` |

✅ **已实机验证**（Docker Desktop 29.9.3 / WSL2 后端 / Linux 容器）：
`docker build` 成功；用空数据卷启动时自动补齐数据文件并完成初始化；
健康检查为 `healthy`；容器内 `python tests/offline_check.py` 19 项全部通过；
页面访问与真实模型调用均正常。

---

## 功能清单与验证方式

| 编号 | 操作 | 期望结果 |
|---|---|---|
| V1 | ① 页提问一个课程概念 | 返回四段结构：一句话定义 / 通俗解释 / 具体例子 / 常见误区 |
| V2 | ① 页提问非本课程内容（如「什么是笛卡尔积」） | 被礼貌拒绝，并说明只覆盖高等数学 |
| V3 | ② 页手输一道错题 + 错误答案 | 抽出题干、给出正确答案、归到候选知识点、判定错因 |
| V4 | ② 页上传题目照片 | 识别结果以只读形式展示；知识点 / 错因 / 难度可人工选择后入库 |
| V5 | ③ 页查看掌握度表 | 全部知识点出现（含从没练过的），薄弱项标出且不霸占排行 |
| V6 | ④ 页做题并故意答错 | 判分正确、该知识点掌握度下降、题目回流错题本 |
| V7 | `python tests/offline_check.py` | 全部通过（共 19 项），退出码 0 |
| V8 | `docker run` 后浏览器打开 8501 | 完整可用（已在 Docker Desktop 上实测） |

状态：V1~V8 均已验证 —— V1~V7 在本机逐项操作通过，V8 在 Docker Desktop 上构建并运行通过。

---

## 团队分工

| 角色 | 职责 | 主要负责文件 |
|---|---|---|
| 组长 | 需求范围、进度推进、仓库维护、项目汇报 | `docs/`、`README.md` |
| 模型与问答 | 模型调用封装、提示词设计、抽取与问答逻辑 | `app/llm_client.py`、`app/prompts.py`、`app/qa.py`、`app/intake.py` |
| 数据层 | 表结构、连接管理、章节灌入、知识点动态挂载与查重 | `schema.sql`、`app/db.py`、`app/knowledge.py`、`data/chapters.json` |
| 统计与判定 | 输出校验器、掌握度估计、出题选池、判分回写、离线自检 | `app/schemas.py`、`app/profile.py`、`tests/offline_check.py` |
| 界面与演示 | 界面交互、视觉层、演示数据 | `streamlit_app.py`、`app/ui_theme.py`、`app/stubs.py`、`seed_data.py`、`data/question_bank.json` |
| 工程配置 | 依赖版本、Docker、部署与仓库配置 | `Dockerfile`、`requirements.txt`、`.gitignore`、`.dockerignore`、`.env.example` |

组内按 A / B / C₁ / C₂ / D / E 六个代号分工，其中 A 与 E 由同一人承担。

---

## 已知问题与未完成部分

已知问题与未完成部分见 [docs/limitations.md](docs/limitations.md)；
开发中遇到的问题与解决方式见 [docs/issues.md](docs/issues.md)。
完整文档导航（方案设计 / 接口 / 踩坑 / 未完成）见 [docs/README.md](docs/README.md)。

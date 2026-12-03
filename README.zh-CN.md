<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — 广告素材的合成焦点小组" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>为广告素材而生的合成焦点小组——在委托真人研究之前，提供快速、诚实的筛选信号。</strong>
</p>

<p align="center">
  用 AI 虚拟受试者画像（persona）组成的覆盖度面板测试广告、横幅和广告素材，
  在稳定的评分标准上获得与证据挂钩的分数，并阅读一份可直接用于决策的报告。
  自托管，使用你自己的提供商密钥。
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-blue" alt="许可证：GPLv3 或商业许可"></a>
  <img src="https://img.shields.io/badge/python-3.11-blue" alt="Python 3.11">
  <img src="https://img.shields.io/badge/tests-229%20offline-brightgreen" alt="229 项离线测试">
  <img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="使用 FastAPI 构建">
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<p align="center">
  <a href="#see-it-in-action"><strong>查看实际效果</strong></a> ·
  <a href="#quickstart"><strong>快速开始</strong></a> ·
  <a href="#license"><strong>许可证</strong></a>
</p>

> **诚实标签。** AdTestPro 产出符合 schema、与证据挂钩的广告评估。
> 它是一种实验性的广告素材筛选信号——不能替代真人研究——并且不对 CTR、销量或因果提升作出任何断言。

[查看实际效果](#see-it-in-action) · [问题](#problem) · [你将获得什么](#what-you-get) · [工作原理](#how-it-works) · [快速开始](#quickstart) · [配置](#configuration) · [API](#api) · [自托管与安全](#self-hosting) · [基准与严谨性](#benchmarks-rigor) · [研究基础](#research-grounding) · [路线图](#roadmap) · [OpenCode 团队](#team) · [许可证](#license)

<a id="see-it-in-action"></a>
## 查看实际效果

想在运行任何东西之前先看完整输出？打开一份真实报告：
**[Instantly — 自动化外联（PDF，25 个虚拟受试者画像的面板）](examples/instantly-automated-outreach.pdf)** 或
**[AI 翻新估价（PDF，25 个虚拟受试者画像的面板）](examples/ai-remodelling-estimates.pdf)**——
包含运行上下文、可视化摘要图表、维度得分、受众主题、结构化提取、覆盖度面板和方法论。

| 引导式简报 | 受众定义 |
|---|---|
| **第 1 步**——上传广告素材，立即获得本地预览；它只分析一次，不会在多次运行之间存储。 | **第 2 步**——虚拟受试者画像仅根据你提供的信息构建：年龄、所在地、兴趣、痛点、熟悉度，以及可选的目标定位。 |
| ![带本地图片预览的引导式评估简报](assets/screenshot-brief.png) | ![受众定义表单](assets/screenshot-audience.png) |

| 研究设置 | 诚实的等待状态 |
|---|---|
| **第 3 步**——从十个问题的问题库中最多选择 5 个问题，并设定面板规模（1–25 个虚拟受试者画像）；运行摘要会跟踪你的选择。 | 没有虚假的进度条：只有一行状态文字和一个计时器，虚拟受试者画像在独立作答。 |
| ![带问题卡片和面板规模的研究设置](assets/screenshot-research-setup.png) | ![评估运行期间诚实的等待状态](assets/screenshot-pending.png) |

<a id="problem"></a>
## AdTestPro 要解决的问题

真人研究是金标准，但需要数周时间、花费数千。凭直觉评审虽然即时，却没有经过校准。
AdTestPro 介于两者之间：**具备闪电投票（flash poll）速度的反馈循环**，让你在投入
昂贵的人工验证之前，测试一个广告素材概念、从 1–25 个 AI 虚拟受试者画像获得结构化
评分、迭代并重复。用同一个简报测试不同的广告素材以比较信号，或者一次只改变一个
变量，找出真正起作用的因素。

用它快速筛选多个方向，把最有潜力的候选方案交给真人小组——而不是取代真人小组。

<a id="what-you-get"></a>
## 你将获得什么

| 能力 | 你将获得什么 |
|---|---|
| **闪电投票工作流** | 上传 → 定义受众 → 评分 → 迭代。一个完整周期只需 1–3 分钟。一次只改变一个变量，找出真正起作用的因素；或者用同一个简报测试不同的广告素材以比较信号。结构化 A/B 对比已列入[路线图](#roadmap)。 |
| **覆盖度面板，而非虚假的人** | 最多 25 个虚拟受试者画像（默认 12 个），覆盖你的痛点、兴趣、熟悉度、价格敏感度，以及从怀疑到接受的立场——外加**与决策相关的具体性**：每个虚拟受试者画像都有具体情境、待完成的任务、当前替代方案、反对意见、证明需求和转换成本。每一项事实都可追溯到你的简报（`supplied`）或推断（`hypothesis + basis`）。没有姓名，没有背景故事，没有敏感属性。 |
| **观察与解读分离** | 可见文字（精确）、品牌、声明、CTA，连同证据引文和图像区域——与语气/象征/说服力的解读分开保存。缺失的 logo、价格或 CTA 保持为 `unknown`，绝不臆造。 |
| **稳定的 1–5 分评分标准** | 一个包含十项评分标准的题库——注意力、清晰度、相关性、可信度、行动意图、品牌显著性、独特性、情感反应、记忆度、信息充分性——每项都有行为锚点；每次运行最多选择五项。分歧会扩大范围，而不是被平均掉；少数派观点在构造上就能在综合过程中保留下来。 |
| **模型对冲** | 可选的 `ADTESTPRO_MODELS` 模型池会在评分期间为不同虚拟受试者画像轮换模型，因此单一供应商的先验偏好无法主导所有判断。图像提取使用专门的视觉模型。每次调用使用的模型都会记录在可复现记录中。 |
| **可复现记录（receipts）** | 每次运行都会记录模型 ID、提示词哈希、token 用量、延迟、修复、警告和代码修订版本。缓存回放具有逐位确定性。 |
| **自托管的提供商密钥与模型** | 在 **Settings** 标签页中，添加 / 编辑 / 激活 / 显示 / 删除具名提供商密钥（每个都有自己的 Base URL），并从经过测试的复选框中挑选主模型、评分模型池和图像模型。密钥保存在被 git 忽略的 `settings.local.json`（权限 0600）或你的操作系统钥匙串中；密钥绝不会从 `.env` 读取。 |
| **可视化报告 + PDF 导出** | 按维度排序的均值（±1 个标准差）、评分分布、虚拟受试者画像×维度的热力图、画像雷达图、面板构成、主题情感、模型组合和证据置信度——全部使用纯 HTML/CSS，因此一键生成的 **PDF** 与页面携带相同的数据。 |
| **专业的运营者界面** | 引导式三步表单、本地图片预览、字段级验证、诚实的等待状态、带分布和证据锚点的可直接用于决策的报告。明/暗主题、支持键盘访问、不依赖 CDN。 |

<a id="how-it-works"></a>
## 工作原理——闪电投票（固定问题面板）

```mermaid
flowchart TD
    A0{"Settings · provider ready?<br/>(active key + Base URL)"}
    A0 -->|"no"| S0["Settings page<br/>(add / edit / activate key)"]
    S0 --> A0
    A0 -->|"yes"| A["Brief + creative<br/>(form / API)"]
    A --> B{"P1 · validate<br/>(pure Python)"}
    B -->|"parse_brief, select_questions,<br/>verify_image"| C["P3 · build_coverage_matrix<br/>(pure Python)"]
    C --> D["P3 · generate_personas<br/>LLM: personas + repair"]
    D --> E{"P4 · validate_personas_deterministic<br/>(pure Python)"}
    E -->|"fail"| D
    E -->|"pass"| F["_llm_consistency_check<br/>LLM: consistency (advisory)"]
    F --> G["E3 · extract_ad<br/>LLM: extraction (image model)"]
    G --> H["S2 · collect_responses<br/>LLM: respond × N personas (parallel)"]
    H --> I{"S3 · aggregate<br/>(pure Python)"}
    I --> J["S4 · synthesize<br/>LLM: synthesize + repair"]
    J --> K["S5 · critic<br/>LLM: critic (audit only)"]
    K --> M["runs_store.record<br/>(SQLite + thumbnail)"]
    M --> L["Report + receipts<br/>(scores frozen before J)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

蓝色阶段是有界的 LLM 调用（每个阶段一次修复轮次，全程追踪）；绿色阶段是纯 Python；
紫色阶段是 Settings/提供商检查关口。只有当已存储的密钥处于激活状态时运行才会开始
（`/ready`）；聚合步骤会在综合和评论者运行之前冻结分数——模型可以为数字提供上下文，
但绝不能移动它们。一致性检查仅作建议（发出警告，绝不阻止）；作答 fan-out 会发起 N 个
并行调用（每次 4 个），每个都标记其模型池中的模型。随后，每一次终态运行都会记录到本地
SQLite 以供历史查看。

**韧性。** 每个 LLM 阶段最多允许三次提供商调用：如果模型拒绝
`json_schema`/`json_object`，适配器会放弃响应格式，但仍保留一次携带验证错误的 schema
修复。轻微畸形的提取输出会被抢救（没有证据的值会降级为 `unknown`，并显示可见警告），
而不是让整个运行失败；图像模型失败时会在主模型上重试一次。虚拟受试者画像生成仅在硬性
约束失败时重新生成——缺少具体性依据只是警告，覆盖度字段则从槽位打标。钥匙串访问设有
超时上限，因此锁定或无头环境中的钥匙串绝不会阻塞启动——设置
`ADTESTPRO_DISABLE_KEYRING=1` 可完全跳过它。

<a id="quickstart"></a>
## 快速开始

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

打开 `http://localhost:8000/settings`，添加你的提供商密钥并激活它。Base URL 留空会解析为
**OpenRouter**（`https://openrouter.ai/api/v1`）；使用 OpenAI 直连密钥时请填
`https://api.openai.com/v1`。密钥保存在被 git 忽略的 `settings.local.json`（权限 0600）
中；不会读取 `.env` 中的密钥。

模型也在这里选择，位于 **Settings** 标签页的 **Models** 部分：主文本模型、可选的评分
模型池（经过测试的复选框）、图像模型，以及每次调用的超时时间——无需环境变量文件。

然后打开 `http://localhost:8000/`，填写简报，上传 PNG/JPEG（≤15MB），从十项评分标准
题库中最多选择 5 个问题，设置面板规模，然后运行。配置完成后，`GET /ready` 会报告
`{"ready": true}`；`GET /health` 是离线存活探针。

每次存储的运行都可以从报告页面或 Runs 列表下载为 **PDF**——与页面相同的章节、数字和
图表，排版适合打印。PDF 导出使用 WeasyPrint；它需要 pango/cairo 系统库（Docker 镜像会
安装它们，在 macOS 上使用 `brew install pango`）。如果缺少这些库，按钮会被隐藏，路由
返回 503，因此应用仍可运行。

Docker 是推荐的自托管方式：参见[自托管与安全](#self-hosting)。

<a id="configuration"></a>
## 配置

| 变量 | 是否必需 | 默认值 | 用途 |
|---|---|---|---|
| 提供商密钥 | 通过 UI | — | 在 **Settings → Provider** 中添加/激活；保存在 `settings.local.json`，不从 `.env` 读取 |
| Base URL | 通过 UI | OpenRouter | 在每个密钥的 **Settings → Provider** 中设置；留空会解析为 `https://openrouter.ai/api/v1`。`ADTESTPRO_BASE_URL` 环境变量仅适用于基准测试 CLI |
| `OPENAI_API_KEY` | 否 | — | 仅由 `benchmarks/evaluate.py` 的实时运行和其他直接使用 `llm.shared_client` 的调用方使用 |
| `ADTESTPRO_MODEL` | 否 | `openai/gpt-4o-mini` | 主模型 ID（需具备视觉能力以进行提取）。在 **Settings → Models** 或通过环境变量设置；OpenRouter 使用 `vendor/model` 形式的 ID |
| `ADTESTPRO_MODELS` | 否 | — | 以逗号分隔的模型池，在评分期间为不同虚拟受试者画像轮换（去偏对冲）。在 **Settings → Models** 中勾选经过测试的复选框，或通过环境变量设置 |
| `ADTESTPRO_IMAGE_MODEL` | 否 | 主模型 | 用于单次图像提取调用的专用视觉模型；必须接受图像输入。在 **Settings → Models** 或通过环境变量设置 |
| `ADTESTPRO_MAX_CONCURRENCY` | 否 | `4` | 最大并发提供商调用数 |
| `ADTESTPRO_TIMEOUT_S` | 否 | `60` | 每次调用的超时时间（约 6k token 的结构化生成建议设为 120+） |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | 否 | `300` | 整个运行的挂钟时间预算 |
| `ALLOWED_ORIGINS` | 否 | `http://localhost:8000,…` | CORS 允许列表 |
| `ADTESTPRO_LOG_LEVEL` | 否 | `INFO` | 终端日志级别 |
| `ADTESTPRO_DATA_DIR` | 否 | 仓库根目录 | `settings.local.json`、`preferences.json` 和 `adtestpro.db` 的存放位置。Docker 设置为 `/data`（具名卷），因此设置和历史记录在重建后仍会保留 |
| `ADTESTPRO_DISABLE_KEYRING` | 否 | — | 设为 `1` 可完全跳过操作系统钥匙串（无头/CI/锁定的钥匙串）；密钥仍保存在权限 0600 的设置文件中 |
| `ADTESTPRO_REVISION` | 否 | — | 当 git 不可用时（容器中），标记在可复现记录中的代码修订版本 |

**模型配置**——在 **Settings** 标签页的 **Models** 部分设置，或通过环境变量设置（UI 值
会覆盖环境变量）：

```bash
ADTESTPRO_MODEL=openai/gpt-4o-mini   # must be vision-capable
ADTESTPRO_MODELS=openai/gpt-4o-mini,anthropic/claude-sonnet-5,deepseek/deepseek-v4-flash
```

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="Reusable water bottle" \
  -F campaign_objective="Test launch creative" \
  -F age_min=25 -F age_max=40 \
  -F location="Austin, USA" \
  -F interests="running, coffee" \
  -F pain_points="lack of time, plastic waste" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity \
  -F persona_count=12 \
  -F image=@ad.png
```

返回单个 `EvaluationResult`：`status`、`brief`、`personas`、`extraction`、
`responses`、`scores.per_question`（均值、中位数、标准差、分布、分歧）、
`themes`、`recommendations`、`uncertainty`，以及提供商调用的完整 `trace`。
可选的 `Idempotency-Key` 请求头可安全重放。完整契约：`/openapi.json`，
交互式文档位于 `/docs`。

成本：一次 12 个虚拟受试者画像 × 3 个问题的运行约 $0.05–0.15；该数字会随面板规模和
问题数量而变化。

<a id="self-hosting"></a>
## 自托管与安全

### Docker

**使用 Docker Compose（推荐）：**

```bash
# build and run (foreground — watch logs; Ctrl-C to stop)
docker compose up --build

# or run detached
docker compose up --build -d
open http://localhost:8000/settings   # add key → then http://localhost:8000/

# verify
curl localhost:8000/health           # {"status":"healthy"}
curl localhost:8000/ready            # {"ready":true} when a key is active

# logs / stop
docker compose logs -f
docker compose down                  # stop; data stays in volume adtestpro-data
docker compose down -v               # stop and wipe settings/history (danger)
```

**使用纯 Docker（不使用 compose）：**

```bash
docker build -t adtestpro .

docker run -d --name adtestpro \
  -p 8000:8000 \
  -v adtestpro-data:/data \
  -e ADTESTPRO_DATA_DIR=/data \
  --restart unless-stopped \
  adtestpro

# optional .env overrides (rare — provider keys are usually set in the UI):
# docker run -d --name adtestpro -p 8000:8000 -v adtestpro-data:/data \
#   -e ADTESTPRO_DATA_DIR=/data --env-file .env adtestpro

# after a code change
docker build -t adtestpro . && docker rm -f adtestpro && \
docker run -d --name adtestpro -p 8000:8000 -v adtestpro-data:/data \
  -e ADTESTPRO_DATA_DIR=/data adtestpro
```

Docker 会将设置、记住的输入和运行历史持久化到 `adtestpro-data` 具名卷（挂载于 `/data`），
因此重建不会重置你的配置。评估表单会在多次运行之间记住你的简报、面板规模和问题选择
（上传的图片绝不会保存）；使用 **Clear saved inputs** 可将它们清除。

### 设置与运行历史

- **Settings**（导航栏）——**Provider** 和 **Models** 部分：管理具名提供商密钥
  （**添加 / 编辑 / 激活 / 显示 / 删除**），每个都有自己的 Base URL；在同一页面中，
  从经过测试的模型里选择主文本模型、可选的评分模型池和图像模型，以及每次调用的超时
  时间——还可对激活的密钥进行一键连接测试。默认情况下，密钥保存在被 git 忽略的
  `settings.local.json`（权限 0600）中；当开启相应开关并安装 `keyring` 包时，也会保存在
  **操作系统钥匙串**（Keychain / Credential Manager / Secret Service）中。提供商密钥绝
  不会从 `.env` 读取；该环境变量路径仍保留给基准测试 CLI 使用。
- **Runs**（导航栏）：每一次终态评估——无论是浏览器还是 API、成功还是失败——都会记录
  在本地 SQLite（`data/adtestpro.db`，仅使用标准库）中，包括完整报告和缩略图。密钥绝
  不会被存储。
- **一次只运行一个评估。** 当有运行处于活动状态时，每次访问 `/` 都会重定向到
  `/runs/{id}/live`——显示阶段、已作答的虚拟受试者画像和进度条。离开或关闭标签页不会
  丢失运行；它会在服务器端继续，并在完成时记录。第二次提交会被重定向（浏览器）或拒绝
  并返回 `409`（API）。API 运行会占用同一个槽位，因此 UI 和 API 绝不会同时运行。
- 单用户假设：AdTestPro 是自托管且单用户的，没有身份验证层；设置和历史记录是服务器
  全局的，因此并发用户会共享它们——多用户隔离需要身份验证，不在范围内。

### 安全说明

切勿提交 `.env` 或 `settings.local.json`。提供商密钥由 Settings UI 管理：保存在
`settings.local.json`（权限 0600）中，或在启用时保存在操作系统钥匙串中——不会从环境
变量读取。应用绝不会记录密钥、提示词、图像或虚拟受试者画像资料——运行日志只包含 ID、
阶段耗时和 token 计数。

### 采购与许可

AdTestPro 采用**双许可**：在 **GPLv3** 下开源，或提供**商业许可**（按开发者 / 团队 /
组织）用于专有用途。确切条款和联系方式请参见[许可证](#license)。

<a id="benchmarks-rigor"></a>
## 基准与严谨性

- `benchmarks/README.md`——PersonaBench / AdExtract-60 / AdScore-24 协议、关口阈值，
  以及哪些部分因缺少真人数据而受阻
- `benchmarks/evaluate.py`——指标 + 确定性回放（`replay-cached`、`replay-fresh`）
  + 通用与特定虚拟受试者画像的消融实验（`specificity --brief … --image …`）
- 229 项离线测试（`pytest tests/`）在零网络环境下于固定样例上运行完整流水线

<a id="research-grounding"></a>
## 研究基础

**虚拟受试者画像的具体性。** 虚拟受试者画像被设计成*与决策相关*——具体情境、反对意见、
证明需求、转换成本——而不是装饰性的。这遵循证据：基于丰富自我报告构建的智能体可以达到
参与者自身重测一致性（test–retest consistency）的 82–86%，而**仅用人口统计信息的只有
74%**，但一旦存在足够的领域内证据，收益就会**趋于饱和**（Park et al., 2024）；以详细且
*真实*的社会人口背景故事为条件，能够复现人类子群的响应分布，而缺乏依据的细节则可能
放大刻板印象（Argyle et al., 2022/23）。因此，具体性是一种**建立在简报之上的差异化
机制**，而不是对代表性的声明——面板仍然是覆盖度面板，通用与具体的消融实验
（`benchmarks/evaluate.py specificity`）衡量它是否真正增加了响应离散度和属性利用率。
具体性检查是**建议性警告**（绝不会拒绝一次运行），痛点/兴趣覆盖度则**从覆盖度槽位在
服务器端打标**，因此简报中的转述或错别字无法使一个原本良好的面板失效。

<details>
<summary><strong>学术文献（按被引次数从高到低）</strong></summary>

1. Generative Agents (Park et al., Stanford/Google, UIST'23) — 25-agent society — <https://arxiv.org/abs/2304.03442>
2. Out of One, Many / Silicon Samples (Argyle et al., 2022/23) — template for persona conditioning — <https://arxiv.org/abs/2209.06899>
3. Automatic Understanding of Image/Video Ads (Hussain et al., CVPR'17) — Pitt Ads 64k benchmark — <https://people.cs.pitt.edu/~kovashka/ads/>
4. Generative Agent Simulations of 1,000 People (Stanford, 2024) — <https://arxiv.org/abs/2411.10109>
5. Persuasion Strategies in Ads (AAAI'23) — <https://doi.org/10.1609/aaai.v37i1.25076>
6. Focus Agent: LLM Virtual Focus Group (2024) — <https://arxiv.org/html/2409.01907>
7. ADVI-SOR (ACL Industry'26) — <https://aclanthology.org/2026.acl-industry.28.pdf>
8. TRADE (ACL'24) — <https://aclanthology.org/2024.acl-short.77.pdf>

</details>

<details>
<summary><strong>行业 / 大众文献</strong></summary>

9. Microsoft TinyTroupe — <https://github.com/microsoft/TinyTroupe>
10. I Asked 100 AI Agents to Judge an Ad (Every.to, 2025) — <https://every.to/also-true-for-humans/how-i-made-ai-think-like-a-focus-group>
11. Evidenza / Toluna Instant / SyntheticUsers + FishDog — <https://www.evidenza.ai/>
12. your-ai-focus-group (OSS near-clone) — <https://github.com/shagghiesuperstar/your-ai-focus-group>

</details>

<a id="roadmap"></a>
## 路线图

| 能力 | 状态 |
|---|---|
| 覆盖度面板、提取、评分标准评分、综合、评论 | **已交付** |
| 静态广告素材类型：图片广告、展示横幅（槽位尺寸）、设计稿 | **已交付** |
| GIF / 短视频（采样帧，仅视觉） | 计划中 |
| 用户自定义面板规模（1–25） | **已交付** |
| 多模型去偏对冲 | **已交付** |
| 已保存的运行 / 历史记录 / 可分享的报告 URL | **已交付** |
| 并排 A/B 广告素材对比 | 计划中——用同一个简报测试两个广告素材，在单一视图中比较得分、分布和证据 |
| 闪电投票 API 端点 | 计划中——`POST /api/flash` 无需 UI 即可返回得分，便于集成到 CI/CD 或广告构建流水线 |
| 用于基准关口的真人面板校准 | **因缺少真人数据而受阻** |

<a id="team"></a>
## OpenCode 开发团队

本仓库包含一个项目本地的 OpenCode 团队，用于有边界的开发工作：

```text
/team Audit the v2 branch and propose the next implementation task
/team Add a regression test for the active-run 409 response
```

团队负责人协调一名只读规划者、若干隔离的工程师、一名只读审查者和一名集成者。候选变更
位于被忽略的 `.adtestpro-team/worktrees/` 目录下；在你批准合并之前，主工作树保持干净。
契约和证据存储在 `.adtestpro-team/runs/` 下。在首次运行前提交该设置；负责人会拒绝从脏
工作树启动。

默认关口是离线 CI 测试套件加上字节码编译。实时提供商调用、全新基准测试和真人数据关口
仍为手动。团队代理不能合并、推送、打标签或发布；密钥路径被拒绝，shell 访问被严格列入
允许列表。

## 贡献

欢迎提交 Issue 和 PR。请保持项目诚实标签的基调：不要夸大其词，每一项新的评分行为都要
附带离线测试。

<a id="license"></a>
## 许可证

AdTestPro 采用**双许可**：

- **开源**——[GNU GPLv3](LICENSE)。如果你的项目同样以 GPLv3 兼容许可证发布，即可免费
  使用、修改和自托管。
- **商业许可**——专有产品、商业网站、项目和应用程序（你保留源代码私有，包括你销售的
  产品）必须使用商业许可。提供按开发者、团队和组织划分的层级，详见
  <https://adtestpro.com/license> 或联系 support@adtestpro.com。

<a id="cta"></a>
## 几分钟内开始筛选，而不是数周

克隆仓库，运行快速开始，在 **Settings** 中添加提供商密钥，然后用合成受众测试你的下一个
广告素材。它是开源且自托管的，因此你可以在决定采用真人小组——或商业许可——之前体验整个
工作流。

<p align="center">
  <a href="#quickstart"><strong>开始使用 →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">阅读示例报告</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">点亮一颗星</a>
</p>

Copyright (c) 2026 Ananya Pathak. All rights reserved.

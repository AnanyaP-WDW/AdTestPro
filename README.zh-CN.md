<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner-light.svg" alt="AdTestPro — 面向广告创意的合成测试" width="100%">
  </picture>
</p>

<h1 align="center">AdTestPro</h1>

<p align="center">
  <strong>面向广告创意的合成测试 — 在投入真人调研之前，快速获得诚实、可追溯的创意初筛信号。</strong>
</p>

<p align="center">
  使用 1–25 位 AI 覆盖样本角色测试广告图、展示横幅与设计稿，在稳定量表上获得由代码计算的确定性证据评分，并一键导出适合打印的 PDF 报告。完全自托管，使用你自己的模型 API 密钥。
</p>

<p align="center">
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml"><img src="https://github.com/AnanyaP-WDW/AdTestPro/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3%20%7C%20commercial-1e4bc8" alt="许可证: GPLv3 或商业许可"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+"></a>
  <a href="#self-hosting"><img src="https://img.shields.io/badge/docker-ready-2496ed" alt="支持 Docker"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/built%20with-FastAPI-009485" alt="基于 FastAPI 构建"></a>
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers"><img src="https://img.shields.io/github/stars/AnanyaP-WDW/AdTestPro?style=flat&color=1e4bc8" alt="GitHub Stars"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.es-ES.md">Español</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.de.md">Deutsch</a> ·
  <a href="README.zh-CN.md"><strong>简体中文</strong></a>
</p>

<p align="center">
  <a href="https://adtest.pro/"><strong>官网</strong></a> ·
  <a href="https://docs.adtest.pro/"><strong>文档</strong></a> ·
  <a href="#see-it-in-action"><strong>查看效果</strong></a> ·
  <a href="#quickstart"><strong>快速开始</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf"><strong>示例报告 (PDF)</strong></a> ·
  <a href="#license"><strong>许可证</strong></a>
</p>

> **诚实声明。** AdTestPro 输出符合严格 Schema 且绑定视觉证据的广告评估结果。它是一种实验性的创意初筛信号，**不能替代真人调研**，也不对点击率（CTR）、销售额或因果转化提升作任何承诺。

[查看效果](#see-it-in-action) · [为什么选 AdTestPro？](#why-adtestpro) · [核心能力](#what-you-get) · [工作原理](#how-it-works) · [快速开始](#quickstart) · [配置项](#configuration) · [API](#api) · [自托管与安全](#self-hosting) · [基准与严谨性](#benchmarks-rigor) · [研究依据](#research-grounding) · [路线图](#roadmap) · [参与贡献](#contributing) · [许可证](#license)

<a id="see-it-in-action"></a>
## 查看效果

每次评估都会生成可直接用于决策的完整报告：按维度排序的均值（±1 标准差）、评分分布、角色×维度热力图、雷达图、受众主题、可执行改进建议、观察/解读分离提取以及一键 **PDF 导出**。

![AdTestPro 评估报告：展示核心指标、维度排序评分与改进建议](assets/screenshot-report.png)

想在安装前先看真实的 25 人完整输出？直接打开真实 PDF 示例：
- **[Instantly — 自动化外联广告（PDF，25 人面板）](examples/instantly-automated-outreach.pdf)**
- **[AI 装修报价广告（PDF，25 人面板）](examples/ai-remodelling-estimates.pdf)**

### 三步创意初筛流程

| 1. 引导式简报与本地预览 | 2. 十维量表研究设置 | 3. 实时进度（关闭标签页不丢失） |
|---|---|---|
| 上传图片广告、横幅或设计稿并实时本地预览，或点击 **Load sample brief** 一键填入示例简报快速体验。 | 从十个带行为锚点的 1–5 分量表中最多选择 5 项，并自由设置 1–25 人的覆盖面板规模。 | 评估在服务端运行并实时展示阶段与已作答人数，刷新或关闭页面都不会丢失任务。 |
| ![带本地预览的引导式简报](assets/screenshot-brief.png) | ![包含十维量表和面板规模的研究设置](assets/screenshot-research-setup.png) | ![实时评估进度视图](assets/screenshot-live.png) |

<a id="why-adtestpro"></a>
## 为什么用 AdTestPro，而不是直接把广告发给 ChatGPT？

真人焦点小组准确但周期长、费用高；把图片直接丢进聊天框虽快，却容易得到讨好式、前后漂移、无法复现的泛泛评价。AdTestPro 填补了两者之间的空白：

| 直接向聊天模型提问的痛点 | AdTestPro 的解决方式 |
|---|---|
| **模型随口编造或平滑分数** | 每位角色基于 1–5 分锚定量表独立打分；**纯 Python 代码计算并冻结**均值、中位数、标准差、分布与分歧标记，综合总结阶段无法篡改任何数字。 |
| **单一厂商模型偏见主导结论** | 可选**多模型去偏池**（`ADTESTPRO_MODELS`）在角色之间轮换不同厂商模型（OpenAI、Anthropic、DeepSeek、智谱），并在回执中记录每次调用的模型。 |
| **臆造价格、品牌或行动号召** | 严格区分**客观观察 vs. 主观解读**：可见文案、品牌和 CTA 必须附带图像区域引用；缺失元素保持 `unknown`，绝不编造。 |
| **平均分掩盖关键反对意见** | 分歧会扩大区间并触发明确警告；**少数派观点在机制上被强制保留到综合结论中**。 |
| **缺乏审计记录与可复现性** | 每次运行都将模型 ID、Prompt 哈希、Token 消耗、延迟与代码版本存入本地 SQLite（`adtestpro.db`），支持一键导出 PDF。 |

<a id="what-you-get"></a>
## 核心能力

| 能力 | 说明 |
|---|---|
| **快速筛选闭环** | 上传 → 定义受众 → 评分 → 迭代，1–3 分钟完成一轮。支持**图片广告**、**展示横幅**和**静态设计稿**。 |
| **覆盖面板而非虚构人设** | 1–25 位角色（默认 12），覆盖痛点、兴趣、品类熟悉度、价格敏感度及怀疑→开放立场，具备真实情境、痛点替代方案、异议、证据需求与切换成本。不含虚构姓名或敏感属性。 |
| **稳定 1–5 分量表** | 十维行为锚定量表：*注意力、清晰度、相关性、可信度、行动意愿、品牌显著度、独特性、情绪反应、记忆度、信息充分度*（每次最多选 5 项）。 |
| **多模型去偏池** | 评分阶段按角色轮换模型（`ADTESTPRO_MODELS`），并可单独指定视觉模型（`ADTESTPRO_IMAGE_MODEL`）用于广告图像提取。 |
| **自托管密钥与多端点** | 在 **Settings** 管理多组命名密钥（默认 OpenRouter，内置 OpenAI 与本地 Ollama 预设）。密钥保存在被 git 忽略的 `settings.local.json`（`0600`）或系统钥匙串中。 |
| **可视化报告 + PDF 导出** | 均值条形图（±1 SD）、评分分布、热力图、雷达图、主题情绪与证据置信度 — 全纯 HTML/CSS 构建，确保 PDF 与网页报告完全一致。 |
| **零 CDN 本地界面** | 支持深色/浅色主题、键盘无障碍访问、本地图片预览、一键 **Load sample brief**，无外部字体或第三方追踪脚本。 |

<a id="how-it-works"></a>
## 工作原理 — Flash Poll 流水线

```mermaid
flowchart TD
    A0{"Settings · 提供商已就绪？<br/>(激活密钥 + Base URL)"}
    A0 -->|"否"| S0["Settings 页面<br/>(添加 / 编辑 / 激活密钥)"]
    S0 --> A0
    A0 -->|"是"| A["简报 + 创意素材<br/>(表单 / API)"]
    A --> B{"P1 · 校验<br/>(纯 Python)"}
    B -->|"parse_brief, select_questions,<br/>verify_creative"| C["P3 · build_coverage_matrix<br/>(纯 Python)"]
    C --> D["P3 · generate_personas<br/>LLM: 角色生成 + 修复"]
    D --> E{"P4 · validate_personas_deterministic<br/>(纯 Python)"}
    E -->|"不通过"| D
    E -->|"通过"| F["_llm_consistency_check<br/>LLM: 一致性检查(提示)"]
    F --> G["E3 · extract_ad<br/>LLM: 广告提取(视觉模型)"]
    G --> H["S2 · collect_responses<br/>LLM: N 位角色并行作答"]
    H --> I{"S3 · aggregate<br/>(纯 Python)"}
    I --> J["S4 · synthesize<br/>LLM: 综合分析 + 修复"]
    J --> K["S5 · critic<br/>LLM: 审校(仅审计)"]
    K --> M["runs_store.record<br/>(SQLite + 缩略图)"]
    M --> L["报告 + PDF + 调用回执<br/>(分数在 J 前已冻结)"]

    classDef llm fill:#e8edfb,stroke:#1e4bc8,color:#16181d;
    classDef py fill:#e4f2e9,stroke:#14663c,color:#16181d;
    classDef ui fill:#f3ecfb,stroke:#6b3fa0,color:#16181d;
    class A0,S0 ui;
    class D,F,G,H,J,K llm;
    class B,C,E,I py;
```

<a id="quickstart"></a>
## 快速开始

### 方式一：Docker Compose（推荐）

内置 WeasyPrint PDF 导出所需的系统库，并将配置与历史记录持久化在 `adtestpro-data` 数据卷中：

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
docker compose up --build
```

*（本地热重载开发可直接运行 `make dev`。）*

### 方式二：本地 Python (`venv`)

```bash
git clone https://github.com/AnanyaP-WDW/AdTestPro.git
cd AdTestPro
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

*（本地导出 PDF 需安装 Pango/Cairo：macOS 执行 `brew install pango`；Debian/Ubuntu 执行 `apt-get install libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 libffi8`。）*

### 配置并运行首次评估

1. 打开 `http://localhost:8000/settings`，添加你的 API 密钥并点击 **Test connection**（留空 Base URL 默认使用 **OpenRouter**；内置 **OpenAI** 与本地 **Ollama** 预设）。
2. 打开 `http://localhost:8000/`，上传 PNG/JPEG（≤15 MB），填写简报（或点击 **Load sample brief**），选择最多 5 个评估维度并开始运行。
3. 随时检查服务状态：`GET /health` 与 `GET /ready`。

<a id="configuration"></a>
## 配置项

| 变量 | 是否必需 | 默认值 | 说明 |
|---|---|---|---|
| API 密钥 | UI 配置 | — | 在 **Settings → Provider** 管理（`settings.local.json` `0600` 或系统钥匙串）；Web 应用不从 `.env` 读取密钥 |
| Base URL | UI 配置 | OpenRouter | 按密钥配置；留空默认解析为 `https://openrouter.ai/api/v1` |
| `ADTESTPRO_AUTH_TOKEN` | 否 | — | 共享认证令牌，用于浏览器 HTTP Basic 和 API `Authorization: Bearer`。**对外暴露前请务必设置** |
| `ADTESTPRO_MODEL` | 否 | `openai/gpt-4o-mini` | 主模型 ID（需支持视觉能力用于图像提取） |
| `ADTESTPRO_MODELS` | 否 | — | 逗号分隔的评分模型池，在角色间轮换 |
| `ADTESTPRO_IMAGE_MODEL` | 否 | 主模型 | 专用于单次广告图像提取的视觉模型 |
| `ADTESTPRO_MAX_CONCURRENCY` | 否 | `4` | 最大并发模型调用数 |
| `ADTESTPRO_TIMEOUT_S` | 否 | `60` | 单次调用超时（秒） |
| `ADTESTPRO_PIPELINE_TIMEOUT_S` | 否 | `300` | 单次完整评估总预算（秒） |
| `ALLOWED_ORIGINS` | 否 | `http://localhost:8000,…` | CORS 白名单 |
| `ADTESTPRO_LOG_LEVEL` | 否 | `INFO` | 终端日志级别 |
| `ADTESTPRO_DATA_DIR` | 否 | 仓库根目录 | `settings.local.json`、`preferences.json` 和 `adtestpro.db` 的存储目录（Docker 默认 `/data`） |
| `ADTESTPRO_DISABLE_KEYRING` | 否 | — | 设为 `1` 跳过系统钥匙串探测（无头环境/Docker/CI） |
| `ADTESTPRO_REVISION` | 否 | — | 容器中写入评估回执的代码版本标识 |
| `OPENAI_API_KEY` | 否 | — | 仅用于 `benchmarks/evaluate.py` 命令行在线基准测试 |

<a id="api"></a>
## API

```bash
curl -X POST http://localhost:8000/api/evaluations \
  -F product_description="可重复使用的保温水杯" \
  -F campaign_objective="测试新品发布广告创意" \
  -F age_min=25 -F age_max=40 \
  -F location="上海，中国" \
  -F interests="跑步，咖啡" \
  -F pain_points="没时间，塑料浪费" \
  -F category_familiarity=casual \
  -F question_ids=attention,clarity,relevance \
  -F persona_count=12 \
  -F image=@ad.png
```

返回完整的 `EvaluationResult` JSON，包含维度分数、受众主题、建议与完整调用轨迹。交互式 OpenAPI 文档位于 `/docs`。典型成本：12 人 × 3 个维度约 **$0.05–0.15**。

<a id="self-hosting"></a>
## 自托管与安全

- **默认仅绑定本地回环**：`docker-compose.yml` 仅监听 `127.0.0.1:8000:8000`。
- **共享令牌鉴权**：对外提供访问前请设置 `ADTESTPRO_AUTH_TOKEN`（除 `/health` 外均要求 HTTP Basic 或 `Bearer` 认证）。
- **CSRF 与安全响应头**：写操作强制同源校验（`Origin`/`Host` 与 `Sec-Fetch-Site`），并附带严格 CSP、`X-Frame-Options: DENY`、`nosniff`、`no-referrer` 和 `Cache-Control: no-store`。
- **单并发运行**：历史记录保存在 `ADTESTPRO_DATA_DIR` 下的 `adtestpro.db` 中；密钥与创意图像绝不写入日志。漏洞披露流程请见 [SECURITY.md](SECURITY.md)。

<a id="benchmarks-rigor"></a>
## 基准与严谨性

- [`benchmarks/README.md`](benchmarks/README.md) — PersonaBench / AdExtract-60 / AdScore-24 评测协议及真人数据门槛
- [`benchmarks/evaluate.py`](benchmarks/evaluate.py) — 指标计算、逐比特一致的缓存回放（`replay-cached`）、稳定性检测（`replay-fresh`）与角色细粒度消融实验（`specificity`）
- **240 项离线测试**（`python -m pytest tests/ -q`）零网络覆盖完整流水线、API、安全边界、报告视图和 PDF 导出

<a id="research-grounding"></a>
## 研究依据

角色设计聚焦与决策相关的具体属性（使用情境、当前替代方案、异议、证据需求与切换成本），参考 Park et al. (2024) 与 Argyle et al. (2022/23) 的研究发现，作为锚定简报的差异化筛选机制，而非宣称具有人群统计代表性。

<a id="roadmap"></a>
## 路线图

| 功能 | 状态 |
|---|---|
| 覆盖面板、视觉提取、10 维量表评分、综合分析与审校 | **已发布** |
| 静态创意类型：图片广告、展示横幅、设计稿 | **已发布** |
| 自定义面板人数（1–25）与多模型去偏池 | **已发布** |
| 历史记录、实时进度页与 PDF 导出 | **已发布** |
| 并排 A/B 创意对比 | 计划中 |
| GIF / 短视频（抽帧视觉评估） | 计划中 |
| 无界面快筛接口 `POST /api/flash`（用于 CI/CD） | 计划中 |
| 真人面板校准基准门槛 | **等待真人数据** |

<a id="contributing"></a>
## 参与贡献

欢迎提交 Issue 和 Pull Request！请参阅 [CONTRIBUTING.md](CONTRIBUTING.md)、[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) 和 [CHANGELOG.md](CHANGELOG.md)。请保持项目诚实克制的表述风格，并为所有新行为补充离线测试。

<a id="license"></a>
## 许可证

AdTestPro 采用**双重许可**：

- **开源许可** — [GNU GPLv3](LICENSE)。若你的分发衍生项目同样采用兼容 GPLv3 的协议，可免费使用、修改与自托管。
- **商业许可** — 适用于闭源商业产品或无需履行 GPLv3 源码披露义务的商业场景。详见 [COMMERCIAL_LICENSE.md](COMMERCIAL_LICENSE.md)、访问 <https://adtest.pro/license> 或联系 <support@adtestpro.com>。

<p align="center">
  <a href="#quickstart"><strong>立即开始 →</strong></a> ·
  <a href="examples/instantly-automated-outreach.pdf">查看示例报告</a> ·
  <a href="https://github.com/AnanyaP-WDW/AdTestPro/stargazers">在 GitHub 上点亮 Star</a>
</p>

Copyright (c) 2026 Ananya Pathak. 保留所有权利。

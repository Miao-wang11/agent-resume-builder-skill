# Agent Resume Builder Skill | 校园求职简历

面向大学生和应届毕业生的 Codex Skill。根据所学专业、目标单位、求职方向及招聘 JD，挖掘真实经历、优化简历内容、选择或适配模板，经过严格检查后交付 **同版式的可编辑 Word（`.docx`）和 PDF**。


## 适用场景

- 从资料和个人经历出发，制作第一份实习或校招简历。
- 上传已有简历，进行内容诊断、STAR 表达优化及版式改进。
- 针对不同企业、单位和岗位生成定向简历。
- 投递互联网、央国企和研究院所的不同类型岗位。
- 上传自己的 Word 或 PDF 模板，沿用其版式制作可编辑简历。
- 根据求职方向、内容容量和审美偏好，选择合适的内置模板。

## 核心能力

### 专业、招聘场景与岗位共同适配

Skill 将专业知识、招聘场景和具体岗位要求分开组织，实现跨专业复用。

| 维度 | 当前支持 |
| --- | --- |
| 专业模块 | 计算机类（开发、AI 与算法、数据、测试、运维、网络安全等），其他专业可按目录结构扩展。 |
| 招聘场景 | 互联网企业、中央企业及地方国企、科研院所及研究院。 |
| 岗位匹配 | 提取 JD 中的资格条件、能力要求、岗位职责及申请材料规范。 |
| 内容表达 | STAR 法则、动态追问、真实贡献提炼、成果导向及适度专业化表达。 |

对已有简历优先提取其中的信息；对描述不足的经历，主动追问任务、本人行动、方法和结果。简历中的职责、技能和成果均以用户确认的实际经历为依据。

### 智能模板选择与自定义模板

资源索引目前登记 **78 个模板或版式参考条目**，涵盖 Word、Typst、LaTeX、PDF、YAML 及视觉参考。

| 目标场景 | 推荐版式资源 |
| --- | --- |
| 国内技术校招与实习 | Basic Resume、HICV、RenderCV 工程主题 |
| 大模型、算法、AI | LLM-Resume-Template、RenderCV |
| 央国企、工程及职能岗位 | HICV 正式、简约、专业模板 |
| 科研、研究院所 | Academic-Resume-Template、Awesome-PhD-CV、Awesome-CV |
| 现代、商务或创意风格 | JadeAI、Reactive Resume、ResumeCollection |

模板选择兼顾岗位、风格、语言、单双栏、照片需求及内容容量。用户提供指定模板时，优先按其实际要求适配。PDF 和视觉参考型模板先还原为原生可编辑 Word 版式，并检查实际还原效果。

### 严格验证与交付

最终 PDF 从交付的 DOCX 母版导出。脚本验证文字完整性、示例信息清理、Word 可编辑性、页数、页面尺寸及已确认照片，并独立重渲染 DOCX 与 PDF 进行逐页像素比较。完成每页视觉检查后发布两份已验证文件。

各专业应届生简历默认优先一页。信息较少时，Skill 通过动态追问挖掘真实经历并适度丰富表达；实习、项目或科研成果丰富且单页会损失重点时，Skill 会说明多页与内容精简的具体取舍，与用户协商最终篇幅，再制作和验证确认后的简历。

```mermaid
flowchart TD
    A[已有简历或个人经历] --> N[按需检测与准备文档环境]
    N --> B[动态追问与事实确认]
    B --> C[专业与招聘场景识别]
    C --> D[岗位 JD 匹配]
    D --> E[STAR 经历撰写与结构组织]
    E --> F{是否指定模板}
    F -->|是| G[适配用户模板]
    F -->|否| H[推荐本地模板]
    G --> I[生成可编辑 Word]
    H --> I
    I --> J[导出 PDF]
    I --> K[独立重新渲染]
    J --> L[自动一致性检查与逐页视觉检查]
    K --> L
    L -->|通过| M[交付 Word 与 PDF]
    L -->|需要调整| I
```

## 仓库结构

```text
.
├── README.md
├── LICENSE
├── SKILL.md
├── agents/
│   └── openai.yaml
├── references/
│   ├── majors/
│   │   └── computer-science.md
│   ├── application-contexts/
│   │   ├── index.md
│   │   ├── internet.md
│   │   ├── state-owned.md
│   │   └── research-institute.md
│   ├── intake.md
│   ├── experience-writing.md
│   ├── jd-matching.md
│   ├── resume-structure.md
│   ├── templates.md
│   ├── custom-templates.md
│   ├── template-sources.md
│   ├── environment.md
│   ├── delivery.md
│   └── quality-checklist.md
├── assets/
│   └── templates/
│       ├── catalog.json
│       └── sources.json
└── scripts/
    ├── common.py
    ├── requirements.txt
    ├── ensure_environment.py
    ├── download_templates.py
    ├── select_template.py
    ├── inspect_template.py
    ├── adapt_template.py
    ├── render_resume.py
    ├── validate_resume.py
    └── word_backend.ps1
```

`SKILL.md` 是调用入口；`references/` 存放模块化写作、适配和验证规则；`assets/templates/` 管理模板、预览与固定版本来源；`scripts/` 执行模板选择、填充、导出及严格检查。

## 快速开始

### 安装 Skill

在已安装 Git 的 Windows 环境中，打开 PowerShell 并运行以下命令。

```powershell
git clone https://github.com/Miao-wang11/agent-resume-builder-skill.git "$env:USERPROFILE\.codex\skills\resume-builder"
```

macOS 或 Linux 可运行以下命令。

```bash
git clone https://github.com/Miao-wang11/agent-resume-builder-skill.git "${CODEX_HOME:-$HOME/.codex}/skills/resume-builder"
```

也可以下载或复制整个仓库，将包含 `SKILL.md` 的目录放到 Codex 的 `skills/resume-builder` 目录。Windows 使用自定义 `CODEX_HOME` 时，请将 Skill 安装到对应目录。

### 直接使用

重新开启 Codex 会话，使 Skill 被发现，然后输入自己的简历需求。

```text
使用 $resume-builder，根据我上传的简历及目标岗位，帮我优化校招简历。
经历中有不清楚的地方请向我提问，最后交付可编辑 Word 和 PDF。
```

**通常只需安装 Skill，Python 环境和文档依赖由 Agent 自动检测与配置。** 若机器缺少文档导出软件或安装权限，Agent 会协助解决并说明所需操作。详细流程见 [运行环境与自动配置](#运行环境与自动配置)。

通过 Git 克隆安装的用户可执行 `git pull --ff-only`（在 Skill 目录中运行）更新到最新版本。通过文件复制安装的用户可从仓库获取最新文件，并更新对应 Skill 目录。


## 运行环境与自动配置

| 依赖 | 自动准备方式 |
| --- | --- |
| Codex | 使用支持本地 Skill、文件和工具调用的 Codex 环境。 |
| Python 3.11 及以上 | 优先复用 Codex 自带或系统已有的 Python，需要时协助安装。 |
| Python 文档库 | 缺少 [脚本依赖](scripts/requirements.txt) 时，在任务工作目录创建独立虚拟环境并安装，避免影响其他项目。 |
| Word / LibreOffice | 优先使用 Windows 上已安装的 Microsoft Word，或使用可用的 LibreOffice，实际测试 DOCX 转 PDF 的能力。 |
| PDF 页面预览 | 使用已有 Poppler 或随 Python 依赖安装的 PDFium，自动适配缺少 Poppler 的电脑。 |

首次处理文档时，Agent 运行 [环境预检脚本](scripts/ensure_environment.py)，验证 Python 库、真实文档导出和 PDF 页面渲染能力。合格环境会直接复用。确实需要安装的软件由 Agent 根据系统及权限协助配置；用户也可以直接进行纯文字的简历诊断和内容优化。完整机制见 [环境自动准备](references/environment.md)。

已在 Windows 和 Microsoft Word 环境验证已有运行时复用、隔离环境依赖安装、PDFium 渲染后备路径及 Word 与 PDF 一致性。LibreOffice 也提供导出路径。PDF 直接转 DOCX 的自动重排需要 Microsoft Word，其他环境可根据版式重建原生可编辑 Word 文档。复杂图像型 PDF 模板需要视觉或 OCR 结构信息，实际还原效果取决于版式、字体和 Word 能表达的布局结构。

## 可选模板资源

默认模板可以直接使用。需要扩充模板库时，可让 Agent 下载缺少的资源，开发者也可以在已准备好 Python 的环境中，从 Skill 目录运行以下命令。

```text
python scripts/download_templates.py
```

仓库随附可分发的模板资源并保留上游许可。下载脚本依据 [固定版本来源清单](assets/templates/sources.json) 获取额外文件并校验 Git blob 哈希，也可以通过 `--source` 仅下载指定来源，通过 `--render-previews` 为缺失的 Word 模板生成预览。命令中的 `python` 使用环境预检返回的实际解释器路径。

## 使用示例

```text
使用 $resume-builder，帮我根据上传的简历制作 Java 后端开发校招简历，
目标是互联网企业，并输出可编辑 Word 和 PDF。
```

```text
使用 $resume-builder，我是计算机专业应届生，准备投递央国企信息化岗位。
根据招聘公告帮我确认应该展示哪些个人信息，并优化简历。
```

```text
使用 $resume-builder，帮我针对研究院算法研发岗位优化科研、项目和论文经历。
我希望采用学术型版式，真实成果和信息不足的地方可以向我追问。
```

```text
使用 $resume-builder，沿用我上传的 PDF 简历模板，重新组织其中的内容，
最终输出同版式的可编辑 Word 和 PDF。
```

## 自动化脚本

| 脚本 | 用途 |
| --- | --- |
| `ensure_environment.py` | 复用已有 Python 或自动安装缺失依赖，实测 DOCX 导出和 PDF 页面渲染。 |
| `download_templates.py` | 从固定上游提交下载或验证模板资源。 |
| `select_template.py` | 按岗位、招聘场景、视觉风格和内容容量推荐本地模板。 |
| `inspect_template.py` | 分析 DOCX/PDF 的文字、排版、段落、图片及可用结构。 |
| `adapt_template.py` | 复用 Word 模板或将 PDF 版式重建为可编辑 Word。 |
| `render_resume.py` | 填充最终确认的简历数据，生成暂存 DOCX 和 PDF。 |
| `validate_resume.py` | 校验成稿、独立重渲染及验证后发布。 |

例如，已准备好 Python 后，可以推荐符合央国企工程岗位需求的专业模板：

```powershell
python scripts/select_template.py --purpose state-owned --purpose engineering --style professional --language zh --photo yes
```

完整的数据结构、模板映射和生成命令见 [文件生成与交付](references/delivery.md)，招聘场景规则见 [通用招聘场景模块索引](references/application-contexts/index.md)。

## 质量标准

- 经历真实、个人贡献和团队贡献准确，STAR 表达清晰。
- 简历结构符合目标招聘场景与岗位要求，保留用户指定模板的视觉特征。
- 简历正文可编辑、PDF 文字可正常提取，内容和版式逐页一致。
- 内容残留、缺失字段、分页、裁切、重叠等问题检查通过后，才向用户交付 DOCX 与 PDF。

## 模板来源与开源许可

本项目自身编写的 Skill 规则、说明和脚本采用 [MIT License](LICENSE)。第三方模板、样例、许可证及其原有权利声明遵循对应上游许可；参考 [模板来源与用途](references/template-sources.md) 和 [来源清单](assets/templates/sources.json) 获取具体信息。

本仓库使用的部分模板集合包含不同来源的样例及图形；这些资源采用上游下载方式获取，并按其许可和使用说明使用。HICV 模板的来源署名和分发条件等继续适用。

欢迎通过 GitHub Issues 提出新的专业模块、招聘场景、模板建议或问题反馈。

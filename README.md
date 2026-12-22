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

```mermaid
flowchart TD
    A[已有简历或个人经历] --> B[动态追问与事实确认]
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
│   ├── delivery.md
│   └── quality-checklist.md
├── assets/
│   └── templates/
│       ├── catalog.json
│       └── sources.json
└── scripts/
    ├── common.py
    ├── requirements.txt
    ├── download_templates.py
    ├── select_template.py
    ├── inspect_template.py
    ├── adapt_template.py
    ├── render_resume.py
    ├── validate_resume.py
    └── word_backend.ps1
```

`SKILL.md` 是调用入口；`references/` 存放模块化写作、适配和验证规则；`assets/templates/` 管理模板、预览与固定版本来源；`scripts/` 执行模板选择、填充、导出及严格检查。

## 环境要求

- Codex Desktop 或支持本地 Skill、文件和工具调用的 Codex 环境。
- Python 3.11 或以上，安装 [脚本依赖](scripts/requirements.txt)。
- Windows + Microsoft Word（推荐，已进行实际 Word 自动化生成及逐页一致性测试）。
- Poppler 的 `pdftoppm` 命令，用于 PDF 页面渲染及视觉核验。
- 在其他环境中可使用已配置的 LibreOffice 进行 DOCX 到 PDF 导出；PDF 直接转 DOCX 的 Word 路径需要 Microsoft Word。

复杂图像型 PDF 模板需要提供视觉或 OCR 结构信息，实际还原效果取决于版式、字体和 Word 能表达的布局结构。最终生成的两种交付文件使用同一 DOCX 母版。

## 安装与使用

### 1. 安装 Skill

Windows PowerShell：

```powershell
git clone https://github.com/Miao-wang11/agent-resume-builder-skill.git "$env:USERPROFILE\.codex\skills\resume-builder"
cd "$env:USERPROFILE\.codex\skills\resume-builder"
python -m pip install -r scripts/requirements.txt
```

如果使用 Codex 自带的工作区运行时，可直接使用其中已配置的 Python 及文档依赖。自定义 `CODEX_HOME` 的环境请将项目安装到对应的 `skills/resume-builder` 目录。

### 2. 补齐可选模板库

```powershell
python scripts/download_templates.py
```

公开仓库随附可分发的模板资源并保留上游许可。对于按上游来源获取的模板，下载脚本依据 [固定版本来源清单](assets/templates/sources.json) 直接获取文件并校验 Git blob 哈希；也可以通过 `--source` 仅下载指定来源，并使用 `--render-previews` 为缺失的 Word 模板生成预览。默认基础模板可直接使用。

### 3. 调用 Skill

重新开启 Codex 会话或刷新 Skill 后，即可通过 `$resume-builder` 调用。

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
| `download_templates.py` | 从固定上游提交下载或验证模板资源。 |
| `select_template.py` | 按岗位、招聘场景、视觉风格和内容容量推荐本地模板。 |
| `inspect_template.py` | 分析 DOCX/PDF 的文字、排版、段落、图片及可用结构。 |
| `adapt_template.py` | 复用 Word 模板或将 PDF 版式重建为可编辑 Word。 |
| `render_resume.py` | 填充最终确认的简历数据，生成暂存 DOCX 和 PDF。 |
| `validate_resume.py` | 校验成稿、独立重渲染及验证后发布。 |

例如，推荐符合央国企工程岗位需求的专业模板：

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

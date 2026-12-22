# 模板选择与资源库

## 模板资源

实际简历模板及设计资源统一存放在 [assets/templates](../assets/templates/) 目录。用于正式交付的模板需要支持可编辑 Word 和 PDF 的一致版式生成，并适配所选内容结构。

## 模板库索引

- [模板目录 catalog.json](../assets/templates/catalog.json) 是可检索的模板清单，记录求职用途、风格、语言、栏式、内容容量、照片区域、预览及适配路径。
- [来源清单 sources.json](../assets/templates/sources.json) 记录各上游仓库、固定提交、授权信息和实际导入文件的 Git blob 校验值。[模板来源与用途](template-sources.md) 提供各资源库的维护及适用范围说明。

部分公开版模板资源通过 `scripts/download_templates.py` 从固定上游提交获取。未下载的模板条目仍保留在目录索引中；如果用户明确选择尚未获取的模板，经确认的网络下载和本地适配完成后再进行制作。自动推荐优先使用已存在的模板文件，缺少预览时可以对选定的本地模板进行渲染检查。

资源库目前包含基础 Typst 模板，并精选 Reactive Resume、Awesome-CV、RenderCV、JadeAI、Devcelio Resume Template、ResumeCollection、Awesome-PhD-CV、LLM-Resume-Template、Academic-Resume-Template 和 HICV 的样式资源。通过索引按需加载具体模板和预览，优先使用验证后可转成原生 Word 文档的资源。

### Basic Resume（Typst）

| 属性 | 内容 |
| --- | --- |
| 本地目录 | [basic-typst-resume-template](../assets/templates/basic-typst-resume-template/) |
| 上游来源 | [stuxf/basic-typst-resume-template](https://github.com/stuxf/basic-typst-resume-template) |
| 上游版本 | `0.2.10` |
| 导入提交 | `96079881f720bca9aed80c0af5f147e528ad3a27` |
| 许可证 | [Unlicense](../assets/templates/basic-typst-resume-template/LICENSE) |
| 适用方向 | 简洁的通用应届生、计算机及技术类简历设计参考 |
| 资源类型 | Typst 排版源码、示例文档及上游使用说明 |

- [示例入口 main.typ](../assets/templates/basic-typst-resume-template/template/main.typ) 提供简历信息及正文示例。[src/lib.typ](../assets/templates/basic-typst-resume-template/src/lib.typ) 和 [src/resume.typ](../assets/templates/basic-typst-resume-template/src/resume.typ) 提供本地排版实现。
- [示例简历 PDF](../assets/templates/basic-typst-resume-template/example-resume.pdf) 用于查看原始版式，[README.md](../assets/templates/basic-typst-resume-template/README.md) 提供上游使用说明。
- 上游定位为简洁、注重 ATS 解析的标准简历，原始示例使用英文内容、US Letter 纸张及 Typst 包导入。用于国内校招时根据专业模块适配中文字体、A4 纸张和内容组织。
- 已提供基于该视觉设计的 A4 可编辑 Word 排版实现，生成和验证使用统一的 DOCX 母版。原始 Typst 源码作为模板资源保留。

## 模板选择依据

按以下优先级确定排版模板：

1. 目标招聘方规定使用固定报名表、申请表或特定模板时，优先适配该指定格式。
2. 用户上传并指定用于排版的 Word 或 PDF 模板，按 [用户模板适配](custom-templates.md) 处理。
3. 用户明确指定的资源库模板，例如已有 Typst 模板。
4. 未指定模板时，根据专业、招聘场景、目标岗位、经历容量和用户偏好匹配资源库中的适用模板。

用户仅上传已有简历用于提供个人经历或诊断时，依据当前任务和用户表达的排版意图判断是否沿用其样式。

### 按用户需求选版式

| 用户需求 | 优先考虑的模板与样式 |
| --- | --- |
| 国内实习、校招、计算机开发 | 简洁、专业、单栏、正文可顺序提取；Basic Resume、HICV 极简无照片、RenderCV Engineeringresumes 等。 |
| 互联网企业招聘 | 按岗位和经历强度强调技能与实践，优先简洁、阅读顺畅的版式；Basic Resume、RenderCV、HICV 极简等。 |
| 央国企招聘 | 官方指定表格，或稳重、信息明确的正式单栏/表格式模板；依据实际要求选择含资格信息、照片区域及校园荣誉空间的 HICV 等模板。 |
| 研究院所科研岗 | Academic Resume、Awesome-PhD-CV、RenderCV 学术风格等，便于展示研究方向、成果及科研信息。 |
| 研究院所工程研发或技术支撑岗 | 简洁、正式的工程技术版式；RenderCV 工程主题、HICV 专业模板、Basic Resume 等。 |
| 对专业排版和颜值有较高要求 | Awesome-CV、RenderCV 的经典、现代或有节制的强调色样式。根据内容容量选择线条、标题与配色。 |
| AI、算法、大模型、Agent | LLM Resume、RenderCV 工程型、与目标方向相关的技术型模板。突出科研和技术项目所需的信息空间。 |
| 考研、保研、留学、科研 | Academic Resume、Awesome-PhD-CV、HICV 研究生复试及 RenderCV Harvard 等学术型版式。根据论文、科研、竞赛内容决定一页或多页。 |
| 商务、运营、职能岗位 | HICV 相关职业模板、专业商务型或简约现代模板，留出活动、实践及细分成果的展示位置。 |
| 创意、设计或明确偏好色彩与双栏 | 在满足招聘要求、可读性和用户照片偏好的前提下，考虑 JadeAI、Reactive Resume、ResumeCollection 等现代和视觉风格资源。 |

根据已确认的用户目标和材料，为候选模板建立优先级：

1. 明确目标岗位、投递场景、语言以及招聘方是否要求特定格式。根据 [招聘场景索引](application-contexts/index.md) 查阅对应场景的模板策略。
2. 评估经历数量、核心内容密度、页数目标、是否需要照片和资格字段，匹配合适的栏目空间。互联网、央国企、研究院所根据场景及具体岗位采用相应版式策略。
3. 尊重用户对简约、经典、现代、学术、创意、彩色或商务专业的明确偏好，以及单双栏和照片的要求。
4. 运行本地选模板脚本获得优先候选与对应预览。用户有明确偏好且候选可稳定适配时直接制作；风格存在重要差异而用户尚未确定时，展示两至三种有代表性的预览供选择。
5. 以实际选中模板为设计依据，通过 Word 适配、内容填充和严格交付验证。来源样例中的姓名、头像、经历、联系方式、无关链接等均应按实际用户素材处理，并保留所需的授权和来源记录。

### 选模板脚本

```text
python scripts/select_template.py --purpose tech --purpose campus --style minimal --language zh --layout single --photo no --pages 1 --capacity medium
python scripts/select_template.py --purpose internet --purpose tech --style minimal --language zh --photo no
python scripts/select_template.py --purpose state-owned --purpose engineering --style professional --language zh --photo yes
python scripts/select_template.py --purpose research-institute --purpose research --style academic --language zh --capacity high
python scripts/select_template.py --purpose graduate --purpose research --style academic --language zh --capacity high
python scripts/select_template.py --purpose creative --style modern --include-visual --limit 3
python scripts/select_template.py --id hicv-minimal-027
```

参数包括招聘场景（`internet`、`state-owned`、`research-institute`）、岗位和用途（如 `campus`、`internship`、`tech`、`ai`、`engineering`、`graduate`、`research`、`international`、`business`、`creative`）、风格、语言、单栏/双栏/表格式、内容容量、是否需要照片及页数。场景与岗位标签可以组合。`--id` 用于用户指定的库内模板，`--uploaded-template` 用于用户已经指定的 Word 或 PDF 文件。

默认候选优先使用可直接编辑的 DOCX、已有 Word 母版的 Typst 设计和具有可查看 PDF 样例的源码模板。用户明确偏好其他视觉风格时，使用 `--include-visual` 扩展到图库、LaTeX 源码及组件参考；这些资源需要先建立并核验可编辑 Word 母版。脚本负责推荐，最终选型以清晰可读、岗位适配、用户偏好和实际排版结果为准。

## 后续扩充

后续新增模板时，将实际文件、授权及来源记录纳入资源库，并在 `catalog.json` 增加样式条目。注册后即可参加适配性推荐。

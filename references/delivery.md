# 文件生成与交付

## 完整简历的两种交付文件

| 文件 | 交付要求 |
| --- | --- |
| PDF | 可直接投递，固定排版，文字清晰可读。 |
| DOCX | 内容与交付的 PDF 一致，文字及相关结构可正常编辑。 |

## 技术路线

使用可编辑 Word 作为排版母版，由同一份 Word 文档导出 PDF，检查两者的渲染一致性。记录生成和渲染所需的字体及运行环境。

根据本次采用的模板识别生成母版的途径：

| 模板来源 | 排版母版生成途径 |
| --- | --- |
| 用户 Word 模板 | 直接在原模板副本上保留格式并填充数据。 |
| 用户 PDF 模板 | 依据原 PDF 的视觉结构还原为可编辑 Word 模板并填充数据。 |
| 资源库 Typst 模板 | 保留 Typst 源码，为相应模板建立或复用与其视觉设计匹配的 Word 母版。当前默认实现为 Basic Resume 风格的中文 A4 排版。 |
| 资源库 Word 模板 | 按 [模板选择](templates.md) 确定资源，根据本地预览及实际 DOCX 建立填充映射。 |
| 资源库 LaTeX、YAML 等 PDF 型模板 | 使用所选样例 PDF 作为排版参考，或者按源码生成样式预览；还原可编辑 Word 母版。 |
| 资源库组件及视觉参考模板 | 根据所选的具体模板源码及预览建立对应的可编辑 Word 布局，检查其实际还原效果后填充。 |

用户模板适配的详细要求见 [用户模板适配](custom-templates.md)。程序依赖及中间数据在工作目录内使用，正式交付目录只包含 DOCX 和 PDF。

## 自动化组件

- `scripts/ensure_environment.py`：自动检测运行时、补齐缺失的 Python 依赖并验证文档导出及页面渲染能力。
- `scripts/select_template.py`：依据求职场景、用户审美、语言、布局及内容容量推荐模板，并定位实际资源和预览。
- `scripts/inspect_template.py`：识别并解析用户上传的 Word 或 PDF 模板。
- `scripts/adapt_template.py`：适配或重建可编辑 Word 模板，建立内容填充映射。
- `scripts/render_resume.py`：读取结构化数据和模板，在独立暂存目录生成待校验 Word 与 PDF。
- `scripts/validate_resume.py`：检查文档内容、文件完整性、页面和排版一致性。

## 脚本执行流程

先按 [环境自动准备](environment.md) 执行预检并读取返回的 `python` 和 `engine`。以下所有命令的 `python` 均使用检测返回的实际解释器路径，生成脚本的 `--engine` 参数使用预检通过的引擎。Windows 本机 Word 可通过随附的后台 PowerShell 组件导出同一份 DOCX，其他环境可使用 LibreOffice。页面渲染在没有 `pdftoppm` 时自动使用 Python 的 PDFium。

### 1. 组织内部简历数据

将根据专业、JD 和 STAR 规则确定的最终文字写入工作目录的 `resume.json`。已有简历、原始经历描述和追问得到的材料作为事实依据，充分理解并适度优化表达后，只有基于已确认事实的正式文字进入简历数据。基本结构如下；每项填入用户实际确认的信息。

```json
{
  "name": "姓名",
  "phone": "手机号",
  "email": "邮箱",
  "target": "求职意向",
  "sections": [
    {"title": "教育背景", "entries": [{"title": "学校", "subtitle": "专业及学历", "date": "起止时间"}]},
    {"title": "专业技能", "bullets": ["确认过的技术能力"]},
    {"title": "项目经历", "entries": [{"title": "项目名", "date": "起止时间", "technology": "实际技术栈", "description": "任务与背景", "bullets": ["个人行动和成果"]}]}
  ]
}
```

支持可选顶层字段 `location`、`availability`，各经历条目也可仅使用需要的字段。招聘场景要求额外个人信息时，可增加 `personal_details` 数组，元素为 `{"label": "政治面貌", "value": "用户真实身份"}` 这样的字段及已确认值。英语等级、毕业时间等也可按实际版式放在该数组、教育背景或证书模块。只有需要在简历内展示且用户实际提供照片时，才增加 `photo` 字段，值为真实 PNG/JPEG 照片路径（相对于简历数据文件或绝对路径）。确定不应进入简历的素材时直接在策划阶段剔除，所有进入数据的有效文字及指定照片需通过最终完整性检查。

### 2. 适配用户模板（需要时）

```text
python scripts/inspect_template.py input.pdf --output profile.json --preview-dir reference-pages
python scripts/adapt_template.py input.pdf --output template.docx --inspect profile-docx.json
python scripts/inspect_template.py input.docx --output profile-docx.json
```

PDF 默认优先用 Word 重排为可编辑结构。如果还原效果不满足版式需要，使用 `--method layout --layout profile.json` 依据提取或视觉识别的页面几何信息重建。扫描件需要由 Skill 先准备含文字及坐标的视觉/OCR 布局数据。用户无需设置占位符。

Skill 依据 `profile-docx.json` 的段落 ID 及用户的实际内容制作 `mapping.json`。支持保留格式的精确文字替换、整段替换、复制段落和重复经历块。例如：

```json
{
  "operations": [
    {"id": "body:0", "replace": [{"old": "原示例姓名", "new": "实际姓名"}]},
    {"id": "body:3", "text": "适用于同一段落样式的新内容"},
    {"id": "body:4", "lines": ["第一条新经历", "第二条新经历"]},
    {"id": "body:5", "delete": true}
  ],
  "allowed_static_text": ["电话：", "技术栈："],
  "forbidden_text": ["待移除的示例个人信息"]
}
```

含有复杂混合格式的段落使用分别针对文字区间的 `replace` 映射。多段经历等连续的重复块可使用 `op: "repeat"`、`ids`（连续的原段落 ID）及 `copies`（每个复制块对应的 `text` 或 `replace` 编辑序列）。映射保留实际模板的段落与文本样式。`allowed_static_text` 仅收录经过确认的模板固有标签，`forbidden_text` 收录实际需要清除的示例个人信息。

模板中存在旧联系链接时根据检测到的链接 ID 和文档部件，通过 `hyperlinks` 映射中的 `part`、`id`、`old`、`new` 字段更新链接目标。仅当原始模板的栏目确实使用行内标题时，在 `inline_section_titles` 中列出对应的栏目标题。其他栏目标题应是独立段落。

若用户需要替换模板中的示例头像，先通过 `inspect_template.py` 的 `images` 字段识别实际图片关系。对于可以唯一定位的模板照片，在 `mapping.json` 中增加 `"photo": {"part": "/word/document.xml", "id": "rId9"}`（按实际检测结果填写），使用 `resume.json` 中已确认的照片替换。需要移除唯一可定位的示例图片时，在 `remove_images` 数组中填写相同形式的图片位置。复杂组合图形或缺少照片位的模板先完成原生 Word 布局适配。最终检查会核对已确认照片实际嵌入文档，并通过视觉检查确认其位置及比例。

### 3. 暂存与严格检查

```text
python scripts/render_resume.py --data resume.json --work-dir work-resume --engine word
python scripts/render_resume.py --data resume.json --template template.docx --mapping mapping.json --work-dir work-resume --engine word
python scripts/validate_resume.py check --work-dir work-resume --max-pages 1
```

任选对应模板来源的生成命令；如果预检结果为 `libreoffice`，将示例中的 `--engine word` 改成 `--engine libreoffice`。使用用户原 PDF 作为模板时，在检查命令增加 `--reference input.pdf` 以提供原版式的视觉对照。

依据 [应届生篇幅决策](resume-structure.md#应届生篇幅决策) 先确定本次简历的目标页数，再将相应上限传入 `--max-pages`。如果预计重要经历无法在清晰的一页内完整呈现，先向用户说明应届生优先一页、经历丰富可多页，以及增加篇幅与精简部分经历的实际取舍，协商确定最终方案后执行对应的生成和检查。例如确定采用两页时，执行 `python scripts/validate_resume.py check --work-dir work-resume --max-pages 2`。其他页数同理。所有实际交付页面均须通过检查。

初次渲染超过一页时，检查报告页数及实际分页，优先修复不必要的换行、空白和版面问题。如果维持一页会牺牲重要项目或实习的关键表达，及时与用户讨论具体取舍；按已确认的多页或精简方案调整内容、模板和页数上限，再运行校验。协商中的候选文件可以内部暂存，正式交付以用户确认的方案为准。页数有明确约束的申请按其约束处理。

自动检查包括 DOCX 编辑限制、数据完整性、残留或未经确认的文字、PDF 文本可提取性、字形及页面边界、页数和页面尺寸。独立重新渲染最终 DOCX，逐页与待交付 PDF 进行像素比较。自动报告记录对应文件散列值及检查结果。

在自动校验通过后，以报告所列的页面图片逐页检查裁切、重叠、字体、段落层级、分栏、空白、换行和模块布局。用户指定模板时对照原模板渲染，必要时修复成稿并重新执行校验。

### 4. 发布正式交付文件

完成每页视觉检查且自动报告通过后，从报告所指向的暂存文件发布到新的交付目录：

```text
python scripts/validate_resume.py publish --report work-resume/qa-<id>/validation.json --output-dir final-resume --name 简历 --visual-reviewed
```

`--visual-reviewed` 表示执行者已经实际查看并确认报告中的全部页面。发布时复核自动通过状态和文件散列值，只写入验证过的 `简历.docx` 与 `简历.pdf`。报告、渲染图及中间文件保留在内部工作目录。校验失败、文件变化或未完成视觉检查时继续处理问题后再发布。

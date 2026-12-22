# 模板来源与用途

模板资源按实际用途精选导入。各仓库的固定提交、资源清单、文件校验值及上游授权记录见 [sources.json](../assets/templates/sources.json)。可供选择的具体样式和本地预览见 [catalog.json](../assets/templates/catalog.json)。

使用公开仓库版本时，部分模板集合通过固定来源下载到本地。运行 `python scripts/download_templates.py` 可补齐全部清单资源；`--source` 可指定其中某个集合，`--render-previews` 可为缺失的 Word 样式生成预览。模板选择脚本会优先推荐实际可用的本地资源。

## 本地资源库

| 来源 | 收录资源 | 优先应用 | Word 适配方式 |
| --- | --- | --- | --- |
| [Basic Resume](https://github.com/stuxf/basic-typst-resume-template) | [完整 Typst 模板](../assets/templates/basic-typst-resume-template/) | 通用应届与技术简历 | 已实现中文 A4 Word 排版母版 |
| [Reactive Resume](https://github.com/reactive-resume/reactive-resume) | [18 种官方版式预览](../assets/templates/reactive-resume/) | 专业、现代、双栏、创意 | 根据选定预览重建原生 Word 布局 |
| [Awesome-CV](https://github.com/posquit0/Awesome-CV) | [求职及学术 LaTeX 源码和 PDF 样例](../assets/templates/awesome-cv/) | 技术、工程与专业排版 | 以 PDF 样例适配 Word |
| [RenderCV](https://github.com/rendercv/rendercv) | [9 套主题 YAML 与对应 PDF](../assets/templates/rendercv/) | 技术、理工科、工程、学术与国际求职 | 以所选主题 PDF 适配 Word |
| [JadeAI](https://github.com/LingyiChen-AI/JadeAI) | [14 个代表性模板组件与预览](../assets/templates/jadeai/) | 国内求职、专业、开发、商务、创意 | 根据模板组件及预览建立 Word 版式 |
| [Devcelio Resume Template](https://github.com/devcelio/resume-template) | [英文 LaTeX 模板及说明](../assets/templates/devcelio-resume-template/) | 技术与英文简历 | 从源码生成样例版式后适配 Word |
| [ResumeCollection](https://github.com/mmmlllnnn/ResumeCollection) | [9 份中文 Word 及预览图](../assets/templates/resume-collection/) | 实习、校招、开发和装饰风格 | 在 DOCX 工作副本中定向填充 |
| [Awesome-PhD-CV](https://github.com/LimHyungTae/Awesome-PhD-CV) | [Jake、Deedy、Research CV 示例](../assets/templates/awesome-phd-cv/) | 科研、研究生、技术与国际求职 | 以对应 PDF 适配 Word |
| [LLM-Resume-Template](https://github.com/adongwanai/LLM-Resume-Template) | [模型、Agent、中文 LaTeX 源码及 PDF](../assets/templates/llm-resume-template/) | AI、算法、大模型、Agent | 以共同样例 PDF 及源文件设计适配 Word |
| [Academic-Resume-Template](https://github.com/MLNLP-World/Academic-Resume-Template) | [5 份中英文 Word 学术模板](../assets/templates/academic-resume-template/) | 考研、保研、留学、科研 | 原生 Word 格式填充及核验 |
| [HICV Word 简历模板库](https://github.com/HICV-CN/hicv-word-resume-templates) | [13 份精选 Word 与原生预览](../assets/templates/hicv-word-resume-templates/) | 国内校招、工程、实习、研究生复试、英文求职 | 原生 Word 格式填充及核验 |

项目型资源的导入以模板、样例和必要说明为主。源码型模板的视觉参考优先使用上游现有 PDF；部分复杂 LaTeX 示例的可选字体、图像及编译依赖可按所需文件从上游获取。

## 来源、许可与样例检查

- 保留上游的许可证、README、作者署名及固定提交记录。LLM Resume 的 README 标明 CC BY 4.0；Awesome-PhD-CV 的 README 逐项列出不同变体的许可证，适配具体变体时查阅对应声明。涉及授权的判断以实际来源文件为依据。
- HICV 的上游许可要求保留 HICV.cn 来源，且列明非商业模板分发用途；保留原始模板及来源记录，公开分享模板库或改变使用方式时按相应许可核实。
- Academic Resume 上游 README 明确资源可免费下载使用，仓库未提供独立的许可证文件。本项目公开版本以固定来源下载方式提供本地制作资源；分发模板需核实其分发授权。
- ResumeCollection 及部分其它样例带有模板网站标签、示例头像或其他示例个人数据。公开版本通过固定来源获取 ResumeCollection 精选文件，实际生成前核查并替换用户相关内容，保持必要的来源记录。若装饰或来源标识与用户求职需求不匹配，选择其他合适模板。
- 资源库含 Word 原生模板、PDF 设计参考、源码和纯视觉参考。源模板使用的纸张、字体、示例内容、照片和页数可能与目标岗位不同；通过 [模板适配](custom-templates.md) 和 [文件交付](delivery.md) 实现最终 PDF 与可编辑 Word 的严格一致性验证。

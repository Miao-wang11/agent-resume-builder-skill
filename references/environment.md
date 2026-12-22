# 环境自动准备

用户安装 Skill 后可以直接提出简历需求。由 Agent 在实际需要处理文件时准备运行环境；纯文字建议无需安装工具。

## 自动检测与配置

1. 优先通过当前 Agent 提供的工作区依赖工具（如 Codex 的 `load_workspace_dependencies`）获取其现有 Python 可执行文件的完整路径。若当前平台没有此工具，再检查系统的 `python3`、`py -3`、`python` 或已有虚拟环境，选择 Python 3.11 及以上。使用当前环境的实际路径，避免写死某个 Codex 版本的安装目录。
2. 在用户任务工作目录下，使用找到的 Python 运行 Skill 的 `scripts/ensure_environment.py`（脚本可使用绝对路径）。完整的 DOCX/PDF 交付运行默认检查。仅解析和选择模板时可以先用 `--python-only`，随后在生成文件前运行完整检查。`--check-only` 可用于只检查、不安装缺失库的诊断。

   ```text
   python scripts/ensure_environment.py
   python scripts/ensure_environment.py --python-only
   ```

   命令中的 `python` 表示第一步找到的真实解释器。如脚本所在目录与任务工作目录不同，使用脚本绝对路径。预检会检查 Python 版本、实际导入 `python-docx`、`pdfplumber`、`Pillow` 及 PDFium，优先复用满足要求的现有环境。确实缺少库时，自动在任务工作目录的 `.resume-builder-env` 创建独立虚拟环境并安装 [requirements.txt](../scripts/requirements.txt)，随后再次检查；也可以通过 `--venv-dir` 指定专用环境目录。已有合格环境直接复用。
3. 读取脚本输出的 JSON。`status: ready` 表示相应检查已通过，使用返回的 `python` 完整路径执行本次任务的后续所有 Python 脚本。完整检查还会用临时测试 DOCX 实际导出 PDF、确认文字可提取并渲染页面，输出 `engine`（`word` 或 `libreoffice`）及 `pdf_renderer`（`Poppler` 或 `PDFium`）。将 `engine` 传给简历生成脚本的 `--engine` 参数。仅检查 Python 时没有导出引擎结果。

## 环境缺失时的处理

- 找不到适用 Python 时，先尝试 Agent 自带的其他运行时或已有的 `uv` 等环境管理器。确实需要安装 Python 时，根据操作系统使用可用的官方安装渠道或包管理器，按当前执行环境的权限流程请求必要授权，并在安装完成后重新检测。因环境还不具备 Python 时，Agent 负责此步骤。
- `dependencies_missing` 或 `dependency_setup_failed` 时，检查项目环境的写入权限、Python 的 `venv` / `pip` 是否可用、软件包索引和网络访问。若需要安装权限或联网授权，按当前执行环境的权限流程处理；修复后重试完整预检。依赖安装局限于 Skill 专用环境，避免修改系统 Python 或其他项目的依赖。
- `renderer_unavailable` 时，查看报告中的实际错误。Windows 优先使用已安装且可正常启动的 Microsoft Word COM，并尝试已有 LibreOffice。自动查找常见的 LibreOffice 安装位置。若没有可用的 Word 或 LibreOffice，可在权限允许的情况下通过系统包管理器安装 LibreOffice 并重新验证。Microsoft Word 需由用户按其授权和使用需求取得；维护已打开的用户文档，遇到 COM 实例冲突时先协商处理。PDF 转 Word 的自动重排能力仍依赖 Microsoft Word；其他情况下使用可编辑版式重建流程。
- PDF 栅格化优先使用可用的 `pdftoppm`，缺少 Poppler 时自动使用随 pdfplumber 安装的 PDFium；无需为此单独安装 Poppler。用同一环境执行一次任务的生成、预览与一致性校验。

环境恢复后继续制作，无需让用户重复提供简历信息。如果无法取得必要的渲染工具或权限，向用户说明实际缺失项并继续可完成的内容优化。只有通过 [文件生成与交付](delivery.md) 中的完整校验及视觉检查后才能正式交付文件。

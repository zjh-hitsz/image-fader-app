# GitHub Release Report

## 发布结果

- 仓库：`zjh-hitsz/image-fader-app`
- 可见性：Public
- 仓库地址：https://github.com/zjh-hitsz/image-fader-app
- 版本：`v1.0.0`
- Release：https://github.com/zjh-hitsz/image-fader-app/releases/tag/v1.0.0
- Windows 下载文件：`ImageFader.exe`
- 校验文件：`SHA256SUMS.txt`

## 原项目审计

审计在整理前以只读方式执行，输出保存在原项目外部。审计前后完整清单 SHA-256 一致，因此原项目在审计阶段未发生改动。

- 共观察到 7,508 个目录项、7,133 个文件和 375 个目录
- 未发现符号链接、目录联接、无权限项或漏扫项
- 有效项目文件为入口、处理模块、GUI 模块、测试、依赖清单、PyInstaller spec、构建脚本和 README
- `.venv/`、`build/`、`__pycache__/` 等占据绝大多数文件，属于环境、构建或缓存内容，不纳入 Git
- `dist/` 中只有 `ImageFader.exe`，没有旁置 DLL、资源文件或其他运行依赖
- PyInstaller spec 使用 `EXE(... a.binaries, a.datas ...)` 单文件模式；归档检查确认 Qt、Pillow、VC Runtime 和平台插件已嵌入 EXE
- 原项目包含 7 项图片处理测试和 2 项 GUI 冒烟测试

## 源码与依赖

程序入口为 `app.py`。主要源码如下：

- `image_fader/processing.py`：Pillow 图片读取、淡化、白底透明化和保存
- `image_fader/ui.py`：PyQt6 GUI、拖放、预览、参数调节和导出
- `tests/test_processing.py`：图片处理测试
- `tests/test_ui_smoke.py`：GUI 冒烟与窗口定位测试

直接运行依赖固定为：

- Pillow 12.3.0
- PyQt6 6.11.0

构建依赖固定为 PyInstaller 6.21.0。本次构建使用 64 位 Python 3.12.13。

## 隐私与安全检查

发布前逐一检查了所有待提交文本文件，并按私钥、GitHub token、API Key、访问令牌、密码、Cookie、邮箱地址和个人用户目录路径模式扫描。

- 未发现 API Key、密码、Cookie、token、私钥或账号凭据
- 未发现个人邮箱或个人用户目录路径
- 未提交虚拟环境、Python cache、PyInstaller 临时目录、旧 `dist/` 或其他构建垃圾
- 源码中的 `C:\Windows` 仅用于 Windows 系统字体回退，是通用系统位置，不是个人路径
- 应用不联网、不上传图片，也不调用远程 API

## 构建与验证

### 原始 EXE

- 文件名：`ImageFader.exe`
- 类型：Windows x64 PyInstaller 单文件程序
- 大小：44,216,490 bytes
- SHA-256：`af3f7fd26d5b8b83e2954be89e53efe2eb5e46169a23c18b8505660f6b84d563`
- 将 EXE 单独复制到空目录后启动，运行 8 秒未异常退出，证明不依赖原 `dist/` 中的其他文件

### 重新构建 EXE

- 运行 `build/build_exe.ps1` 前后共执行 9 项测试，全部通过
- PyInstaller 构建成功，输出为一个 `dist/ImageFader.exe`
- 文件大小：44,226,876 bytes
- SHA-256：`bf46203bad5ef103cdecff54aea340d0b72681a8087d6167293558e856b41974`
- 将重建 EXE 单独复制到空目录后启动，运行 10 秒未异常退出
- 隔离目录中只有 `ImageFader.exe`；启动后观察到 PyInstaller 父/子进程，结束验证时已全部关闭
- PyInstaller 警告仅涉及 Windows 上不可用的 POSIX 模块和 Pillow 可选插件，未发现本程序必需模块缺失

GitHub Release 上传的是上述重新构建并验证的 EXE，同时上传 `SHA256SUMS.txt` 供下载后校验。

## 维护建议

后续修改建议遵循语义化版本：

1. 修改源码并补充或更新测试。
2. 更新 `image_fader/__init__.py` 中的版本号和 `CHANGELOG.md`。
3. 运行 `python -m unittest discover -s tests -v`。
4. 运行 `build/build_exe.ps1` 重新构建并取得 SHA-256。
5. 提交并推送源码，创建新的 Git tag 和 GitHub Release。
6. 将新 EXE 与 `SHA256SUMS.txt` 上传为 Release assets，并在另一目录做一次隔离启动验证。

版本规则建议：修复错误使用补丁号（如 `v1.0.1`），新增兼容功能使用次版本号（如 `v1.1.0`），不兼容改动使用主版本号（如 `v2.0.0`）。

# Image Fader

Image Fader 是一个面向 Windows 的本地图片淡化/透明化小工具，适合处理科研论文、示意图和 PPT 素材。程序使用 Python、PyQt6 与 Pillow 编写；图片只在本机处理，不联网、不上传，也不调用 AI 接口。

## 功能

- 导入或拖放 PNG、JPG、JPEG、WEBP 图片
- 0%–100% 调节整体淡化程度，并提供 30% / 50% / 70% 预设
- 左右对照实时预览，保存时使用原始分辨率
- 普通模式将图片向白色淡化，可导出 PNG 或高质量 JPG
- 透明模式去除白色/近白色背景，并降低前景透明度
- 白色容差可调，透明模式导出带真实 alpha 通道的 PNG
- 保持原始像素尺寸和长宽比
- Windows GUI，发布版无需安装 Python

## 下载和使用

普通用户不需要克隆源码：

1. 打开 [GitHub Releases](https://github.com/zjh-hitsz/image-fader-app/releases/latest)。
2. 下载最新版本中的 `ImageFader.exe`。
3. 双击运行，无需安装 Python，也无需解压其他运行库。
4. 首次启动时，未签名的自制程序可能触发 Windows SmartScreen；请核对发布页和 SHA-256 校验值后再决定是否运行。

当前发布物是 Windows x64 的 PyInstaller 单文件程序。首次启动会将运行组件解压到系统临时目录，因此可能比后续操作稍慢。

## 从源码运行

推荐使用 64 位 Python 3.12。在 PowerShell 中进入项目根目录：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

## 测试

```powershell
python -m unittest discover -s tests -v
```

测试覆盖淡化公式、尺寸保持、白底透明化、PNG/JPG/WEBP 读写、真实 alpha 通道，以及 GUI 启动与窗口定位。

## 重新构建 EXE

首次构建时安装开发依赖：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

随后运行：

```powershell
.\build\build_exe.ps1
```

脚本会先运行测试，再使用 `build/ImageFader.spec` 构建 64 位单文件程序，并生成：

```text
dist\ImageFader.exe
dist\SHA256SUMS.txt
```

`dist/`、PyInstaller 临时文件、虚拟环境和 Python 缓存均由 `.gitignore` 排除，不进入源码历史；正式二进制通过 GitHub Releases 分发。

## 项目结构

```text
image-fader-app/
├─ app.py                       # 程序入口
├─ image_fader/
│  ├─ processing.py             # Pillow 图片处理逻辑
│  └─ ui.py                     # PyQt6 GUI
├─ tests/                       # 处理逻辑与 GUI 冒烟测试
├─ build/
│  ├─ ImageFader.spec           # PyInstaller 单文件配置
│  └─ build_exe.ps1             # 测试、构建与校验脚本
├─ requirements.txt
├─ requirements-dev.txt
└─ GITHUB_RELEASE_REPORT.md
```

## 隐私与许可

应用不会上传图片，也不包含账号、API Key 或远程服务配置。本项目使用 [MIT License](LICENSE)，欢迎使用、修改和分发。

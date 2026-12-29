# 工具清单与检测说明

- [PATHS.md](PATHS.md)　安装、缓存、模型、临时文件和制作输出的路径约定。
- [runtime/reports/REPORT.md](../runtime/README.md)　本机快照按需生成，链接指向运行目录说明。更换电脑或环境后重新检测。
- [check_tools.py](check_tools.py)　检测脚本。下表中的独立工具目录只在实际安装时创建。

| 用途 | 工具与归属 | 何时需要及如何确认 |
|---|---|---|
| 运行与版本管理 | Node.js 和随附 npm 用 node/，Python 用 python/，Git 用 git/ | 对应工程需要时检查版本，并对照锁文件与工程声明 |
| 画面合成 | React、React DOM、Remotion、CLI、renderer、TypeScript 属于项目依赖 | 检查包版本，再用工程脚本验证类型、合成入口与短样。JSX 工程按实际需要使用 TypeScript |
| 浏览器渲染 | browser/ 下的 Chrome 或 Edge 候选，浏览器提供 Canvas、SVG、WebGL | 验证实际渲染器使用的浏览器及测试帧。系统浏览器存在不保证兼容 |
| 图形与排版 | Sharp、Three.js、GSAP、Node canvas 按需随项目安装，字体放 fonts/ | 测试图片读写、透明度和中文字形。浏览器 Canvas 无需 Node canvas 包 |
| 音视频 | ffmpeg/ 含 FFmpeg、FFprobe，部分发行版含 FFplay | 探测已有媒体、核对编码器及滤镜，再检查导出、播放、波形和同步 |
| 转写与批处理 | Faster-Whisper、NumPy、Pillow（PIL）随项目虚拟环境安装 | 需要时核对模型和中文转写。已有匹配字幕可跳过转写 |
| 角色与空间动画 | blender/、live2d/、spine/ 按需选择 | 手动验证授权、绑定、动作及导出兼容性 |
| 生成服务 | TTS、图片编辑与生成、图生视频、音乐及音效 | 核实授权、上传范围和成本。离线检测不读取凭据、不发起生成请求 |

## 换电脑或工具变化后

从根目录运行以下命令。加 --report 会刷新本机报告，不加时只在终端查看。

~~~sh
python -I -B -X utf8 tools/check_tools.py --report
~~~

[manifest.json](manifest.json) 列出版本命令、候选图形程序和工程包。先读可信的 config/local.json 中 commands 覆盖，再查独立工具目录与 PATH。Python 默认使用执行脚本的解释器。包目录检查只针对当前解释器、单期虚拟环境与 animation/remotion 或原有 animation 工程。系统应用、包管理器和不同平台可能使用其他位置。

检测完成后区分版本通过、找到待验证、未找到、受限和未实测。仅对本期需要的工具做最小实测。核对工作目录权限、硬件、磁盘空间、中文路径与字体。说明缺项影响、可复用项和替代方案，需要外部服务时说明权限及费用；不读取密钥、不自动安装或生成。

[自研脚本](scripts/README.md) 随仓库维护。按需增设 guides/ 存放已验证工具指南。独立安装文件、模型、缓存均不提交。本机报告含设备路径，不进入公共版本。

[系统首页](../README.md)

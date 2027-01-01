# 955Kane AI Video Studio · v0.1.0 · 预发布

**[风格库 · GitHub 预览](knowledge/styles/README.md)　｜　[交互画廊](knowledge/gallery.html)**　完整下载后双击 knowledge/gallery.html。空库也能组合创作。

独立使用自己的角色、声音和口播。先查看[本机偏好模板](knowledge/creator.md)，素材按本期放入 projects 下的 input。若要贡献制作方法，请先读[贡献与发布边界](CONTRIBUTING.md)。本仓库以 [MIT 许可证](LICENSE) 发布。用户自备素材和第三方资源按各自授权使用。

**[快速开始：从口播稿到第一版样片](QUICKSTART.md)**　内含可直接复制的制作指令。

**[完整制作手册 · GitHub 阅读版](GUIDE.md)　｜　[离线网页版](GUIDE.html)**

手册包含完整出片流程图、十个专业模块全文、现有与未来目录树、逐项用途及 Git 提交策略。下载后可双击 GUIDE.html。

从口播稿和素材开始制作中文动画视频。仓库保存可迁移的制作方法、创作偏好、获准分享的案例和工具。空白版不含项目、预置角色、生成模型或成片。管理脚本负责检查和立项，实际制作由 AI 配合可用工具完成。

## 第一次拉取

~~~sh
git clone https://github.com/WMHSSLB/955Kane-AI-Video-Studio.git
cd 955Kane-AI-Video-Studio
~~~

在仓库根目录打开终端。管理命令只需 Python 3.9+ 标准库，macOS 或 Linux 可将 python 换成 python3。先确认仓库和本地程序来源可信。

~~~sh
python -I -B -X utf8 tools/scripts/studio.py check
python -I -B -X utf8 tools/check_tools.py
~~~

第一条核对结构和链接。第二条离线列出工具与能力，缺少可选工具不影响空白工程。两条命令均不立项。详细操作见[工作流程](workflows/README.md)。

## 开始制作

给 AI 提供口播稿、可用角色与声音、参考资料和制作要求。说明哪些文字不可改、发布平台及是否有已确认的风格。可直接说“按本仓库流程制作这期视频，先给我可比较的样片”。需要自己立项时见[管理脚本](tools/scripts/README.md)。

## 九个工作区

| 目录 | 负责的内容 |
|---|---|
| [config](config/README.md) | 结构定义、试片起点与本机覆盖 |
| [tools](tools/README.md) | 工具检测、安装位置和工程管理命令 |
| [workflows](workflows/README.md) | 制作、修改、复盘路线，十个专业模块和空白模板 |
| [modules](modules/README.md) | 本期设计依据、执行记录和反馈 |
| [projects](projects/README.md) | 本期状态、素材、工程、样片及交付 |
| [library](library/README.md) | 可以直接调用的组件和资源 |
| [references](references/README.md) | 供分析和学习的外部资料 |
| [knowledge](knowledge/README.md) | 跨期审美、风格、技巧与正反案例 |
| [runtime](runtime/README.md) | 本机报告、日志和临时数据 |

## 分享到 GitHub

先读 [Git 提交与发布规范](GIT.md)。普通制作无需配置 Git 或提交检查。

只以本目录为仓库根。查看 [AI 入口](AGENTS.md)、[变更记录](CHANGELOG.md)、[忽略规则](.gitignore)和[换行规则](.gitattributes)。首次发布前执行以下只读检查。

~~~sh
git status --short --ignored
git ls-files
git diff --cached --stat
git log --oneline
~~~

仅提交已经审查的文件。核对历史提交、素材授权、凭据、个人信息和本机路径，忽略规则不会清除已有历史。单期目录、工具安装和运行数据默认留在本地，另行备份。只拉取公共仓库不会恢复私有素材。另一台电脑应重新核对能力，用已认可静帧、动作片段和新样片比较风格；没有案例时明确创作方向仍待验证。

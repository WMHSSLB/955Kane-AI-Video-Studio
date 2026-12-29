# Git 工作规范 · 955Kane-AI-Video-Studio

公开仓库。只接收通用方法、已授权的自有源码和脱敏说明。knowledge/creator.md 只能是空白模板，用户偏好写入被忽略的 knowledge/creator.local.md。外部参考只在 references/public/主题名 内提交经审查的 README.md、links.md、analysis.md 和 techniques.md。检查作者署名、公开链接和 MIT 许可兼容性。

## 操作授权与仓库边界

- 日常制作不自动提交。用户说“提交”时仅本地提交，明确要求“推送”或“提交到 GitHub”才同步远端。标签、Release、可见性和历史改写需另有明确授权。
- 先核对 git rev-parse --show-toplevel、git status -sb、git remote -v 和 git branch --show-current。本仓库目标为 WMHSSLB/955Kane-AI-Video-Studio。不要在父目录执行批量操作。
- 两个版本独立维护。从自用版向开源版只移植经审查的通用文件，在目标仓库重新测试和提交。禁止直接合并私有分支、复制历史或整包上传。
- main 保存可用版本。协作或较大变更使用 feat/主题、fix/主题、docs/主题等短期分支，复核后合并。获准直接更新 main 的维护任务可直接提交。先 fetch 核对分叉，远端有新增或冲突先处理，禁止默认强推、重置或覆盖他人工作。

## 新克隆启用本地检查

Git 不会随克隆自动启用仓库钩子。先阅读[入口](tools/scripts/hooks/pre-commit)和[检查脚本](tools/scripts/check_staged.py)，确认来源可信。查看已有配置，若已有其他钩子，先整合调用，避免覆盖。

~~~sh
git config --show-origin --get core.hooksPath
git config --local core.hooksPath tools/scripts/hooks
~~~

仅第二条写入当前仓库。需要 Python 3.9+。AI 在未启用钩子的克隆中仍须手动运行检查。暂存文件使用 UTF-8，钩子拒绝被忽略的文件、单期数据、私密配置、链接、二进制、LFS 指针、媒体与压缩包、非许可扩展名、超过 2 MiB 的文本及匹配常见凭据或用户路径的内容。检查范围是暂存的新增和修改，删除与历史内容需人工复核。

## 每次提交流程

1. 先看 git diff 和 git diff --cached。发现无关暂存时保留用户工作，隔离本次范围。逐文件 git add -- 路径，新增目录先展开核对。不要全量暂存、强制加入忽略项或跳过检查。
2. 运行以下命令，按改动补充功能测试。结构和手册检查针对工作区，若存在部分暂存，另用干净副本验证实际待交付版本。

~~~sh
git diff --cached --name-status
git diff --cached --stat
git diff --cached
python -I -B -X utf8 tools/scripts/check_staged.py
python -I -B -X utf8 tools/scripts/studio.py check
python -I -B -X utf8 tools/scripts/build_guide.py --check
~~~

3. 核实姓名、个人偏好、原始文案、角色图、音色、品牌资料、外部授权、真实路径和密钥。未通过时只撤销本人误加文件的暂存，使用 git restore --staged -- 路径，保留本地文件。已泄露凭据应立即撤销或轮换，单纯删除文件不能清除历史。
4. 自动检查不能判断所有权、自然语言隐私或所有凭据，也不构成远端保护。发现误报时核实原因，采用安全示例或经审查调整规则。手册过期时重建并重新审阅。
5. 每次提交只处理一个主题。使用中文 Conventional Commits，例如 `feat: 增加字幕校验`、`fix(audio): 修正时间偏移`。还可使用 docs、refactor、style、test、chore、release。style 仅用于格式或样式。提交后核对 git show --stat 和 git status -sb。推送后比对本地与远端分支的提交号。

## 发布与版本

独立使用 v主版本.次版本.修订版本。破坏兼容性升级主版本，兼容新增功能升级次版本，兼容修复升级修订版本。影响用户的变更先记入 [CHANGELOG](CHANGELOG.md) 未发布区，纯内部整理按需记录。日常提交不自动发版。

正式发布前确认授权、版本、可见性、检查结果和发布包内容，更新版本标识和变更记录。只给已验证的提交打标签，推送指定标签再创建 Release，早期试验标为预发布。核实附件、许可证、标签和提交一致，不移动既有标签。

[系统首页](README.md) · [忽略规则](.gitignore)

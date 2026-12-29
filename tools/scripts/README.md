# 工程管理命令

[studio.py](studio.py) 使用 Python 3.9+ 标准库。路径相对脚本位置解析，以下命令在仓库根运行。

~~~sh
python -I -B -X utf8 tools/scripts/studio.py check
python -I -B -X utf8 tools/scripts/studio.py list
python -I -B -X utf8 tools/scripts/studio.py new 项目名
~~~

- check 检查必要文件、配置、模板、导航链接和已创建项目的配对。只读验证，不渲染。
- list 列出本机项目，缺少配对时返回非零退出码。整体进度见该项目 README。
- new 仅在明确立项时执行。把“项目名”替换成实际名称，允许中英文、数字、下划线、点和短横线。脚本自动附本地日期，按配置建立两边同名目录和说明，不写公共索引。当天重名会停止，独立项目自行追加 -2。续作沿用原目录。

修改结构时先调整 config/studio.json，再验证两份模板及模块文件。新增自动化脚本时在此登记依赖、输入输出、失败行为和测试办法。不得把未实现的制作功能标为可用。

## Git 检查

[检查脚本](check_staged.py) 读取 Git 暂存的文件内容。[钩子](hooks/README.md) 负责在提交时调用。启用方法、范围及限制见 [GIT.md](../../GIT.md)。

## 制作手册

[build_guide.py](build_guide.py) 从十个专业模块原文、结构配置和脚本内的公开目录清单生成根目录 GUIDE.md 与 GUIDE.html。流程节点或文件职责变更时同步维护清单。不会扫描本机项目或写入私有目录名。

~~~sh
python -I -B -X utf8 tools/scripts/build_guide.py
python -I -B -X utf8 tools/scripts/build_guide.py --check
~~~

[工具中心](../README.md)

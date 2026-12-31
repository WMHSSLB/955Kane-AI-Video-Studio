# 风格条目模板

在 knowledge/styles/entries/英文短名/ 放 style.json 和中文 README.md。README 写目的、子项和返回链接。单独收藏手法时只填有关维度，下例是格式示意，替换后再入库。

~~~json
{
  "id":"your-id",
  "title":"填写标题",
  "category":"表现手法",
  "technique":"镜头运动",
  "also":["角色表演"],
  "subject":["办公"],
  "technology":["分层动画"],
  "rating":"未评价",
  "scope":["镜头"],
  "intent":["解释概念"],
  "state":"灵感",
  "dimensions":{"B03":["跟随"],"D02":["类比"]},
  "why":"第一焦点和变化原因",
  "method":"如何实现和验证",
  "risk":"失败条件与替代",
  "free":"能改变的元素",
  "approval":{"人物":"待确认","动作":"待确认"},
  "related":[]
}
~~~

各组可选维度见[词典](taxonomy.json)，新标签可直接填，新增维度先登记。意图支持自行扩展。状态从灵感、候选、已试验、已验证到已停用，试验和验证须填 evidence。用户认可按美术、表演、镜头、声音、整片等分别记录。使用旧条目前核实状态与适用条件。停用条目默认隐藏。

## 三种参考的入库条件

category 控制一级分类，旧 kind 仍可读取。subject 记录题材，intent 写创作目的，technology 写制作手段，情绪填 D05。also 记录关联手法，blend 记录融合建议，均用字符串数组。cost 可选低、中、高，used 用 YYYY-MM-DD 日期数组。rating 取词典 ratings 中的一项，默认未评价。保留旧编号以继续关联收藏和反馈。未分类的历史记录暂放表现手法，逐条核实后补分类。

- 视频风格填写 category 为“视频风格”、feature 为一句能辨认的核心特点、clip 为完整 10 秒样片。可以融合多种手法。先听看完整段落再入库，允许有意静音。按故事、画面、节奏、声音和结尾复核，避免靠空帧补时。保留源码或在 method 中记录复现方法。
- 封面风格填写 category 为“封面风格”。在 covers 中登记四张图，例如下列字段。分别说明缩略图焦点、标题层级和横竖构图，勿将视频条目兼作封面。
- 表现手法按需提供 clip，长度跟随动作，静态说明可先登记为灵感。technique 优先从下列主类选一项，可扩展。镜头运动、景别与视角、构图与场面调度、角色表演、道具与物理交互、动画与运动设计、转场设计、视觉特效、文字与字幕动效、信息可视化、剪辑与叙事技巧、声音设计。在 method 中写组件及适用场景，risk 中写失败条件。

~~~json
{"category":"封面风格","covers":{"16:9":"library/covers/wide.jpg","9:16":"library/covers/tall.jpg","4:3":"library/covers/landscape.jpg","3:4":"library/covers/portrait.jpg"}}
~~~

媒体使用仓库根相对路径。视频支持 MP4、WebM，图像支持 JPG、PNG、WebP、GIF。source 写来源、版本与使用范围，related 填其他风格编号。挂接时检查是否有权使用、能否打开。个人参考和收藏留在本机，公共仓库不收个人条目。按原理、实现和适用范围去重，图像与视频只保存一份。新增后执行画廊检查和实际预览，禁止把生成预览等同于认可。

[风格库](README.md)

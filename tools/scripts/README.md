# 工程管理命令

## 可复用制作组件

按需使用本地 Node、FFmpeg 和 ffprobe。浏览器渲染还需 playwright-core 和 Chromium，可用 PLAYWRIGHT_MODULE 与 CHROME_BIN 指定本机路径。无需远程服务。以下命令从仓库根执行，输入只用可信本地文件，输出选新目录。

三维功能为可选项。用已安装的 three，或在工程内运行 npm install --prefix runtime/three-test --no-save --ignore-scripts three@0.188.0 后，将 THREE_ROOT 设为 runtime/three-test/node_modules/three 再运行测试。其他工具无需安装 three。

- [desk3d.js](desk3d.js) 按需传入 Three.js 与可选的 RoundedBoxGeometry，不自建渲染器。浏览器用 createDesk3D(THREE, RoundedBoxGeometry)，Node 使用 require 返回的同名工厂。terminal({display}) 接收材质或颜色，返回 root、screen 和机身局部 port。key().press(t) 控制键帽。cable([[0,1,0],[2,2,1],[4,1,0]]) 返回 root、pulse 和 seek(t,reverse)，进度 0 到 1，越界隐藏。添加 root 后统一坐标系再接线。lens(camera,target,yaw,pitch,distance) 使用弧度和 Vector3。场景移除后调用工厂实例的 dispose()，外部材质由调用方管理。用 node tools/scripts/test_desk3d.js 回归，THREE_ROOT 可指向已有 three 包目录。
- [visual.js](visual.js) 在页面加载后提供 StudioVisual。label(ctx, {text,keyword}, x, y, width, height, style) 按各段真实字形统一基线，x、y 为底板中心。style 可指定 font、size、min、pad、accent、background、stripe。空间不足时拆句。chapters(ctx, names, index, fraction, {x,y,width}) 接收从零开始的章节编号和 0 到 1 的进度。
- camera(ctx, keys, t, cx, cy) 将长画布焦点移动到画面中心，调用方在场景前后 save 和 restore，字幕单独绘制。关键帧含递增 at、x、y，可选正数 zoom 和弧度 angle。pose(keys,t) 也可计算手部轨迹。hold(ctx, hand, grip, draw) 把道具局部抓握点 grip 对准手部 hand，遮挡、重心和肢体数量仍需逐镜检查。
- [production.js](production.js) 的 prepare(rows,fps,resolve,out) 接收台词数组、帧率、音频路径解析函数和已有空目录。每条需 text，跨版本建议显式填写稳定 id。speed 为相对原音的倍率（0.5 至 2），pause 为句末秒数。captions 按原音秒数 at 排序。先用 atempo 变速，再实测时长，以累计帧换算采样点。返回的时间轴可写入 JSON 交给 timeline.py check。speech 标记音频区间，未做词级对齐。
- mix(out,music,level,duck) 读取 out 下的 mp4.txt、wav.txt 两个 FFmpeg concat 清单，输出 film.mp4。level 为 0 到 1 的配乐增益，duck 开启人声侧链压缩。renderShot(file,inputs,previous,render) 校验输入和旧片段内容，命中时复制，否则调用 render。inputs 须包含源码、画面依赖、字体版本、章节、全局时间与镜头参数。缓存只给同一可信工程使用。音频和最终混音需另行更新。
- [covers.js](covers.js) 从本地透明角色图或独立主体图生成四种比例 PNG。横版左右排，竖版上下排。填写一到三行标题，layouts 可按画幅覆盖排版文字、字体与颜色。输出后复核缩略图可读性和裁切。

在 runtime/layout.json 中填写相对配置文件的 image 路径，示例如下。

~~~json
{"image":"subject.png","lines":["第一行","第二行"],"keyword":"第一","layouts":{"9x16":{"lines":["竖版标题"]}}}
~~~

~~~sh
node tools/scripts/covers.js runtime/layout.json runtime/posters
node tools/scripts/test_production.js
~~~

[制作回归测试](test_production.js) 使用临时合成素材，覆盖变速、缓存损坏、混音、镜头、抓握、字形和封面。

### 可选的场景、表演与封面工具

- 用 production.js 的 sceneSource(...parts) 包装可信脚本。每次调用生成独立词法作用域，共用一个作用域时重复声明函数会报错。显式导出不同的入口，另查全局属性冲突。此功能不能运行不可信代码。
- prepare 的镜头设置 lips 为 true，返回变速后、混乐前的每帧干声 RMS 数组 levels。用 StudioVisual.speech(levels,i,fps,{quiet:0.01,loud:0.12,blinks:[0.6]}) 获取 energy 和 blink。按音量调阈值，眨眼按秒单独触发。开合仅作近似，无法推断音素。
- StudioVisual.cueAt(cues,t) 取当前完整状态，提示按 at 递增，首条之前返回 undefined。可给每位演员单独排说话和反应。travel(keys,t,{stride:160,steps:6,rest:0}) 沿 pose 的路径按路程选择动作帧 step，停止时取 rest。横移自动转向，停步可传 face 为 1 或 -1。键上的 jump 和 listen 分别控制到下一键的跳跃高度和侧倾弧度。
- carton(ctx,{x,y,width,angle,open},draw) 从底边中心定位可开合道具。open 取 0 到 1，内容回调 draw(ctx,open) 在前后壁之间绘制。按接触点、遮挡和释放时机复看。
- label 的 accent、stripe、outline 与 chapters 的 active、inactive、fill 可按项目配色。covers.js 指定 style 为 comic 时加入放射背景与标题底板。可传 backdrop 本地图片，layouts 可按画幅调 center、titleCenter（比例坐标）、scale、angle（弧度）和 opacity。省略 style 保留原排版。

### 本地素材索引与恢复

需要检索时，在本机 library/catalog.json 用相对 library 的路径作键，每条记录填写唯一 id、sha256、bytes，可选 tags 数组和 usage。连续动作填写相同 sequence、总数 steps 和从 1 开始的 step。先用 timeline.py snapshot 计算源件哈希并核实来源。空白工作区不需要创建索引。

production.js 的 libraryReader(库目录) 提供 byId 取相对路径、sequence 取有序编号、read 读字节、file 取已核对路径、save 写入新的依赖文件。covers.js 可用 @ 加自定义编号取图，此时自动输出 dependencies.json。库外文件需另行记录。

~~~sh
python -I -B -X utf8 tools/scripts/verify_pack.py --find 转身
python -I -B -X utf8 tools/scripts/verify_pack.py --dependencies runtime/posters/dependencies.json --report runtime/check.json
~~~

依赖文件以 library/ 开头的仓库相对路径映射到 SHA-256，也支持含 path 和 sha256 的记录数组。缺件、未登记、哈希不一致返回 1。报告含使用限制和 Git 状态。--require-tracked 适用于另有受控版本库的环境，跟踪状态无法确认也会失败。个人索引、原件和报告都留在本地。

## [风格画廊](gallery.py)

按[条目模板](../../knowledge/styles/template.md)填写分类。构建时读取样片和四画幅的媒体参数，生成同义词检索索引。更新词典后重新构建。浏览器内的收藏、评价和使用日期只在本机生效。

从仓库根离线运行。空库和文字记录需要 Python 3.9+，含视频或四幅封面时需要 ffprobe，合成测试还需 FFmpeg 和 libx264。检查时只读可信本地媒体。

~~~sh
python -I -B -X utf8 tools/scripts/gallery.py check
python -I -B -X utf8 tools/scripts/gallery.py search 反差
python -I -B -X utf8 tools/scripts/gallery.py build
python -I -B -X utf8 tools/scripts/test_gallery.py
~~~

按[模板](../../knowledge/styles/template.md)登记。search 多关键词取交集。build 更新 knowledge/gallery.html、风格说明预览、runtime/gallery.html 和 runtime/styles.local.json。开源仓库内置空白画廊。自己添加条目后，打开 runtime/gallery.html 浏览本机内容。check 核对随库页面是否最新，媒体保留相对引用。无案例时仍可通过维度组合生成简报。无效编号、缺资源和关联断链会非零退出，修正后再重建。临时测试覆盖空库、有效记录、越界及无效条目。

## 制作复查

从仓库根运行。Python 3.9+ 标准库即可处理字幕、时间轴和清单。视频工具及完整测试还需 PATH 中有 FFmpeg 6+ 和 ffprobe，慢放与合成测试需 libx264。仅对本机可信媒体操作。先用 --help 看参数。输出放本地项目或 runtime。工具不会安装软件、上传或修改输入。

### [视频审片](review_video.py)

加 --watch 生成本地 [原速审片页](watch.html) 与原文件 SHA-256。用支持源编码的浏览器打开输出目录的 watch.html。页面直接读取原文件，保持相对路径和版本不变。先完整播放，再回看和标记时间点，刷新前导出记录。记录按前台、非静音、原速播放分段，不能证明人实际听看或系统有声音。无音轨素材用原扫描模式。修改后新建目录，核对文件哈希，在验收记录里逐项复看修复点和相邻镜头。

~~~sh
python -I -B -X utf8 tools/scripts/review_video.py film.mp4 runtime/scan
python -I -B -X utf8 tools/scripts/review_video.py film.mp4 runtime/hand --frames 90 114 --count 24 --crop 20 40 300 240 --slow 3 --skip-scan
python -I -B -X utf8 tools/scripts/review_video.py film.mp4 runtime/prefix --compare old.mp4 --compare-only --frames 0 90 --expect-same
~~~

每次使用新目录。默认扫描第一路视频及首条音轨，输出 scan.log 和 report.json，记录黑场、冻结和响度。静音片没有响度。标记是待复查线索。指定帧区间会附带 sheet.png、抽样帧号和无声 motion.mp4。裁切单位为源像素，顺序为左、上、宽、高，使用未旋转横竖正向的素材。抽样最多 120 张，长段分批。慢放按帧重排，变帧率素材请另核时间戳。

比较同尺寸同帧率的指定区间或等长整片。逐帧解码为 RGB24 比较，重编码可能产生像素差，不能据此推断内容、音轨或时间戳相同。--expect-same 发现差异返回 1。参数、解码或写入失败返回 2，保留现场，排查后换目录重试。缺最终报告时视为不完整。退出 0 表示命令完成，仍需观看。

#### 只保护指定镜头或图层区域

~~~sh
python -I -B -X utf8 tools/scripts/review_video.py new.mp4 runtime/check --compare old.mp4 --compare-only --protect rules.json
~~~

rules.json 示例仅适用于对应尺寸和时间轴。假设有一段 1280×720 的视频，顶部 60 行允许改色，分别检查主体和道具局部。另行检查换色是否正确。

~~~json
{"audio":true,"shots":[
  {"id":"body","frames":[0,60],"region":[0,60,1280,660],"max_rmse":5},
  {"id":"prop","frames":[20,40],"old_start":20,"region":[320,180,240,160],"max_rmse":6}
]}
~~~

frames 是新版从零开始、含首不含尾的区间，old_start 默认为同一位置。region 为 x、y、宽、高，省略表示整帧。省略 max_rmse 或设为 0 时严格比较解码 RGB；正值按 8 位 RGB 每帧均方根误差判断，FFmpeg 的均方误差统计保留两位小数。先做同源重编码对照再定阈值，不能把示例数字套到新项目。恒定帧率、同速、同尺寸且事件已对齐时使用。变速先用 locate 找事件，再分段复看。不要跨不同节奏硬比帧。

audio 默认关闭。开启时核对全部音轨的编码包内容哈希、格式、声道、采样率、起点和时长，缺音轨也失败。它不检查逐包时间戳和实际口型。report.json 记录基准、峰值、失败帧数及首批异常。pair-N.png 左旧右新，自上而下为峰值和区间内相邻帧。超限或音轨不符返回 1，参数或解码错误返回 2。

### [时间轴与恢复](timeline.py)

用稳定编号关联口播、镜头、动作、声音。帧区间从 0 开始，含起点不含终点。允许只标复杂段。示例可保存为 old.json 和 new.json，再调整新版帧数。

~~~json
{"fps":"30000/1001","total":120,"items":[
  {"id":"P1","kind":"speech","start":0,"end":120},
  {"id":"S1","kind":"shot","track":"main","start":0,"end":80,"links":["P1"]},
  {"id":"A1","kind":"action","start":30,"end":50,"links":["S1"]},
  {"id":"F1","kind":"sound","start":42,"end":48,"links":["A1"]}
]}
~~~

~~~sh
python -I -B -X utf8 tools/scripts/timeline.py check old.json
python -I -B -X utf8 tools/scripts/timeline.py locate old.json new.json 42
python -I -B -X utf8 tools/scripts/timeline.py snapshot . runtime/manifest.local.json old.json new.json
python -I -B -X utf8 tools/scripts/timeline.py verify . runtime/manifest.local.json
~~~

track 可选，同轨重叠用 overlap_reason 写明。locate 按稳定编号及原段内相对位置列出候选和新版关联项，拆并镜头、非线性变速时人工重对。缺编号、空区间、无效引用或缺文件会报错并非零退出。snapshot 接收根目录、全新清单路径和逐个相对文件名，verify 在恢复位置核对 SHA-256。路径不越出根目录。只检查列出的文件，清单不含文件实体，另做备份。

### [字幕校验](check_captions.py)

需要同时保留原稿中的说话人和非朗读内容时，可用 --script original.txt --lines lines.json。按非空行从 0 编号，JSON 数组每行包含 id、voice、text，可选 spoken。用 **旁白：** 或 **旁白（疑惑）：** 标注角色，voice 默认匹配标签名，也可加 --roles roles.json 传入 {"旁白":"speaker1"} 等映射。纯画面行以（仅展示：）开头，voice 用 display，不允许附带 file 或 spoken。text 保留去掉标记后的原文。未标注角色的行只校验文字与展示状态。检查文本不能代替核对实际声音与画面。

~~~sh
python -I -B -X utf8 tools/scripts/check_captions.py film.srt --script dialogue.txt --duration-ms 5000 --bounds bounds.json
~~~

只需 UTF-8 编号 SRT，时间采用逗号毫秒。其余参数可省略。台词稿需包含临场对白，去除说话人标签。比对忽略标点、大小写和空格。渲染器可逐条输出边界 JSON 数组，按画面像素记录实测可见字形、底板和安全区的左上右下。示意如下。

~~~json
[{"id":1,"ink":[20,40,180,80],"plate":[10,30,190,90],"safe":[0,0,200,100],"font_loaded":true,"clipped":false}]
~~~

错误返回 1，输入格式错误返回 2。留白、阅读速度、段首标点和垂直偏移只提示，阈值可调。检查 measured 覆盖量。脚本不从成片识别字形，缺少测量时单独抽查画面，另看人脸遮挡和手机可读性。

### [独立测试](test_review.py)

运行 python -I -B -X utf8 tools/scripts/test_review.py -v。临时样本在 runtime 内自动清理，覆盖黑场、慢放、裁切、保护已有输出、版本差异、字幕越界、时间轴定位与清单变更。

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

## 制作手册

[build_guide.py](build_guide.py) 从十个专业模块原文、结构配置和脚本内的公开目录清单生成根目录 GUIDE.md 与 GUIDE.html。流程节点或文件职责变更时同步维护清单。不会扫描本机项目或写入私有目录名。

~~~sh
python -I -B -X utf8 tools/scripts/build_guide.py
python -I -B -X utf8 tools/scripts/build_guide.py --check
~~~

[工具中心](../README.md)

## 从台本到复看图

在原镜头清单的目标行加入 `"frames":[0,60]`，源文件路径与摘要见下文。预期单独取自已定台本，不从制作清单自动生成。下例用 speaker 指向 pose.png，第二个事件只查数字。帧号从零开始，区间为左闭右开。

~~~json
{"events":[
  {"id":"choose","shot":"s1","frames":[4,28],"focus":19,"role":"speaker","source":"pose.png","check":"谁决定刷新？"},
  {"id":"price","shot":"s1","frames":[32,60],"crop":[16,28,240,96],"check":"刷新前后价格与单位是否完整？"}
]}
~~~

~~~sh
python -I -B -X utf8 tools/scripts/shot_review.py sources shots.json --expect expected.json
python -I -B -X utf8 tools/scripts/shot_review.py evidence current.mp4 shots.json expected.json runtime/events
~~~

- sources 默认只检查清单声明和已有帧区间的基本格式。指定 --expect 再查事件归属、范围及指定的必需角色和来源，可加 sha256 锁版本。尽量指定角色独有的文件。共用索引只能锁定索引。纯旁白或只看信息牌时可同时略去 role 和 source。
- evidence 用同样的检查，要求已知帧数的恒帧率正向视频。每项输出一张首、重点、末帧图，重点默认中间，帧号去重。可选 crop 是左、上、宽、高，另列放大图。report.json 保存帧号和问题。输出目录须全新。越界、错配或缺件报错。是否实际露脸、动作自然、数字正确须人工回看。需要逐帧追踪时用下文 boards。

## 保留局部声音

review_video.py 的 --protect 规则可写为 `{"shots":[{"id":"intro","frames":[0,50],"audio":true}]}`。镜头内的 audio 只检查该区间所有音轨，源片起点默认同帧，可用 old_start 移动。顶层 audio 仍按整轨压缩内容和元数据比较。两种检查可以同时启用。

逐镜声音按视频起点和帧率映射到最近的采样边界，用原始时间戳检查覆盖与连续性，逐轨核对采样率、声道布局、数量和解码浮点 PCM 摘要。适用于同一恒定帧率、时间戳精度足够、无重采样的片段。重编码、变速、时间戳粗糙或不同声道布局可能不匹配，需另做事件核对和听验。报告中画面 failed 不含音频，核对 audio.passed 和总 passed。退出码 1 代表不匹配，2 代表配置或解码检查未完成。

## 可选封面与本地文案

沿用 covers.js 的命令、字体和 layouts。下面是一个独立试排，未指定 image 时 poster 使用文字构图。可加入本地主画，或指定 backdrop。标题按画幅重排，主画越界或字放不下时调整 center、titleCenter、scale、titleWidth 或文案。标题带与主画仍需目视检查。badge 为可选短标，accent 独立于字幕，rays 设为 false 可关闭放射线。

~~~json
{"style":"poster","badge":"网络基础","lines":["缓存","为什么还是旧价格？"],"keyword":"旧价格","accent":"#ffcf48","format":"jpg","preview":true,
 "layouts":{"9x16":{"angle":0,"rays":false}},
 "post":{"title":"刷新了，价格怎么没变？","maxTitle":24,"description":"看两次请求分别取了哪一份记录。","topics":["#缓存","#网络基础"]}}
~~~

默认输出 PNG。preview 额外写入 preview.png，post 将审核过的标题、简介和话题排成 post.txt，maxTitle 按 Unicode 码点计数。均为可选项。手动核对发布平台口径，未联网发布。旧版布局继续可用。

三维道具沿用 desk3d.js。counter 可传第三个参数作为逐格工厂，例如 `api.counter(6,3,i=>api.flip(makeOld(i),makeNew(i)))`。两面传入独立未挂载的 Three.js 对象，由调用方管理材质和几何体。单格调用 `tiles[i].seek(t)`，进度 0 至 1，侧面过半切换，可倒放。set 控制显示格数。接触点、间距和边缘需实拍验证。

回归测试见 test_shots.py、test_production.js 和 test_performance.js。三维测试需设置 THREE_ROOT 到已安装的 three 包目录。

## 镜头核对与声音回归

[shot_review.py](shot_review.py) 使用 Python 3.9+ 标准库。视频功能需 FFmpeg、ffprobe。输入只用可信本地文件。运行目录为仓库根，输出目录必须尚不存在。

~~~sh
python -I -B -X utf8 tools/scripts/shot_review.py sources shots.json
python -I -B -X utf8 tools/scripts/shot_review.py boards current.mp4 windows.json runtime/detail --before previous.mp4
python -I -B -X utf8 tools/scripts/shot_review.py replace current.mp4 mix.wav runtime/replaced --ceiling -1
python -I -B -X utf8 tools/scripts/check_captions.py film.srt --cue-plan planned.json --rendered drawn.json
~~~

- shots.json 示例为 `{"shots":[{"id":"s1","entry":"scene.js","required":["speaker"],"roles":{"speaker":"pose.png"},"files":{"scene.js":"摘要一","pose.png":"摘要二"}}]}`。每项摘要替换为已审原件 SHA-256 小写十六进制。路径相对清单目录，逐镜列出入口、素材和版本相关文件。只核对所列内容，不执行源码或自动找替补。verify_pack.py 的依赖报告另列 summary 状态计数和 same_content 重复路径。已登记与已跟踪可以重合，本地跟踪不能证明已推送。
- windows.json 示例为 `{"windows":[{"id":"grip","frames":[8,24],"crop":[0,40,160,120],"to":[100,60]}]}`。适用于有帧数的恒帧率正向视频。源像素左、上、宽、高，左闭右开，一次最多 120 帧。可省略 to 固定裁框，或线性移动到末帧左上角。可批量重叠取窗。表格行优先，格内左旧右新，省略 --before 则只看本版。结合 report.json 核帧号。全帧保护仍用 review_video.py。
- replace 用新混音换首条视频的声音，仅保留一视频一音频。检查视频包与时间戳，实测 AAC 真峰值。适合同起点短片，以 1 ms 能量包络在每秒内搜索正负 80 ms，超过 3 ms 或无可比窗口返回非零。静音、周期性强、素材明显变化或相似度低的区间列为待听，不能据此证明逐样本同步。另查外挂字幕和完整听感。错误时保留现场，未通过的 preview.mp4 不作交付。
- planned.json 是独立计划数组，如 `[{"id":1,"text":"光线","startMs":0,"endMs":1000,"keyword":"光","accent":"gold"}]`。不强调用 null。每条定稿取一次 StudioVisual.label 的 style.record 回调，把含 id、text、keyword、accent 的对象按字幕顺序保存为 drawn.json。此项核对绘制参数，另查实际颜色和强调的语义。StudioVisual.packaging 分别传 subtitle、progress、cover 三个对象。covers.js 支持 packaging.cover，单画幅 layouts 优先。
- StudioVisual.plant(ctx,contact,anchor,draw) 以每张姿势图中的 anchor 对齐世界坐标 contact。两者需 x、y，contact 可有 angle、zoom 及 face（1 或 -1）。脚落地期间固定 contact，换支撑脚才更新。三维工厂的 dispenser().seek(feed,turn) 可控出纸和旋钮，进度 0–1。counter(count,columns).set(n) 显示 n 个计数块，tiles 内的按键可独立 press。cable().connect(false) 隐藏连接，再接通后调用 seek 复位脉冲。
- production.js 的 mix 增加可选第 5 参数，例如 `{file:"actions.wav",gain:1,duckVoice:true,master:1,events:[{start:1,end:1.4,gain:1.3}]}`。音效轨从零开始，时间单位秒，事件有序不重叠，增益是线性倍率。建议把渐变写在原轨内。原第 4 参数控制配乐避让。两轨用法不变。
- 回归命令为 `python -I -B -X utf8 tools/scripts/test_shots.py -v` 和 `node tools/scripts/test_performance.js`。使用合成素材，三维测试需显式设置 THREE_ROOT 指向已安装的 three 包。

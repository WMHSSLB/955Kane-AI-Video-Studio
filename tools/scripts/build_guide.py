"""Build the offline handbook from shared module files and a public allowlist."""
from pathlib import Path
import json
import html
import re
import sys
import unicodedata

root = Path(__file__).resolve().parents[2]
def read(path):
    return (root/path).read_text(encoding="utf-8-sig")

cfg = json.loads(read("config/studio.json"))
modules = {}
for key in cfg["modules"]:
    path = f"workflows/modules/{key}.md"
    body = read(path).split("[模块索引]")[0].strip()
    name = body.splitlines()[0].split(" · ")[1]
    modules[key] = (path, name, body)

steps = [
("接收口播稿与制作指令","读 AGENTS.md，明确交付范围、禁改项、受众与平台。查长期偏好、相近案例和所需工具。","已有项目 → 读项目首页，进入修改路线。只有咨询 → 不立项。"),
("建立本期工作区","明确新片后调用 studio.py new，生成 modules 和 projects 的同名日期目录。保留原稿、登记版本。",""),
("01 素材管理 ＋ 02 文案分析","并行核对角色、音色、参考、授权与缺项，拆解整篇稿件的知识、冲突和情绪。检查前 2、5、10 秒的信息进展。","关键输入缺失 → 补齐或注明限制，先完成独立分析。"),
("03 配音字幕 ⇄ 04 创意导演","已有录音和字幕先验同版。否则按授权制作试音。用同一段完整口播构思三套约十秒的创意指令，只写方案。","只要创意 → 交付文字即止。已有明确方向 → 集中验证该方向。"),
("05 分镜设计 → 06 美术制作","把重音落到镜头，确定视线、景别、运动与接缝。用关键帧验证角色、美术、遮挡与道具。","看不懂因果 → 回 04 或 05。形象不一致 → 回 06。"),
("07 动画制作 · 难点先试","先试最困难的 2～3 秒。静音看因果，常速看节奏，慢放查手部接触、视线、重心和惯性。","动作或画质未通过 → 回 05～07 修正或换技术，暂停批量制作。"),
("08 声音设计 → 09 合成 → 10 内部审片","按动作触发音效，加入环境声和必要的音乐，统一字幕与画面。导出可观看样片，区分预演与成片品质。","内部检查未过 → 返回问题模块，修正后复测。"),
("用户观看 · 确认方向与语速","提供可比样片、差异和限制。确认需要保留的视觉特征、动作表现与节奏。","不满意 → 回对应模块重做样片。明确授权直出时可调整确认点，保留内部短样。"),
("锁定正式人声 → 分段制作全片","03 重对字幕和口型。04～07 展开完整台本、分镜、美术和动画。08～09 完成声音与合成，逐段检查接缝。","人声变动 → 重核动作、镜头、字幕和声音时点。"),
("10 技术检查 ＋ 导演复核","技术查时长、帧数、音轨、黑帧、冻结、削波、首尾、转场和同步。导演查叙事、角色表演、风格、节奏和手机可读性。","不合格 → 记录镜头及问题帧，退回责任模块，复测本段、相邻镜头及全片关键点。"),
("交付版本 → 用户反馈","交付视频、字幕、工程位置、依赖、素材索引和检查记录。按需附封面及发布包。","需要修改 → 走 revision.md，另存新版本并回到验收。内部复核和用户评价分别记录，交付后自主复盘。"),
("复盘 → 下一期继承","提炼有效原因与失败条件。按授权把经验放入 knowledge、资源放入 library、方法更新到 workflows、自动化放入 tools。","未确认的判断保留在本期。公开提交前另行审核素材权利和隐私。")
]

tree = {}
directories = set()
def add(path, purpose, flag="提交"):
    if path.endswith("/"):
        directories.add(path.strip("/"))
    parts = path.strip("/").split("/")
    node = tree
    for i, part in enumerate(parts):
        if part not in node:
            node[part] = ["","",{}]
        entry = node[part]
        if i == len(parts)-1:
            entry[:2] = [flag,purpose]
        node = entry[2]

def folder(path, purpose):
    add(path+"/",purpose)
    add(path+"/README.md",purpose+"说明与导航")

for path, note in [
("README.md","系统首页与启动命令"),("GUIDE.md","完整制作手册，适合 GitHub 阅读"),
("GUIDE.html","单文件离线手册，可点击跳转"),("AGENTS.md","AI 任务分流、执行约束与交接"),
("CHANGELOG.md","版本变化与迁移提示"),(".gitignore","本机文件排除规则"),(".gitattributes","文件换行规范")]:
    add(path,note)
add(".git/","本地版本历史与索引","本地")
add(".env","私有环境变量和凭据","本地")
add("LICENSE","MIT 开源许可证")
add("CONTRIBUTING.md","贡献与发布边界")
add("QUICKSTART.md","快速开始与首期样片制作指令")
add("GIT.md","提交范围、分支与发版规则")
folder("config","全局配置")
add("config/studio.json","模块顺序、项目子目录与试片建议")
add("config/local.json","本机命令路径覆盖","本地")
folder("tools","工具与自动化")
add("tools/PATHS.md","安装位置、模型、缓存和输出路径")
add("tools/manifest.json","工具、包与版本检测定义")
add("tools/check_tools.py","离线探测本机工具，按需写入报告")
folder("tools/scripts","自研管理脚本")
add("tools/scripts/studio.py","检查、列出项目、创建项目")
add("tools/scripts/build_guide.py","从模块原文和结构说明生成两份完整手册")
add("tools/scripts/watch.html","本地原速审片、时间点与中断记录")
add("tools/scripts/desk3d.js","三维终端、按键、连线、翻面阵列与相机")
add("tools/scripts/test_desk3d.js","三维组件的无素材测试")
add("tools/scripts/review_video.py","媒体扫描、慢放、分区逐帧与区间音频核对")
add("tools/scripts/timeline.py","时间轴检查、跨版定位与恢复清单")
add("tools/scripts/check_captions.py","校验 SRT、同版台词及可选渲染边界")
add("tools/scripts/test_review.py","使用合成素材独立复测审片工具")
add("tools/scripts/shot_review.py","台本事件与源件核对、成片取证、移动裁框与换轨")
add("tools/scripts/test_shots.py","以合成样例验证缺件、字幕、局部与声音")
add("tools/scripts/test_performance.js","核验支撑点、调色、动作道具与三轨混音")

add("tools/scripts/visual.js","字形测量、章节、运镜、动作、口播与道具")
add("tools/scripts/production.js","场景隔离、素材依赖、变速、时间轴、混音与镜头缓存")
add("tools/scripts/verify_pack.py","检索本地素材和核对实际依赖")
add("tools/scripts/covers.js","四画幅封面、缩略图与发布文案导出")
add("tools/scripts/test_production.js","用合成图声测试制作组件")
add("tools/scripts/gallery.py","校验、检索并生成本地风格画廊")
add("tools/scripts/gallery.js","离线画廊对比与创作简报")
add("tools/scripts/test_gallery.py","隔离验证空库、样例和边界")
for group in ("series","benchmarks"):
    folder("knowledge/"+group,read("knowledge/"+group+"/README.md").splitlines()[0][2:])
add("knowledge/gallery.html","下载后双击打开的离线风格画廊")
add("knowledge/styles/taxonomy.json","风格维度与意图词典")
add("knowledge/styles/template.md","风格录入模板")
add("runtime/gallery.html","本地可视化风格画廊","本地")
add("runtime/styles.local.json","本机风格索引","本地")
for k,v in [("assets","素材清点与格式检查"),("audio","转写与混音"),("render","分段渲染与合成"),("validate","媒体质量检测")]:
    add("tools/scripts/"+k+".py",v,"预留")
add("tools/guides/","验证过的工具指南","预留")
add("tools/<工具名>/","独立安装，如 ffmpeg、blender、node、python","本地")
for k,v in zip("app config models plugins cache logs temp".split(),"程序本体 专属设置 模型权重 插件 缓存 日志 临时文件".split()):
    add("tools/<工具名>/"+k+"/",v,"本地")
folder("workflows","通用制作路线")
for k,v in [("production","新片制作与确认点"),("revision","改动影响范围和复测"),("learning","复盘与经验入库")]:
    add("workflows/"+k+".md",v)
folder("workflows/modules","十个专业模块的唯一方法原文")
for key,(path,name,body) in modules.items():
    add(path,name+"的步骤、输出、验收及返工")
folder("workflows/templates","空白记录模板")
for k,v in zip("project module assets storyboard audio review".split(),"项目首页与进度 单期执行记录 素材登记 导演台本与分镜 音轨时间表 验收与复盘".split()):
    add("workflows/templates/"+k+".md",v)
folder("modules","本期制作决策")
m="modules/YYYY-MM-DD-项目名/"
add(m,"正式立项时与项目区成对创建","本地")
add(m+"README.md","本期模块导航","本地")
for key,(_,name,_) in modules.items():
    add(m+key+"/",name+"执行记录，含 README.md","本地")
folder("projects","本期实际制作文件")
p="projects/YYYY-MM-DD-项目名/"
add(p,"正式立项时创建，跨日沿用","本地")
add(p+"README.md","唯一整体状态、确认版本、交接与下一步","本地")
subdirs = [
"script 原稿|characters 角色|images 图片|audio 录音|video 视频|subtitles 原字幕|references 本期参考",
"drafts 修改稿|final 定稿|director 导演台本",
"auditions 试音|voices 分角色人声|narration 正式口播|subtitles 字幕|timing 字词时间轴|sfx 音效|music 配乐|stems 分轨|mixed 混音",
"<方案名> 候选概念画面|selected 选定方案索引",
"boards 分镜图|keyframes 关键画面|animatics 动态预演",
"characters 人物|expressions 表情|poses 姿态|backgrounds 场景|props 道具|layers 分层|graphics 图形|source 美术源文件",
"remotion 网页动画工程|blender 三维工程|live2d 角色绑定|spine 骨骼动画|generated 生成片段|sequences 序列帧|shots 独立镜头|components 专属组件|compositing 合成工程|renders 中间渲染",
"action-tests 动作试验|style-tests 风格比较|previews 可观看样片|comparisons 版本对照",
"frames 抽帧|comparisons 前后对比|waveforms 波形|reports 技术报告|issues 缺陷与复测证据",
"video 成片|audio 正式音轨|subtitles 正式字幕|covers 封面|publishing 发布文案|packages 交付包"]
for (key,value),children in zip(cfg["projects"].items(),subdirs):
    add(p+key+"/",value+"，含 README.md","本地")
    for item in children.split("|"):
        k,v=item.split(" ",1)
        add(p+key+"/"+k+"/",v,"本地")
for k,v in zip(["src/","public/","package.json","<锁文件>","node_modules/"],"源码 媒体入口 依赖和命令 版本锁定 本地依赖".split()):
    add(p+"animation/remotion/"+k,v,"本地")
add(p+".venv/","项目 Python 环境","本地")
add(p+".runtime/","项目专属临时数据","本地")
add(p+".runtime/<工具名>/","按工具隔离","本地")
add(p+".runtime/<工具名>/<运行编号>/","temp、cache、frames、logs、profile","本地")
folder("library","可复用资产和组件")
for key in "characters voices backgrounds props actions cameras transitions effects sfx music".split():
    base="library/"+key
    folder(base,read(base+"/README.md").splitlines()[0][2:])
    add(base+"/<资源名>/","说明、预览、源码、依赖和授权，默认忽略","筛选")
folder("references","外部资料研究")
add("references/<参考名>/","外部参考对象，默认忽略","筛选")
for k,v in [("README.md","来源与可用范围"),("source/","参考原件"),("frames/","研究抽帧"),("analysis.md","研究结论")]:
    add("references/<参考名>/"+k,v,"筛选")
folder("knowledge","长期创作经验")
folder("references/public","已审核的公开分析与来源")
add("knowledge/creator.md","通用空白偏好模板")
add("knowledge/creator.local.md","使用者个人偏好","本地")
add("knowledge/private/","私有风格与经验","本地")
for k,v in [("styles","风格"),("techniques","制作技巧"),("cases","成功案例"),("failures","失败经验")]:
    folder("knowledge/"+k,v)
    if k=="techniques":add("knowledge/techniques/contrast.md","视觉表达手法与复测")
    if k=="failures":add("knowledge/failures/meaning.md","核对语义和画面")
    if k in ("styles","cases"):
        base=f"knowledge/{k}/<名称>/"
        add(base,v+"条目","预留")
        add(base+"README.md","有效原因、边界、关联证据","预留")
        for part in (["examples"] if k=="styles" else ["frames","clips"]):
            add(base+part+"/","参考证据，默认忽略","筛选")
    else:
        add(f"knowledge/{k}/<名称>.md",v+"与验证依据","预留")
folder("runtime","本机运行数据")
for k,v in [("reports/","检测结果"),("reports/REPORT.md","本机环境与工具状态"),("logs/","维护日志"),("cache/","可重建缓存"),("temp/","系统临时数据")]:
    add("runtime/"+k,v,"本地")
def rows(node, prefix="", base=""):
    for i,(part,(flag,note,children)) in enumerate(node.items()):
        last = i == len(node)-1
        assert flag and note, part
        path = base + part
        label = prefix + ("└── " if last else "├── ") + part + ("/" if children or path in directories else "")
        yield label, flag, note, path
        yield from rows(children,prefix+("    " if last else "│   "),path+"/")

listing=list(rows(tree))
tracked={path for _,flag,_,path in listing if flag=="提交" and path not in directories}
def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in ("W","F") else 1 for c in s)

legend="提交＝本版跟踪　预留＝未来验证后可提交　筛选＝默认忽略，获授权并审查后逐项放行　本地＝不提交"
explain="日期目录仅在正式立项时成对生成。其下十个模块和十个生产目录各带 README.md。更深的工作目录和独立工具按需建立，尖括号表示占位名称。单期记录和生产文件要另行备份。"
intro="从收到口播到交付，按顺序读主线，遇到退回条件就回对应环节。M 代表本期 modules 目录，P 代表同名 projects 目录。"
title="955Kane AI Video Studio · 制作手册"
md=[f"# {title}",intro,"[系统首页](README.md) · [制作路线原文](workflows/production.md) · [模块索引](workflows/modules/README.md) · [提交规则](.gitignore)","## 一　完整出片流程图","~~~text"]
md[-1:] = ["""~~~mermaid
flowchart TD
 A[口播稿与制作指令] --> B{任务类型}
 B -->|继续或修改| R[读取项目首页与已确认版本]
 B -->|新片| C[读取偏好与参考，检测能力并立项]
 C --> D[01 素材管理]
 C --> E[02 全稿分析]
 D --> F[03 试音与字幕]
 E --> F
 E --> G[04 创意导演]
 F --> G
 G -->|仅需方案| Z[交付创意文字]
 G --> H[05 分镜与预演]
 H --> I[06 美术与关键帧]
 I --> J[07 最难动作短测]
 J --> K{画质与表演通过}
 K -->|否| W[定位原画、动作或镜头问题]
 W --> H
 K -->|是| L[08 声音与 09 合成，输出可比样片]
 L --> M[10 样片内审]
 M -->|需返工| W
 M -->|通过| N{方向和语速是否已定}
 N -->|调整| G
 N -->|确认| O[锁定人声，更新整片时间轴]
 O --> P[04 至 07 分段完成台本、分镜、美术与动画]
 P --> Q[08 至 09 全片声画合成]
 Q --> T[10 技术检查与导演复核]
 T -->|问题帧| U[退回责任模块，修复后复测接缝]
 U --> T
 T -->|内部通过| V[交付版本与检查记录]
 V -->|要求修改| R
 R --> U
 V -->|阶段结束| X[复盘并筛选可迁移经验]
 X -.-> Y[下一期调用风格、组件与方法]
~~~""","### 逐步阅读与返工条件","~~~text"]
diagram=[]
for i,(a,b,c) in enumerate(steps,1):
    diagram.extend([f"【{i:02}】{a}","  │   "+b])
    if c:
        diagram.append("  ├── "+c)
    if i<len(steps):
        diagram.append("  ↓")

md.append(chr(10).join(diagram))
md+=["~~~","## 二　十个专业模块全文","每个模块的实际产物存入 P，对应决策写入 M。只有明确立项才生成这些本地目录。"]
for key,(path,name,body) in modules.items():
    md.extend([re.sub("^#", "###", body, flags=re.M),f"[查看 {name} 原文]({path})"])
md.extend(["## 三　完整目录树与 Git 提交范围",legend,explain,"~~~text","955Kane-AI-Video-Studio/"])
md+= [chr(10).join(a+" "*max(1,54-width(a))+"["+b+"] "+c for a,b,c,_ in listing),"~~~","第三方工具内部文件随发行包变化。保持 Git 暂存清单与授权范围一致。忽略规则不会自动撤回此前跟踪的文件。"]
e=html.escape
web=['''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>955Kane AI Video Studio · 制作手册</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f6;color:#172e39;font:16px/1.75 system-ui,"Microsoft YaHei",sans-serif}
header{background:#102d37;color:white;padding:36px 6vw}header p{margin:4px 0;color:#b4e6db}h1{font-size:clamp(26px,4vw,42px);margin:6px 0}nav{display:flex;position:sticky;top:0;background:white;z-index:2;border-bottom:1px solid #ddd;padding:12px 5vw;gap:4vw}a{color:#07665c;text-decoration:none;font-weight:600}a:hover{text-decoration:underline}main{max-width:1060px;margin:auto;padding:0 18px 64px}section,article{scroll-margin-top:88px}section{margin-top:36px}article,.step{background:white;padding:18px 24px;border-radius:10px;border:1px solid #dce6e4}article{margin:18px 0}h3,h4,p{margin:6px 0}h4{color:#09695f;margin-top:16px}h3{font-size:20px}b{color:#087363;margin-right:14px}aside{background:#fff3db;color:#805113;padding:8px 14px;margin-top:10px;border-radius:6px}.down{text-align:center;color:#087363;font-size:22px}.jump{display:flex;flex-wrap:wrap;gap:8px 20px}.scroll{overflow:auto;background:white;border-radius:10px;margin-top:18px}table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:6px 12px;text-align:left;border-bottom:1px solid #e8efee}td:first-child{white-space:pre;font-family:Consolas,monospace}td:nth-child(2){white-space:nowrap;font-weight:bold}td:last-child{min-width:220px}.提交{color:#06715a}.本地{color:#aa3c33}.筛选{color:#935d00}.预留{color:#315db2}tr.group{background:#e2f2ee;font-weight:bold}
@media(max-width:600px){nav{font-size:14px;gap:0;justify-content:space-between}article,.step{padding:12px}h3{font-size:17px}}@media print{nav{position:static}.scroll{overflow:visible}article,.step{break-inside:avoid}table{font-size:10px}}
</style><header><p>955Kane AI Video Studio　 /　 制作手册</p><h1>从口播稿到交付</h1><p>12 个流程节点　·　10 个专业模块　·　9 个工作区</p></header>
<nav><a href="#flow">出片流程图</a><a href="#modules">十模块全文</a><a href="#tree">目录树与提交规则</a></nav>
<main><section id="flow"><h2>01　完整出片流程图</h2>''',f'<p>{intro}</p>']
def flow_diagram():
    parts = ['''<style>
    #flow>p{margin-bottom:12px}.chart{background:white;border:1px solid #dce6e4;border-radius:16px;overflow:auto}
    .chart svg{display:block;width:100%;height:auto}.chart a:hover rect,.chart a:focus rect{stroke:#245cf0;stroke-width:3}
    .chart text{font-family:"Microsoft YaHei","PingFang SC",sans-serif;text-anchor:middle;font-size:17px;font-weight:600}
    .chart text.note{font-size:15px;font-weight:500}.step{scroll-margin-top:86px}
    #zoom{margin:6px 0 12px;color:#09584e;cursor:pointer}.legend{display:flex;gap:18px;flex-wrap:wrap;align-items:center;font-size:14px;margin-bottom:10px}
    #zoom:checked~.chart svg{min-width:1100px}.legend span{font-weight:bold}
    @media(max-width:600px){.chart svg{min-width:0}}@media print{.chart svg{min-width:0!important}.chart{break-inside:avoid}}
    </style><div class="legend"><span style="color:#087868">↓ 制作主线</span><span style="color:#a34416">↶ 反馈与返工</span>点击节点查看步骤，放大后可左右滑动</div>
    <input id="zoom" type="checkbox"> <label for="zoom">放大查看</label>
    <div class="chart"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1140" role="group" aria-label="从口播稿到交付的十二步制作流程及返工路径"><defs>''']
    for name, color in [('main','#148271'), ('back','#c2602a')]:
        parts.append(f'<marker id="{name}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10Z" fill="{color}"/></marker>')
    parts.append('</defs>')
    def line(d, back=False):
        color, marker = ('#c2602a','back') if back else ('#148271','main')
        parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round" marker-end="url(#{marker})"/>')
    def label(x,y,text,color='#19483f',small=False):
        cls = 'note' if small else 'title'
        parts.append(f'<text x="{x}" y="{y}" class="{cls}" fill="{color}">{text}</text>')
    def box(n,x,y,w,title,sub='',mode='plain'):
        fill,stroke,ink={'plain':('#eef8f5','#93c8ba','#0d5147'),'dark':('#124c50','#124c50','white'),'back':('#fff3e9','#e8b18e','#963f19'),'gate':('#eaf0ff','#acc1ed','#25498c')}[mode]
        parts.append(f'<a href="#step{n}" aria-label="{title}"><rect x="{x-w/2}" y="{y-30}" width="{w}" height="60" rx="12" fill="{fill}" stroke="{stroke}"/>')
        label(x,y-3 if sub else y+6,title,ink)
        if sub:
            label(x,y+18,sub,ink,True)
        parts.append('</a>')
    for y in [50,142,326,418,510,602,694,802,902,1002]:
        end={694:772,802:872,902:972}.get(y,y+62)
        if y not in (142,1002):
            line(f'M450 {y+30}V{end-2}')
    for x in [292,608]:
        line(f'M450 172V188H{x}V202')
        line(f'M{x} 264V280H450V294')
    line('M450 1032V1062')
    box(1,450,50,356,'01　口播稿与制作要求','识别任务 · 查偏好与可用能力','dark')
    box(2,450,142,356,'02　建立本期项目','配对执行记录与生产工程')
    box(3,292,234,276,'03 A　清点素材与授权')
    box(3,608,234,276,'03 B　全稿分析与叙事目标')
    box(4,450,326,356,'04　配音与创意导演','同段人声 · 可比较的文字方案')
    box(5,450,418,356,'05　分镜与美术关键帧','镜头衔接 · 角色与道具一致性')
    box(6,450,510,356,'06　关键动作是否通过？','先试最难的 2～3 秒','gate')
    box(7,450,602,356,'07　合成样片并内审','动作、声音、字幕与画面')
    box(8,450,694,356,'08　方向与语速是否已定？','直出时内部试演 · 其余按约定','gate')
    box(9,450,802,356,'09　锁定人声，分段制作全片','更新台本、分镜、动作与声画合成')
    box(10,450,902,356,'10　技术和导演复核通过？','检查参数、连续性、表演和可读性','gate')
    box(11,450,1002,356,'11　正式交付与用户反馈','视频、字幕、工程和检查记录')
    box(12,450,1094,356,'12　复盘与能力积累','获准后沉淀经验与组件','dark')
    for y,txt in [(561,'通过'),(747,'确认'),(956,'通过'),(1054,'交付')]:
        label(484,y,txt,'#087868',True)
    box(1,767,50,198,'已有项目','读取状态，按需修改','plain')
    line('M628 50H666')
    box(4,131,326,194,'仅委托创意','交付方案后结束')
    line('M272 326H230')
    for n,y,title,sub,target in [(6,510,'未过 · 修正难点','改画面或换动作技术',418),(10,902,'未过 · 定位问题帧','修复后复测接缝',802)]:
        box(n,767,y,198,title,sub,'back')
        line(f'M628 {y}H666',True)
        line(f'M767 {y-30}V{target}H631',True)
    box(8,131,694,194,'调整方向','改创意或重新试片','back')
    line('M272 694H230',True)
    line('M131 664V370H251V340H269',True)
    box(11,131,1002,194,'要求修改','保留原版，另存新稿','back')
    line('M272 1002H230',True)
    line('M131 972V802H269',True)

    parts.append('</svg></div><h2>逐步说明与返工条件</h2>')
    return ''.join(parts)


web.append(flow_diagram())
for i,(a,b,c) in enumerate(steps,1):
    web.append(('<div class="down">↓</div>' if i>1 else '')+f'<div class="step" id="step{i}"><h3><b>{i:02}</b>{e(a)}</h3><p>{e(b)}</p>'+ (f'<aside>{e(c)}</aside>' if c else '')+'</div>')
web.append('</section><section id="modules"><h2>02　十个专业模块全文</h2><div class="jump">')
for k,(_,name,_) in modules.items():
    web.append(f'<a href="#{k}">{k[:2]} {name}</a>')
web.append('</div>')
for k,(_,_,body) in modules.items():
    web.append(f'<article id="{k}">')
    for line in body.splitlines():
        if line:
            tag="h3" if line.startswith("# ") else "h4" if line.startswith("## ") else "p"
            web.append(f'<{tag}>{e(line.lstrip("# "))}</{tag}>')
    web.append('</article>')
web.append(f'</section><section id="tree"><h2>03　完整目录树与 Git 提交范围</h2><p>{legend}</p><p>{explain}</p><div class="scroll"><table><tr><th>955Kane-AI-Video-Studio/</th><th>Git</th><th>用途</th></tr>')
for a,b,c,d in listing:
    group="group" if "/" not in d and d in directories else ""
    web.append(f'<tr class="{group}"><td>{e(a)}</td><td class="{b}">{b}</td><td>{e(c)}</td></tr>')
web.append('</table></div></section></main></html>')
for file, content in [("GUIDE.md",(chr(10)*2).join(md).replace("~~~text"+chr(10)*2,"~~~text"+chr(10)).replace("955Kane-AI-Video-Studio/"+chr(10)*2,"955Kane-AI-Video-Studio/"+chr(10))),("GUIDE.html",chr(10).join(web))]:
    data=(content+chr(10)).encode()
    if "--check" in sys.argv:
        if (root/file).read_bytes()!=data:
            sys.exit("需要刷新 "+file)
    else:
        (root/file).write_bytes(data)
print(len(tracked),"tracked entries,",len(listing),"tree entries")

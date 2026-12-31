// Offline only. All catalog strings go through textContent.
const {items,taxonomy:T}=catalog
const el=(tag,parent,text,cls)=>{
  const n=document.createElement(tag)
  if(text!==undefined)n.textContent=text
  if(cls)n.className=cls
  parent.append(n)
  return n
}
const button=(p,s,fn,c)=>Object.assign(el('button',p,s,c),{onclick:fn})
const css=el('style',document.head)
css.textContent=`
*{box-sizing:border-box}body{margin:0;background:#f3f3ec;color:#1c2927;font:15px/1.65 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1480px;margin:auto;padding:30px 4vw 80px}
header,.bar,.row{display:flex;align-items:center;gap:10px;flex-wrap:wrap}header{border-bottom:1px solid #c6ccc1;padding-bottom:20px}header strong{letter-spacing:2px;font-size:13px;margin-right:auto}strong i{display:inline-block;width:14px;height:14px;border-radius:50%;background:#ef5935;margin-right:10px}
h1{font-size:clamp(33px,5vw,65px);margin:30px 0 0;letter-spacing:-.04em;line-height:1.25}h2,h3,p{margin:8px 0}small,.muted{color:#60706a}small{font-size:13px}
button,select,input,textarea{border:1px solid #cbd0c8;background:#fffef9;font:inherit;color:inherit;border-radius:9px;padding:9px 14px;max-width:100%}button,select{cursor:pointer}button:hover,button:focus-visible,select:hover{border-color:#146b55}button.on,button.dark{background:#144a40;color:white;border-color:#144a40}button.on{background:#be4425;border-color:#be4425}
.bar{margin:24px 0 18px}.bar input{flex:1;min-width:190px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(310px,100%),1fr));gap:22px;margin-top:18px}
article{border-radius:16px;overflow:hidden;background:#fffef9;border:1px solid #d8dcd4;min-width:0}article .inside{padding:15px 18px 19px}article .row{justify-content:space-between}h3{font-size:19px;line-height:1.4}article button{padding:6px 11px;font-size:14px}
.media{display:block;width:100%;aspect-ratio:16/9;object-fit:contain;background:#142e34;color:#d3eadb;text-align:center;max-height:55vh}div.media{display:grid;place-items:center;font-size:21px}img.media{cursor:pointer}b{font-weight:600}.tags{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 15px}.tags span{padding:3px 9px;background:#e5f0e9;color:#215340;border-radius:6px;font-size:13px}
dialog{width:min(960px,96vw);max-height:92vh;overflow:auto;background:#fbfaf4;border:0;border-radius:17px;padding:22px;color:inherit}dialog::backdrop{background:#0c2529bb}dialog .row{justify-content:space-between}dialog .media{margin:12px auto}textarea{width:100%;min-height:90px}.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(270px,100%),1fr));gap:15px}.choice{display:grid;grid-template-columns:1fr 2fr auto;align-items:center;gap:8px;padding:7px 0}.choice select{width:100%}.empty{padding:38px;border:1px dashed #9fab9f;border-radius:15px;margin-top:15px}
nav{display:flex;gap:6px;flex-wrap:wrap;margin:24px 0 10px;border-bottom:1px solid #c6ccc1}
nav button{border:none;background:none;padding:12px 14px;border-radius:0;font-weight:650;color:#54635e;border-bottom:3px solid transparent}
nav button[aria-pressed=true]{border-color:#dd532e;color:#143f36}
nav span{font:12px system-ui;margin-left:7px;background:#dfe7dd;border-radius:6px;padding:3px 6px}
[hidden]{display:none!important}.bar{margin:16px 0;gap:7px}.bar>*{font-size:14px;padding:8px 10px}
.grid{grid-template-columns:repeat(auto-fill,minmax(min(345px,100%),1fr))}
.grid.single,.grid.blank{grid-template-columns:1fr}
.single article{display:grid;grid-template-columns:minmax(0,1.65fr) minmax(320px,1fr);align-items:center}
.single .inside{padding:25px}.single h3{font-size:clamp(22px,2vw,30px)}
.single .media{max-height:none}.single article p{margin:14px 0}
.covers{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;padding:16px;background:#192b2d;color:white}
.covers.one{grid-template-columns:1fr}
figure{margin:0;display:grid;grid-template-rows:1fr auto;align-items:center;text-align:center}
figure img{max-height:23vh;max-width:100%;margin:auto;cursor:zoom-in}
.one img,dialog .one img{max-height:59vh;cursor:zoom-out}
figcaption{font-size:12px;margin-top:4px}
.ratios{display:flex;justify-content:center;flex-wrap:wrap;gap:5px;padding:10px}
.ratios button{font-size:13px;padding:5px 9px}
article .inside,.pair>*{min-width:0}article,dialog{overflow-wrap:anywhere}
@media(max-width:850px){.single article{display:block}.single .inside{padding:16px}nav button{padding:8px 6px;font-size:14px}nav span{margin-left:3px}}
@media(max-width:600px){nav{justify-content:space-between;gap:0}nav button{font-size:13px;padding:9px 2px}nav span{font-size:10px;padding:2px 4px}main{padding:16px}.bar>*{flex:1 1 40%}.bar input{flex-basis:100%}dialog{padding:14px}header strong{width:100%}.choice{font-size:13px}}
`
const main=el('main',document.body),head=el('header',main)
el('strong',head).innerHTML='<i></i>AI VIDEO STUDIO　/　视觉资料室'
const modal=el('dialog',document.body)
const close=()=>{modal.querySelectorAll('video').forEach(v=>v.pause());modal.close()}
modal.oncancel=close
function panel(title){
  document.querySelectorAll('main video').forEach(v=>v.pause());close();modal.replaceChildren()
  const top=el('div',modal,undefined,'row');el('h2',top,title)
  button(top,'关闭 ×',close)
  modal.showModal();modal.scrollTop=0
}
let memory={},compare=[],section='视频风格'
try{memory=JSON.parse(localStorage.getItem('studio-styles-v1')||'{}')}catch{}
function save(){
  try{localStorage.setItem('studio-styles-v1',JSON.stringify(memory))}
  catch{alert('浏览器未允许持久保存，请导出记录。')}
}
function download(name,text){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}))
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function select(p,title,values){
  const s=el('select',p);s.setAttribute('aria-label',title);s.add(new Option(title,''))
  for(const [k,v] of Object.entries(values))s.add(new Option(v,k))
  return s
}
const opts=a=>Object.fromEntries([...new Set(a)].map(x=>[x,x]))
const mix=button(head,'＋ 组合创作',()=>combine(compare),'dark')
const cmp=button(head,'对比 0 / 3',comparison)
button(head,'导出收藏与反馈',()=>download('styles.local.json',JSON.stringify(memory,null,2)))
el('h1',main,'创作参考库')
el('p',main,'先想观众该看到什么，再挑选画面与动作。可以跨风格组合，也可以完全自由创作。','muted')
const nav=el('nav',main)
nav.setAttribute('aria-label','参考分类')
const tabs=['视频风格','封面风格','表现手法','收藏'].map(name=>{
  const node=button(nav,name,()=>{section=name;clearFilters()})
  return {node,name,count:el('span',node)}
})
const intro=el('div',main,undefined,'muted')
const bar=el('div',main,undefined,'bar')
const query=el('input',bar);query.placeholder='搜索风格、情绪、技法…';query.type='search'
const kind=select(bar,'全部层次',opts(T.kinds)),scope=select(bar,'使用范围',opts(T.scopes))
const intent=select(bar,'创作意图',opts([...T.intent,...items.flatMap(x=>x.intent)]))
const dim=select(bar,'全部维度',Object.fromEntries(Object.entries(T.dimensions).map(([k,v])=>[k,k+' '+v.name])))
const state=select(bar,'验证状态',opts(T.states))
const technique=select(bar,'全部手法',opts(items.map(x=>x.technique).filter(Boolean)))
function clearFilters(){
  for(const e of [query,kind,scope,intent,dim,state,technique])e.value=''
  render()
}
button(bar,'清空筛选',clearFilters)
const status=el('div',main,undefined,'row'),counter=el('b',status)
button(status,'随机探索 ↗',()=>{if(filtered.length)detail(pick(filtered));else combine([])})
const grid=el('div',main,undefined,'grid')
const pick=a=>a[Math.floor(Math.random()*a.length)]
let filtered=[]
function tags(p,list){
  const box=el('div',p,undefined,'tags')
  for(const t of list)el('span',box,t)
}
function media(p,x,full){
  if(x.covers){
    const wrap=el('div',p), view=el('div',wrap), controls=el('div',wrap,undefined,'ratios')
    const choices=['全部',...Object.keys(x.covers)]
    function show(key){
      view.replaceChildren()
      view.className=key==='全部'?'covers':'covers one'
      for(const [ratio,url] of Object.entries(x.covers)){
        if(key!=='全部'&&key!==ratio)continue
        const figure=el('figure',view),img=el('img',figure)
        img.src=url;img.alt=x.title+' '+ratio
        img.onclick=()=>show(key==='全部'?ratio:'全部')
        el('figcaption',figure,ratio)
      }
      Array.from(controls.children).forEach(b=>b.setAttribute('aria-pressed',String(b.textContent===key)))
      for(const b of controls.children)b.className=b.textContent===key?'dark':''
    }
    choices.forEach(ratio=>button(controls,ratio,()=>show(ratio)))
    show('全部')
    return
  }
  if(x.clip&&(full||x.category==='视频风格'||!x.image)){
    const v=el('video',p,undefined,'media');v.src=x.clip;v.controls=true;v.muted=x.category!=='视频风格'||!!p.closest('.pair');v.playsInline=true;v.preload='metadata'
    v.onplay=()=>{if(!v.closest('.pair'))document.querySelectorAll('video').forEach(other=>{if(other!==v)other.pause()})}
    if(x.image)v.poster=x.image
  }else if(x.image){
    const img=el('img',p,undefined,'media')
    img.src=x.image;img.alt=x.title;img.loading='lazy';img.onclick=()=>detail(x)
  }else el('div',p,x.clip?'▶ 查看动态预览':'文字灵感 · 待试验','media')
}
function detail(x){
  panel(x.title);media(modal,x,true)
  tags(modal,[x.category,x.technique,x.kind,x.state,...x.intent,...x.scope].filter(Boolean))
  if(x.feature)el('h3',modal,x.feature)
  for(const [name,v] of [['视觉原理',x.why],['实现方法',x.method],['适用边界',x.risk],['可变化',x.free],['证据',x.evidence],['来源与授权',x.source]])
    if(v){el('b',modal,name);el('p',modal,v)}
  for(const [k,v] of Object.entries(x.dimensions))el('p',modal,T.dimensions[k].name+'　'+v.join(' / '))
  el('p',modal,'认可范围　'+(Object.entries(x.approval||{}).map(([k,v])=>k+' '+v).join(' · ')||'待确认'))
  const row=el('div',modal,undefined,'row')
  for(const id of x.related||[]){const y=items.find(i=>i.id===id);button(row,'关联 · '+y.title,()=>detail(y))}
  const note=el('textarea',modal);note.placeholder='只喜欢运镜？记录具体范围，保存在当前浏览器。'
  note.value=memory[x.id]?.note||''
  button(modal,'保存反馈',()=>{(memory[x.id]??={}).note=note.value;save();close()})
  button(modal,'用此风格组合',()=>combine([x]),'dark')
}
const matches=(x,name)=>name==='收藏'?memory[x.id]?.star:x.category===name
function render(){
  for(const {node,name,count} of tabs){
    node.setAttribute('aria-pressed', String(name===section))
    count.textContent=items.filter(x=>x.state!=='已停用'&&matches(x,name)).length
  }
  technique.hidden=section!=='表现手法'
  intro.textContent={'视频风格':'10 秒完整样片 · 每条聚焦一个可辨识的特点','封面风格':'同一设计的四种构图 · 点击图片放大或切换画幅','表现手法':'按动作所需时长演示 · 选择手法分组筛选','收藏':'当前浏览器保存的跨分类参考'}[section]
  filtered=items.filter(x=>{
    if(!matches(x,section)||technique.value&&technique.value!==x.technique)return false
    let text=JSON.stringify(x)
    for(const [k,a] of Object.entries(T.aliases))if(text.includes(k))text+=' '+a.join(' ')
    return query.value.trim().toLowerCase().split(/\s+/).every(s=>text.toLowerCase().includes(s))&&
      (!kind.value||x.kind===kind.value)&&(!dim.value||x.dimensions[dim.value])&&
      (!scope.value||x.scope.includes(scope.value))&&(!intent.value||x.intent.includes(intent.value))&&
      (state.value?x.state===state.value:x.state!=='已停用')
  })
  counter.textContent=filtered.length+' 项　·　'+Object.keys(T.dimensions).length+' 个维度'
  grid.className='grid'+(!filtered.length?' blank':filtered.length===1?' single':'');cmp.textContent='对比 '+compare.length+' / 3'
  grid.replaceChildren()
  if(!filtered.length)el('div',grid,section==='收藏'?'还没有匹配的收藏。':items.length?'没有匹配项，调整筛选后重试。':'还没有条目。可先用「组合创作」探索方向，或按模板添加自己的作品。','empty')
  for(const x of filtered){
    const card=el('article',grid);media(card,x,false)
    const box=el('div',card,undefined,'inside'),top=el('div',box,undefined,'row')
    el('small',top,[x.technique||x.category,x.seconds?x.seconds+' 秒':'',x.state].filter(Boolean).join(' · '))
    button(top,memory[x.id]?.star?'★ 已收藏':'☆ 收藏',()=>{const m=memory[x.id]??={};m.star=!m.star;save();render()})
    el('h3',box,x.title)
    el('p',box,x.feature||x.why)
    tags(box,x.intent)
    const row=el('div',box,undefined,'row')
    button(row,x.clip?'▶ 预览与详情':'查看详情',()=>detail(x),'dark')
    const has=compare.includes(x)
    button(row,has?'移出对比':'加入对比',()=>{
      if(has)compare=compare.filter(i=>i!==x)
      else if(compare.length<3)compare.push(x)
      else return alert('最多同时对比三项')
      render()
    },has?'on':'')
  }
}
function comparison(){
  panel('并排对比')
  if(!compare.length)return el('p',modal,'请先在卡片上选择要对比的条目。')
  const row=el('div',modal,undefined,'pair')
  for(const x of compare){
    const col=el('div',row);el('h3',col,x.title);media(col,x,true);el('p',col,x.why);el('small',col,x.risk)
  }
  const videos=Array.from(row.querySelectorAll('video'))
  if(videos.length){
    button(modal,'同步从头播放',()=>videos.forEach(v=>{v.currentTime=0;v.play().catch(()=>{})}))
    button(modal,'暂停',()=>videos.forEach(v=>v.pause()))
    const scrub=el('input',modal);scrub.type='range';scrub.value=0;scrub.setAttribute('aria-label','同步进度')
    scrub.oninput=()=>videos.forEach(v=>{if(v.duration){v.pause();v.currentTime=v.duration*scrub.value/100}})
  }
  button(modal,'合并为灵感组合',()=>combine(compare),'dark')
}
function combine(selected){
  panel('自由组合')
  el('p',modal,'随机探索只改变未锁定项。留空的维度自由创作。跨画风时先确认角色辨识和视线，再试最难的动作。')
  const modes=['自由探索','延续','融合','变体']
  const mode=select(modal,'选择创作方式',opts(modes))
  mode.value='自由探索'
  const guidance=el('p',modal,undefined,'muted')
  const rules={'自由探索':'从选题出发，可忽略全部参考。','延续':'保留首个参考的核心特点，替换情景。','融合':'从不同参考中各选一个特点，先试最难的衔接。','变体':'保留辨识点，改变场景、视角或节奏。'}
  mode.onchange=()=>{guidance.textContent=rules[mode.value||'自由探索']}
  mode.onchange()
  const fields=[]
  const actions=el('div',modal,undefined,'row')
  const brief=()=>['创作参考 · 待试验','创作方式　'+(mode.value||'自由探索'),guidance.textContent,...fields.filter(f=>f.s.value).map(f=>f.name+'　'+f.s.value),
    ...selected.map(x=>x.category+' · '+x.title+' · '+(x.feature||x.why)+' · '+x.risk),'允许调整，先验证焦点、动作与转场。'].join('\n')
  button(actions,'随机探索',()=>fields.forEach(f=>{if(!f.lock.checked)f.s.selectedIndex=Math.random()<.42?1+Math.floor(Math.random()*(f.s.length-1)):0}))
  button(actions,'全部自由',()=>{mode.value='自由探索';mode.onchange();fields.forEach(f=>{f.s.value='';f.lock.checked=false})})
  button(actions,'导出创作简报',()=>download('brief.txt',brief()),'dark')
  for(const [key,v] of Object.entries(T.dimensions)){
    if(key.endsWith('01'))el('h3',modal,T.systems[key[0]])
    const row=el('div',modal,undefined,'choice');el('b',row,v.name)
    const s=select(row,'自由发挥',opts([...v.tags,...items.flatMap(x=>x.dimensions[key]||[])]))
    s.value=selected.flatMap(x=>x.dimensions[key]||[])[0]||''
    const label=el('label',row,'锁定 '),lock=el('input',label);lock.type='checkbox'
    fields.push({name:v.name,s,lock})
  }
}
bar.oninput=render
render()

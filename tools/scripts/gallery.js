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
.facets{margin-bottom:15px}.options{padding:12px;background:#e7ece4;border-radius:10px;margin:10px 0}
.options .row{margin-top:7px}.facets button,.choice button{font-size:14px;padding:6px 11px}
.pairtag{display:inline-flex}.pairtag button:first-child{border-radius:8px 0 0 8px}.pairtag button:last-child{border-radius:0 8px 8px 0;border-left:0}
.facets+.row:not(:empty){margin-bottom:14px}.facets+.row button{font-size:13px;padding:4px 10px}
details{margin:12px 0;border:1px solid #d6dfd7;border-radius:10px;padding:10px}
summary{cursor:pointer;font-weight:650}.choice{grid-template-columns:105px minmax(0,1fr) auto;border-top:1px solid #ddd;margin-top:10px}
.choice input:not([type=checkbox]){font-size:13px;padding:6px;margin-top:7px;width:100%}
.choice .row{justify-content:flex-start;gap:5px}
@media(max-width:600px){.choice{grid-template-columns:1fr auto}.choice>div{grid-column:1/-1;grid-row:2}.facets .row{gap:6px}}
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
const query=el('input',bar);query.placeholder='搜索核心特点、情绪、技法，用 ! 排除';query.type='search'
const active=new Map()
const ratingOf=x=>memory[x.id]?.rating||x.rating
const dates=x=>[...new Set([...(x.used||[]),...(memory[x.id]?.used||[])])].sort()
const last=x=>dates(x).at(-1)
function recent(x){
  const date=last(x)
  if(!date)return '未登记使用'
  const age=Date.now()-Date.parse(date)
  return age<30*86400000?'近30天用过':'超过30天'
}
function values(x,key){
  if(key==='technique')return [x.technique,...(x.also||[])].filter(Boolean)
  if(key==='rating')return [ratingOf(x)]
  if(key==='recent')return [recent(x)]
  const v=x.dimensions[key]??x[key]
  return Array.isArray(v)?v:v?[v]:[]
}
const nameOf=k=>T.facets[k]||T.dimensions[k].name
const recentSort=select(bar,'默认排序',{'old':'优先较少使用','new':'最近使用在前'})
button(bar,'清空筛选',clearFilters)
const filters=el('div',main,undefined,'facets')
const selectedTags=el('div',main,undefined,'row')
let openKey='',expanded=false
function clearFilters(){
  active.clear();openKey='';expanded=false
  query.value=recentSort.value=''
  render()
}
function toggle(key,tag,sign){
  if(!active.has(key))active.set(key,new Map())
  const rules=active.get(key)
  if(rules.get(tag)===sign)rules.delete(tag)
  else rules.set(tag,sign)
  if(!rules.size)active.delete(key)
  render()
}
function drawFilters(){
  filters.replaceChildren();selectedTags.replaceChildren()
  const source=items.filter(x=>matches(x,section))
  const keys=[...new Set([...T.primary[section],...Object.keys(T.facets).filter(k=>k!=='category'||section==='收藏'),
    ...(section==='封面风格'?T.coverDimensions:Object.keys(T.dimensions))])]
  const groups=keys.map(k=>[k,[...new Set(source.flatMap(x=>values(x,k)))]])
    .filter(([k,list])=>list.length&&(!['视频风格','封面风格'].includes(section)||k!=='technique'))
  const primary=groups.filter(([k])=>T.primary[section].includes(k))
  const more=groups.filter(([k])=>!T.primary[section].includes(k))
  const row=el('div',filters,undefined,'row')
  for(const [key] of [...primary,...(expanded?more:[])]){
    const b=button(row,nameOf(key)+(active.has(key)?' · '+active.get(key).size:''),()=>{
      openKey=openKey===key?'':key;drawFilters()
    },openKey===key?'dark':'')
    b.dataset.key=key;b.setAttribute('aria-expanded',String(openKey===key))
  }
  if(more.length)button(row,expanded?'收起筛选':'更多筛选',()=>{
    expanded=!expanded;openKey='';drawFilters()
  })
  const options=groups.find(([key])=>key===openKey)
  if(options){
    const box=el('div',filters,undefined,'options'), key=options[0]
    el('small',box,'同组任选 · 跨组同时满足 · 减号排除')
    const buttons=el('div',box,undefined,'row')
    for(const tag of options[1]){
      const pair=el('div',buttons,undefined,'pairtag')
      for(const sign of [1,-1]){
        const b=button(pair,sign===1?tag:'−',()=>toggle(key,tag,sign),
          active.get(key)?.get(tag)===sign?(sign===1?'dark':'on'):'')
        b.setAttribute('aria-label',(sign===1?'包含':'排除')+tag)
        b.setAttribute('aria-pressed',String(active.get(key)?.get(tag)===sign))
      }
    }
  }
  for(const [key,rules] of active)for(const [tag,sign] of rules){
    button(selectedTags,(sign<0?'排除 ':'')+nameOf(key)+' · '+tag+' ×',()=>toggle(key,tag,sign),sign<0?'on':'dark')
  }
}
function accepts(x){
  if(!matches(x,section))return false
  if(x.state==='已停用'&&active.get('state')?.get('已停用')!==1)return false
  for(const [key,rules] of active){
    const tags=values(x,key), include=[]
    for(const [tag,sign] of rules){
      if(sign<0&&tags.includes(tag))return false
      if(sign>0)include.push(tag)
    }
    if(include.length&&!include.some(t=>tags.includes(t)))return false
  }
  const text=x.searchText+' '+ratingOf(x)
  return query.value.trim().toLowerCase().split(/\s+/).every(s=>s.startsWith('!')?!text.includes(s.slice(1)):text.includes(s))
}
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
    const v=el('video',p,undefined,'media');v.src=x.clip;v.controls=true
    const listen=x.category==='视频风格'||(full && x.technique==='声音设计')
    v.muted=!listen||!!p.closest('.pair');v.playsInline=true;v.preload='metadata'
    v.onplay=()=>{if(!v.closest('.pair'))document.querySelectorAll('video').forEach(other=>{if(other!==v)other.pause()})}
    if(x.image)v.poster=x.image
  }else if(x.image){
    const img=el('img',p,undefined,'media')
    img.src=x.image;img.alt=x.title;img.loading='lazy';img.onclick=()=>detail(x)
  }else el('div',p,x.clip?'▶ 查看动态预览':'文字灵感 · 待试验','media')
}
function detail(x){
  panel(x.title);media(modal,x,true)
  tags(modal,[x.category,x.technique,x.state,ratingOf(x),...x.intent,...x.scope].filter(Boolean))
  if(x.feature)el('h3',modal,x.feature)
  for(const [name,v] of [['视觉原理',x.why],['实现方法',x.method],['适用边界',x.risk],['可变化',x.free],['证据',x.evidence],['来源与授权',x.source]])
    if(v){el('b',modal,name);el('p',modal,v)}
  for(const [k,v] of Object.entries(x.dimensions))el('p',modal,T.dimensions[k].name+'　'+v.join(' / '))
  el('p',modal,'认可范围　'+(Object.entries(x.approval||{}).map(([k,v])=>k+' '+v).join(' · ')||'待确认'))
  const row=el('div',modal,undefined,'row')
  for(const id of x.related||[]){const y=items.find(i=>i.id===id);button(row,'关联 · '+y.title,()=>detail(y))}
  for(const [label,info] of Object.entries(x.mediaInfo)){
    el('small',modal,[label==='clip'?'视频':label,info.width+'×'+info.height,info.ratio,
      info.fps?info.fps+' fps':'',label==='clip'?x.seconds+' 秒':'',Math.ceil(info.bytes/1024)+' KB'].filter(Boolean).join(' · ')).style.display='block'
  }
  if(x.also?.length)el('p',modal,'关联手法　'+x.also.join(' / '))
  for(const [key,list] of [['适用内容',x.subject],['融合方向',x.blend],['制作技术',x.technology]]){
    if(list?.length)el('p',modal,key+'　'+list.join(' / '))
  }
  if(x.cost)el('p',modal,'制作复杂度估计　'+x.cost)
  el('h3',modal,'本机使用与反馈')
  const rating=select(modal,'用户认可',opts(T.ratings))
  rating.value=ratingOf(x)
  const used=el('div',modal,undefined,'row')
  function showUse(){
    used.replaceChildren()
    el('small',used,'已登记使用日　'+(dates(x).join('、')||'无'))
    const now=new Date()
    const today=new Date(now-now.getTimezoneOffset()*60000).toISOString().slice(0,10)
    const local=memory[x.id]?.used||[]
    if(!(x.used||[]).includes(today))button(used,local.includes(today)?'撤销今日使用':'标记今日使用',()=>{
      ;(memory[x.id]??={}).used=local.includes(today)?local.filter(d=>d!==today):[...local,today]
      save();showUse();render()
    })
  }
  showUse()
  const note=el('textarea',modal);note.placeholder='记录认可或不喜欢的具体范围，例如镜头、表演、声音。仅保存在本机。'
  note.value=memory[x.id]?.note||''
  button(modal,'保存反馈',()=>{
    const record=memory[x.id]??={}
    record.note=note.value;record.rating=rating.value||x.rating
    save();close();render()
  })
  button(modal,'用此风格组合',()=>combine([x]),'dark')
}
const matches=(x,name)=>name==='收藏'?memory[x.id]?.star:x.category===name
function render(){
  for(const {node,name,count} of tabs){
    node.setAttribute('aria-pressed', String(name===section))
    count.textContent=items.filter(x=>x.state!=='已停用'&&matches(x,name)).length
  }
  drawFilters()
  filtered=items.filter(accepts)
  if(recentSort.value==='old')filtered.sort((a,b)=>dates(a).length-dates(b).length||(last(a)||'').localeCompare(last(b)||''))
  if(recentSort.value==='new')filtered.sort((a,b)=>(last(b)||'').localeCompare(last(a)||''))
  counter.textContent=filtered.length+' 项'
  grid.className='grid'+(!filtered.length?' blank':filtered.length===1?' single':'');cmp.textContent='对比 '+compare.length+' / 3'
  grid.replaceChildren()
  if(!filtered.length)el('div',grid,section==='收藏'?'还没有匹配的收藏。':items.length?'没有匹配项，调整筛选后重试。':'还没有条目。可先用「组合创作」探索方向，或按模板添加自己的作品。','empty')
  for(const x of filtered){
    const card=el('article',grid);media(card,x,false)
    const box=el('div',card,undefined,'inside'),top=el('div',box,undefined,'row')
    el('small',top,[x.technique||x.category,x.seconds?x.seconds+' 秒':'',x.state,ratingOf(x)].filter(Boolean).join(' · '))
    button(top,memory[x.id]?.star?'★ 已收藏':'☆ 收藏',()=>{const m=memory[x.id]??={};m.star=!m.star;save();render()})
    el('h3',box,x.title)
    el('p',box,x.feature||x.why)
    tags(box,x.intent)
    if(last(x))el('small',box,'最近使用　'+last(x))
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
  const brief=()=>['创作参考 · 待试验','创作方式　'+(mode.value||'自由探索'),guidance.textContent,
    ...fields.filter(f=>f.chosen.size).map(f=>f.name+'　'+[...f.chosen].join(' / ')+(f.lock.checked?'（锁定）':'')),
    ...selected.map(x=>x.category+' · '+x.title+' · '+(x.feature||x.why)+' · '+x.risk),
    '允许调整，先验证焦点、动作与转场。'].join('\n')
  button(actions,'随机探索',()=>fields.forEach(f=>{
    if(!f.lock.checked){f.chosen.clear();if(Math.random()<.42)f.chosen.add(pick(f.options));f.draw()}
  }))
  button(actions,'全部自由',()=>{
    mode.value='自由探索';mode.onchange()
    fields.forEach(f=>{f.chosen.clear();f.lock.checked=false;f.draw()})
  })
  button(actions,'导出创作简报',()=>download('brief.txt',brief()),'dark')
  const categories=new Set(selected.length?selected.map(x=>x.category):[section])
  const groups=new Map()
  if([...categories].some(c=>c!=='封面风格'))for(const pair of Object.entries(T.groups))groups.set(...pair)
  if(categories.has('封面风格')||categories.has('收藏'))groups.set('封面设计',T.coverDimensions)
  const keys=new Set([...groups.values()].flat())
  const others=selected.flatMap(x=>Object.keys(x.dimensions)).filter(k=>!keys.has(k))
  if(others.length)groups.set('补充维度',others)
  const seen=new Set()
  for(const [group,codes] of groups){
    const block=el('details',modal)
    const summary=el('summary',block,group)
    const local=[]
    for(const key of codes){
      if(seen.has(key))continue
      seen.add(key)
      const v=T.dimensions[key]
      const options=[...new Set([...v.tags,...items.flatMap(x=>x.dimensions[key]||[])])]
      const chosen=new Set(selected.flatMap(x=>x.dimensions[key]||[]))
      const row=el('div',block,undefined,'choice');row.dataset.key=key
      el('b',row,v.name)
      const controls=el('div',row),list=el('div',controls,undefined,'row')
      const add=el('input',controls);add.placeholder='自定义标签，回车添加'
      add.setAttribute('aria-label','添加'+v.name)
      const label=el('label',row,'锁定 '),lock=el('input',label);lock.type='checkbox'
      const draw=()=>{
        list.replaceChildren()
        for(const tag of options){
          const b=button(list,tag,()=>{
            if(chosen.has(tag))chosen.delete(tag);else chosen.add(tag)
            draw()
          },chosen.has(tag)?'dark':'')
          b.setAttribute('aria-pressed',String(chosen.has(tag)))
        }
        summary.textContent=group+' · '+local.reduce((n,f)=>n+f.chosen.size,0)+' 项已选'
      }
      add.onkeydown=e=>{
        if(e.key!=='Enter'||e.isComposing||!add.value.trim())return
        const tag=add.value.trim()
        if(!options.includes(tag))options.push(tag)
        chosen.add(tag);add.value='';draw()
      }
      const field={name:v.name,options,chosen,lock,draw}
      local.push(field);fields.push(field);draw()
      if(chosen.size)block.open=true
    }
    if(!local.length)block.remove()
  }
}
bar.oninput=render
render()

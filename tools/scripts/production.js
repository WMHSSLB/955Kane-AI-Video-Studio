// Small synchronous FFmpeg operations shared by local renderers.
const fs=require('fs'), path=require('path'), crypto=require('crypto')
const {execFileSync:exec}=require('child_process')
const hash=bytes=>crypto.createHash('sha256').update(bytes).digest('hex')
const ff=(...args)=>exec('ffmpeg',['-v','error','-nostdin','-n',...args])
function range(value,min,max){
  if(!Number.isFinite(value)||value<min||value>max)throw Error('参数越界 '+value)
  return value
}
// Trusted scene code only. Strict *block* declarations reject accidental overrides.
// Each call has its own lexical scope. Export only intentional window properties.
function sceneSource(...parts){
  const code='(()=>{"use strict";{\n'+parts.join('\n;\n')+'\n}})();'
  new (require('node:vm').Script)(code,{filename:'scene.js'})
  return code
}

function libraryReader(root){
  const base=fs.realpathSync(root), used=Object.create(null)
  function file(name){
    if(!name || name.split(/[\\/]/).some(s=>!s||s==='.'||s==='..') || /[:\\]/.test(name))throw Error('素材路径无效 '+name)
    const src=path.resolve(base,name)
    if(!src.startsWith(base+path.sep)||fs.realpathSync(src)!==src)throw Error('素材越界或链接 '+name)
    return src
  }
  function read(name){
    const data=fs.readFileSync(file(name)), digest=hash(data), key='library/'+name
    if(used[key] && used[key]!==digest)throw Error('制作中素材发生变化 '+name)
    used[key]=digest
    return data
  }
  let entries
  function catalog(){
    return entries??=Object.entries(JSON.parse(read('catalog.json')))
  }
  function byId(id){
    const hits=catalog().filter(([,r])=>r.id===id)
    if(hits.length!==1)throw Error('素材编号缺失或重复 '+id)
    return hits[0][0]
  }
  function sequence(name){
    const frames=catalog().map(([,r])=>r).filter(r=>name && r.sequence===name).sort((a,b)=>a.step-b.step)
    if(!frames.length || frames.some((r,i)=>r.step!==i+1 || r.steps!==frames.length))throw Error('动作帧不完整 '+name)
    return frames.map(r=>r.id)
  }
  function save(target){
    fs.writeFileSync(target,JSON.stringify(used,null,2),{flag:'wx'})
  }
  return {read,byId,sequence,save,file(name){read(name);return file(name)}}
}

// Use post-tempo, pre-mix dialogue. No music or effects in the envelope.
function speechLevels(file,frames,fps){
  const pcm=exec('ffmpeg',['-v','error','-nostdin','-i',file,'-ac','1','-ar','48000','-f','s16le','-'],
    {maxBuffer:Math.ceil(frames*96000/fps)+65536})
  return Array.from({length:frames},(_,i)=>{
    const a=Math.round(i*48000/fps), b=Math.min(pcm.length/2,Math.round((i+1)*48000/fps))
    let energy=0
    for(let j=a;j<b;j++)energy+=(pcm.readInt16LE(2*j)/32768)**2
    return Math.round(1000*Math.sqrt(energy/Math.max(1,b-a)))/1000
  })
}
function prepare(rows,fps,resolve,out){
  range(fps,1,240)
  const ids=new Set(), items=[], shots=[]
  let total=0
  for(const [i,row] of rows.entries()){
    const id=row.id??String(i+1)
    if(typeof id!=='string'||!id.trim()||ids.has(id)||!row.text)throw Error('检查镜头编号及台词')
    ids.add(id)
    const speed=range(row.speed??1,0.5,2), pause=range(row.pause??0.16,0,30)
    const src=resolve(row)
    if(!fs.statSync(src).isFile())throw Error('音频缺失')
    // Measure the processed PCM. atempo may differ from the duration estimate.
    const raw=path.join(out,i+'.speech.wav')
    ff('-i',src,'-af',speed===1?'anull':'atempo='+speed,'-ar','48000','-ac','2','-c:a','pcm_s16le',raw)
    const seconds=Number(exec('ffprobe',['-v','error','-show_entries','format=duration','-of','csv=p=0',raw]))
    range(seconds,0.001,86400)
    const start=total
    const frames=Math.ceil((seconds+pause)*fps)
    total+=frames
    const samples=Math.round(total*48000/fps)-Math.round(start*48000/fps)
    ff('-i',raw,'-af','apad,atrim=end_sample='+samples,path.join(out,i+'.wav'))
    const captions=(row.captions||[]).map(c=>({...c,at:c.at/speed}))
    if(captions.some((c,j)=>!c.text||!Number.isFinite(c.at)||c.at<=0||c.at>=seconds||
        (j && c.at<=captions[j-1].at)))throw Error('字幕时间无效 '+id)
    const shot={...row,id,start,frames,captions,speed,pause}
    if(row.lips)shot.levels=speechLevels(path.join(out,i+'.wav'),frames,fps)
    shots.push(shot)
    items.push({id,kind:'shot',track:'picture',start,end:total,links:['speech:'+id]},
      {id:'speech:'+id,kind:'speech',track:'dialogue',start,end:Math.min(total,start+Math.ceil(seconds*fps))})
  }
  if(!total||new Set(items.map(x=>x.id)).size!==items.length)throw Error('空时间轴或编号冲突')
  return {shots,items,total,fps}
}
function mix(out,music,level=0.085,duck=false,effects=null){
  range(level,0,1)
  const inputs=[]
  for(const ext of ['mp4','wav']){
    const list=path.join(out,ext+'.txt')
    inputs.push('-f','concat','-i',list)
  }
  if(effects){
    const {file,gain=1,events=[],duckVoice=true,master=1}=effects
    if(!file||!Array.isArray(events))throw Error('需要独立音效轨和事件列表')
    range(gain,0,8);range(master,0,4)
    let end=0
    const automation=events.map(event=>{
      const a=range(event.start,end,86400),b=range(event.end,a,86400)
      if(a===b)throw Error('事件时长为零')
      end=b
      return 'if(gte(t,'+a+')*lt(t,'+b+'),'+range(event.gain,0,8)+',1)'
    })
    const fx=[gain,...automation].join('*')
    const graph=[
      '[1:a]aresample=48000,asplit=3[voice][mk][fk]',
      '[2:a]aresample=48000,volume='+level+'[bed]',
      "[3:a]aresample=48000,asetnsamples=n=240:p=0,volume='"+fx+"':eval=frame[fx]",
      duck?'[bed][mk]sidechaincompress=threshold=0.03:ratio=4:attack=15:release=280[m]':'[mk]anullsink;[bed]anull[m]',
      duckVoice?'[fx][fk]sidechaincompress=threshold=0.055:ratio=3:attack=5:release=120[s]':'[fk]anullsink;[fx]anull[s]',
      '[voice][m][s]amix=inputs=3:duration=first:normalize=0:dropout_transition=0,volume='+master+
        ',alimiter=limit=0.84:level=false:latency=true[a]'
    ].join(';')
    ff(...inputs,'-stream_loop','-1','-i',music,'-i',file,'-filter_complex',graph,
      '-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',path.join(out,'film.mp4'))
    return
  }
  let graph='[2:a]volume='+level+'[bed];'
  graph+=duck?'[1:a]asplit[voice][key];[bed][key]sidechaincompress=threshold=0.03:ratio=4:attack=15:release=280[m];[voice][m]':'[1:a][bed]'
  graph+='amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.88:level=false:latency=true[a]'
  ff(...inputs,'-stream_loop','-1','-i',music,'-filter_complex',graph,'-map','0:v','-map','[a]',
    '-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',path.join(out,'film.mp4'))
}
// Pass all visual inputs, including renderer version and absolute start for global animations.
async function renderShot(file,inputs,previous,render){
  const key=hash(JSON.stringify(inputs))
  if(previous && fs.existsSync(previous+'.json') && fs.existsSync(previous)){
    const prior=JSON.parse(fs.readFileSync(previous+'.json','utf8'))
    if(prior.key===key && prior.sha256===hash(fs.readFileSync(previous))){
      fs.copyFileSync(previous,file,fs.constants.COPYFILE_EXCL)
      fs.copyFileSync(previous+'.json',file+'.json',fs.constants.COPYFILE_EXCL)
      return 'reused'
    }
  }
  await render()
  const sha256=hash(fs.readFileSync(file))
  fs.writeFileSync(file+'.json',JSON.stringify({key,sha256}),{flag:'wx'})
  return 'rendered'
}
module.exports={sceneSource,libraryReader,prepare,mix,renderShot,hash}

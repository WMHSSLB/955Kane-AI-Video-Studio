// Synthetic media only. Run from the workspace root with Node and local Chromium.
const assert=require('node:assert/strict')
const fs=require('fs'),path=require('path')
const {execFileSync:exec}=require('child_process')
const {libraryReader,sceneSource,prepare,renderShot,mix}=require('./production.js')
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core')
const covers=require('./covers.js')
const dir=fs.mkdtempSync(path.resolve('runtime','production-'))
process.env.TEMP=process.env.TMP=dir
const file=s=>path.join(dir,s)
const ff=(...args)=>exec('ffmpeg',['-loglevel','error','-n',...args])
async function run(){
  ff('-f','lavfi','-i','sine=frequency=400:duration=1',file('tone.wav'))
  assert.throws(()=>sceneSource('function rain(){}','function rain(){}'),SyntaxError)
  const isolated=sceneSource('function rain(){return 1}')+sceneSource('function rain(){return 2}')
  require('node:vm').runInNewContext(isolated)
  fs.writeFileSync(file('catalog.json'),JSON.stringify({
    'tone.wav':{id:'tone',sequence:'steps',step:1,steps:1},
    'lost.png':{id:'lost',sequence:'bad',step:1,steps:2}
  }))
  const lib=libraryReader(dir)
  assert.deepEqual(lib.sequence('steps'),['tone'])
  assert.throws(()=>lib.sequence('bad'))
  assert.throws(()=>lib.byId('missing'))
  assert.throws(()=>lib.file('../catalog.json'))
  assert.equal(lib.file(lib.byId('tone')),file('tone.wav'))
  lib.save(file('used.json'))
  assert.deepEqual(Object.keys(JSON.parse(fs.readFileSync(file('used.json')))),['library/catalog.json','library/tone.wav'])
  const shot={id:'cue',lips:true,speed:1.25,pause:.2,text:'A',captions:[{at:.5,text:'B'}]}
  const plan=prepare([shot],30,()=>file('tone.wav'),dir)
  assert.equal(plan.shots[0].captions[0].at,.4)
  assert.ok(Math.abs(plan.total-30)<=1)
  assert.equal(plan.shots[0].levels.length,plan.total)
  assert.ok(plan.shots[0].levels[3]>.03)
  assert.equal(plan.shots[0].levels.at(-1),0)
  assert.throws(()=>prepare([{...shot,speed:0}],30,()=>'',dir))
  fs.writeFileSync(file('timeline.json'),JSON.stringify(plan))
  exec('python',['-I','-B','-X','utf8',path.join(__dirname,'timeline.py'),'check',file('timeline.json')])
  const make=()=>ff('-f','lavfi','-i','color=c=blue:s=160x90:r=30','-frames:v',String(plan.total),file('0.mp4'))
  assert.equal(await renderShot(file('0.mp4'),plan,null,make),'rendered')
  assert.equal(await renderShot(file('copy.mp4'),plan,file('0.mp4'),assert.fail),'reused')
  fs.appendFileSync(file('copy.mp4'),'x')
  assert.equal(await renderShot(file('next.mp4'),plan,file('copy.mp4'),()=>fs.copyFileSync(file('0.mp4'),file('next.mp4'))),'rendered')
  for(const ext of ['mp4','wav'])fs.writeFileSync(file(ext+'.txt'),"file '0."+ext+"'\n")
  mix(dir,file('tone.wav'),.1,true)
  const probe=f=>JSON.parse(exec('ffprobe',['-v','error','-show_streams','-of','json',f])).streams
  const streams=probe(file('film.mp4'))
  assert.equal(streams.length,2)
  assert.ok(Math.abs(+streams[0].duration- +streams[1].duration)<.04)
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined})
  try{
    const page=await browser.newPage()
    await page.addScriptTag({path:path.join(__dirname,'visual.js')})
    const result=await page.evaluate(()=>{
      const ctx=document.createElement('canvas').getContext('2d')
      const {label,chapters,hold,pose,camera}=StudioVisual
      const m=label(ctx,{text:'中 Ag',keyword:'Ag'},150,50,280,60,{background:'#222'})
      chapters(ctx,['A','B'],1,.5,{x:0,y:0,width:300})
      const keys=[{at:0,x:0,y:0},{at:1,x:100,y:40}]
      const hand=pose(keys,.5)
      let point
      hold(ctx,hand,{x:10,y:5},g=>{point=g.getTransform().transformPoint({x:10,y:5})})
      camera(ctx,keys,.5,0,0)
      return [(m.top+m.bottom)/2,point.x,point.y,ctx.getTransform().e]
    })
    assert.deepEqual(result,[50,50,20,-50])
    const checks=await page.evaluate(()=>{
      const {travel,speech,carton,cueAt}=StudioVisual
      const keys=[{at:0,x:0,y:0},{at:1,x:180,y:0,listen:.1},{at:2,x:180,y:0,jump:50},{at:3,x:0,y:0}]
      const a=travel(keys,.5), b=travel(keys,1.5), c=travel(keys,2.5)
      const talk=speech([1,0],1,30,{blinks:[0]})
      const ctx=document.createElement('canvas').getContext('2d')
      let draws=0
      for(const open of [0,.5,1])carton(ctx,{x:100,y:120,width:75,open},()=>draws++)
      return [a.step,b.moving,b.angle,c.face,c.lift,talk.energy,talk.blink,
        cueAt([{at:0,id:'think'},{at:1,id:'speak'}],1).id,draws,ctx.getTransform().e]
    })
    assert.deepEqual(checks,[4,false,.1,-1,50,0,true,'speak',2,0])
  }finally{await browser.close()}
  ff('-i',file('0.mp4'),'-frames:v','1',file('art.png'))
  fs.writeFileSync(file('layout.json'),JSON.stringify({image:'art.png',lines:['One','Two']}))
  await covers(file('layout.json'),file('covers'))
  for(const name of ['4x3','3x4','9x16','16x9']){
    const [w,h]=name.split('x').map(Number)
    const [s]=probe(file('covers/'+name+'.png'))
    assert.equal(s.width*h,s.height*w)
  }
  fs.writeFileSync(file('comic.json'),JSON.stringify({image:'art.png',backdrop:'art.png',style:'comic',lines:['One','Two']}))
  await covers(file('comic.json'),file('comic'))
  assert.notDeepEqual(fs.readFileSync(file('covers/3x4.png')),fs.readFileSync(file('comic/3x4.png')))
  const post={title:'Which value changed?',description:'Compare the records.',topics:['#cache']}
  const layout={style:'poster',lines:['Cache invalidation','Is the price current?'],badge:'Example',
    keyword:'price',format:'jpg',preview:true,post,layouts:{'9x16':{rays:false,lines:['Cache','Is it current?']}}}
  const spec=o=>{fs.writeFileSync(file('poster.json'),JSON.stringify({...layout,...o}));return file('poster.json')}
  await covers(spec({}),file('poster'))
  assert.equal(fs.readFileSync(file('poster/post.txt'),'utf8'),[post.title,post.description,post.topics[0]].join('\n\n')+'\n')
  assert.equal(probe(file('poster/preview.png'))[0].width,1040)
  for(const name of ['4x3','3x4','9x16','16x9']){
    const [w,h]=name.split('x').map(Number)
    const [s]=probe(file('poster/'+name+'.jpg'))
    assert.equal(s.width*h,s.height*w)
    assert.equal(s.codec_name,'mjpeg')
  }
  await assert.rejects(covers(spec({post:{...post,maxTitle:5}}),file('badTitle')),/标题超长/)
  await assert.rejects(covers(spec({image:'art.png',scale:4}),file('overflow')),/越界/)
  await covers(spec({image:'art.png',post:null}),file('artwork'))
  console.log('制作组件与四画幅测试通过')
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>fs.rmSync(dir,{recursive:true,force:true}))

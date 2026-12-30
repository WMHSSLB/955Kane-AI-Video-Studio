// Synthetic media only. Run from the workspace root with Node and local Chromium.
const assert=require('node:assert/strict')
const fs=require('fs'),path=require('path')
const {execFileSync:exec}=require('child_process')
const {prepare,renderShot,mix}=require('./production.js')
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core')
const covers=require('./covers.js')
const dir=fs.mkdtempSync(path.resolve('runtime','production-'))
process.env.TEMP=process.env.TMP=dir
const file=s=>path.join(dir,s)
const ff=(...args)=>exec('ffmpeg',['-loglevel','error','-n',...args])
async function run(){
  ff('-f','lavfi','-i','sine=frequency=400:duration=1',file('tone.wav'))
  const shot={id:'cue',speed:1.25,pause:.2,text:'A',captions:[{at:.5,text:'B'}]}
  const plan=prepare([shot],30,()=>file('tone.wav'),dir)
  assert.equal(plan.shots[0].captions[0].at,.4)
  assert.ok(Math.abs(plan.total-30)<=1)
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
  }finally{await browser.close()}
  ff('-i',file('0.mp4'),'-frames:v','1',file('art.png'))
  fs.writeFileSync(file('layout.json'),JSON.stringify({image:'art.png',lines:['One','Two']}))
  await covers(file('layout.json'),file('covers'))
  for(const name of ['4x3','3x4','9x16','16x9']){
    const [w,h]=name.split('x').map(Number)
    const [s]=probe(file('covers/'+name+'.png'))
    assert.equal(s.width*h,s.height*w)
  }
  console.log('制作组件与四画幅测试通过')
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>fs.rmSync(dir,{recursive:true,force:true}))

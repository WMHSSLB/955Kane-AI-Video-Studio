// Local fixtures. Three.js is optional.
const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path')
const {pathToFileURL}=require('node:url')
const {execFileSync:run}=require('node:child_process')
const {mix}=require('./production.js')
require('./visual.js')
const V=globalThis.StudioVisual
const events=[]
const ctx={save(){},restore(){},rotate(){},scale(){},translate(x,y){events.push([x,y])},
  fillText(){},measureText(){return {actualBoundingBoxAscent:10,actualBoundingBoxDescent:3,width:22}}}
for(const x of [23,42]){
  V.plant(ctx,{x:20,y:90},{x,y:52},()=>{})
  assert.deepEqual(events.slice(-2),[[20,90],[-x,-52]])
}
assert.throws(()=>V.plant(ctx,{x:0,y:0},{x:NaN,y:4},()=>{}))
const colors=V.packaging({cover:{accent:'gold'},subtitle:{accent:'cyan'},progress:{fill:'blue'}})
let cue
V.label(ctx,{id:1,text:'blue sky',keyword:'sky'},0,0,250,80,{...colors.subtitle,record:x=>cue=x})
assert.deepEqual(cue,{id:1,text:'blue sky',keyword:'sky',accent:'cyan'})
assert.equal(colors.cover.accent,'gold')
assert.equal(colors.progress.fill,'blue')
async function main(){
  if(process.env.THREE_ROOT){
    const T=await import(pathToFileURL(path.resolve(process.env.THREE_ROOT,'build/three.module.js')))
    const a=require('./desk3d.js')(T)
    const p=a.dispenser()
    p.seek(.6,.8)
    assert(Math.abs(p.sheet.position.y-p.sheet.scale.y-1.4)<1e-6)
    assert(p.dial.rotation.z<0)
    p.seek(0,.5);assert(!p.sheet.visible)
    const c=a.counter(10,3);c.set(4)
    assert.equal(c.tiles.filter(v=>v.root.visible).length,4)
    assert.throws(()=>c.set(11))
    const objects=Array.from({length:6},()=>new T.Group())
    const grid=a.counter(3,2,i=>a.flip(objects[2*i],objects[2*i+1]))
    const cell=grid.tiles[2]
    assert.equal(cell.root.position.z,1.12)
    assert.throws(()=>a.flip(objects[0],objects[1]))
    for(const t of [1,.75,0,.5,0,1]){
      cell.seek(t)
      assert.equal(objects[4].parent.visible,t<.5)
      assert.equal(objects[5].parent.visible,t>=.5)
      assert.equal(objects[0].parent.visible,true)
    }
    assert.throws(()=>cell.seek(NaN))
    grid.set(2);assert(!cell.root.visible)
    const line=a.cable([[0,0,0],[1,1,0]])
    line.connect(false);assert(!line.root.visible)
    line.connect(true);line.seek(.5);assert(line.pulse.visible)
    a.dispose()
  }else console.log('THREE_ROOT not set, skipping optional 3D fixtures')
  const tmp=fs.mkdtempSync(path.resolve('runtime','signal-'))
  const file=n=>path.join(tmp,n)
  const ff=(...args)=>run('ffmpeg',['-v','error','-nostdin','-n',...args],{cwd:tmp})
  try{
    ff('-f','lavfi','-i','color=blue:s=160x120:d=2','-c:v','libx264','v.mp4')
    for(const [name,hz] of [['speech',400],['bed',300],['action',1200]]){
      ff('-f','lavfi','-i','sine=frequency='+hz+':duration=2:sample_rate=48000',name+'.wav')
    }
    const amplitude=(dir,offset,hz)=>{
      const buf=ff('-ss',offset,'-i',path.join(dir,'film.mp4'),'-vn','-t','0.25','-ar','48000','-f','f32le','-')
      let re=0,im=0
      for(let i=0;i<buf.length/4;i++){
        const t=i*hz*2*Math.PI/48000
        re+=Math.cos(t)*buf.readFloatLE(i*4);im+=Math.sin(t)*buf.readFloatLE(i*4)
      }
      return Math.hypot(re,im)
    }
    const scores=[]
    for(const duckVoice of [false,true]){
      const dir=file(duckVoice?'duck':'dry')
      fs.mkdirSync(dir)
      for(const [ext,src] of [['mp4','v.mp4'],['wav','speech.wav']]){
        fs.copyFileSync(file(src),path.join(dir,src))
        fs.writeFileSync(path.join(dir,ext+'.txt'),"file '"+src+"'\n")
      }
      const config={file:file('action.wav'),duckVoice,events:[{start:1,end:2,gain:1.6}]}
      assert.throws(()=>mix(dir,file('bed.wav'),.15,true,{...config,events:[{start:1,end:.2,gain:1}]}))
      mix(dir,file('bed.wav'),.15,true,config)
      const fx=amplitude(dir,'0.5',1200)
      assert(amplitude(dir,'1.4',1200)>fx*1.4)
      scores.push([fx,amplitude(dir,'0.5',400)])
    }
    assert(scores[1][0]<scores[0][0]*.91)
    assert(Math.abs(scores[1][1]/scores[0][1]-1)<.04)
  }finally{fs.rmSync(tmp,{recursive:true,force:true})}
  console.log('anchor, caption, palette and three-track checks passed')
}
main().catch(e=>{console.error(e);process.exitCode=1})

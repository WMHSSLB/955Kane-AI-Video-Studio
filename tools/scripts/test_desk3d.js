const assert=require('node:assert/strict')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
function threeRoot(){
 if(process.env.THREE_ROOT)return path.resolve(process.env.THREE_ROOT)
 try{return path.dirname(path.dirname(require.resolve('three')))}
 catch(error){throw Error('三维测试需要安装 three 或设置 THREE_ROOT 指向 three 包目录')}
}
const root=threeRoot()
async function main(){
 const T=await import(pathToFileURL(path.join(root,'build/three.module.js')))
 const {RoundedBoxGeometry}=await import(pathToFileURL(path.join(root,'examples/jsm/geometries/RoundedBoxGeometry.js')))
 const api=require('./desk3d.js')(T,RoundedBoxGeometry)
 const display=new T.MeshBasicMaterial()
 let released=false
 display.addEventListener('dispose',()=>{released=true})
 const a=api.terminal({display}), b=api.terminal()
 b.root.position.set(7,0,0)
 const pts=[a.root.localToWorld(a.port.clone()).toArray(),[2,1,-4],b.root.localToWorld(b.port.clone()).toArray()]
 const line=api.cable(pts)
 for(const reverse of [true,false])for(const t of [0,.1,.5,.85,1]){
   line.seek(t,reverse)
   const point=line.pulse.position.clone()
   line.seek(1-t,!reverse)
   assert(point.distanceTo(line.pulse.position)<1e-6)
   if(t===0||t===1)assert(point.distanceTo(new T.Vector3(...pts[reverse?2-t*2:t*2]))<1e-6)
 }
 line.seek(1.1);assert(!line.pulse.visible)
 assert.throws(()=>api.cable([pts[0],pts[0]]))
 const key=api.key();key.press(1);assert(key.cap.position.y<.3)
 key.press(0);assert.equal(key.cap.position.y,.42)
 const cam=new T.PerspectiveCamera(),target=new T.Vector3(3,2,1)
 api.lens(cam,target,.6,.4,17);assert(Math.abs(cam.position.distanceTo(target)-17)<1e-6)
 api.dispose();assert(!released);display.dispose()
 console.log('三维终端、按键、相机、双向传输、资源释放通过')
}
main().catch(e=>{console.error(e);process.exitCode=1})

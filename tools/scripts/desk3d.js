// Three.js dependency injection. Units are local to the supplied group, Y up, +Z front.
function createDesk3D(T, RoundedBoxGeometry) {
  const own = new Set()
  const keep = resource => { own.add(resource); return resource }
  function part(parent, geometry, color, x, y, z) {
    const material = color?.isMaterial ? color :
      keep(new T.MeshStandardMaterial({color,roughness:.46,metalness:.06}))
    const mesh = new T.Mesh(keep(geometry), material)
    mesh.castShadow = mesh.receiveShadow = !material.isMeshBasicMaterial
    mesh.position.set(x,y,z)
    parent.add(mesh)
    return mesh
  }
  function block(parent, pos, size, color, r=.065) {
    const geo = RoundedBoxGeometry && r ? new RoundedBoxGeometry(...size,2,r) : new T.BoxGeometry(...size)
    return part(parent,geo,color,...pos)
  }
  function terminal({body=0x17b791, bezel=0x18273d, display=0x071527}={}) {
    const root=new T.Group()
    block(root,[0,.34,0],[3.87,.65,1.87],bezel,.24)
    block(root,[0,2.105,0],[4.88,3.24,1.98],body,.34)
    block(root,[0,2.108,.945],[4.48,2.85,.24],bezel,.19)
    const screen=part(root,new T.PlaneGeometry(4.18,2.48),display,0,2.15,1.074)
    for(let j=0;j<7;j++)block(root,[2.44,2.72,-.52+.163*j],[.02,.65,.075],bezel,.01)
    return {root,screen,port:new T.Vector3(0,1.3,-.99)}
  }
  function cable(points, color=0x4984ed, radius=.08) {
    if(points.length<2 || !(radius>0) || points.some((p,i)=>
      !Array.isArray(p)||p.length!==3||!p.every(Number.isFinite)||
      (i&&p.every((x,k)=>x===points[i-1][k]))))throw Error('需要不同的相邻三维坐标与正半径')
    const root=new T.Group()
    const curve=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)))
    part(root,new T.TubeGeometry(curve,64,radius,10,false),color,0,0,0)
    const pulse=part(root,new T.SphereGeometry(radius*1.9,16,12),0xffdf66,...points[0])
    function seek(t,reverse=false) {
      if(!Number.isFinite(t)) throw Error('无效进度')
      pulse.visible=t>=0 && t<=1
      if(pulse.visible)curve.getPointAt(reverse?1-t:t,pulse.position)
    }
    return {root,pulse,seek,connect(enabled){
      root.visible=!!enabled
      if(!enabled)pulse.visible=false
    }}
  }
  function key(color=0xffbe35) {
    const root=new T.Group()
    block(root,[0,.1,0],[1,.2,1],0x18273d)
    const cap=block(root,[0,.42,0],[.94,.48,.94],color,.12)
    return {root,cap,press(t){cap.position.y=.42-.16*Math.min(1,Math.max(0,t))}}
  }
  function lens(camera,target,yaw,pitch,distance) {
    const arm=distance*Math.cos(pitch)
    camera.position.set(Math.sin(yaw)*arm,Math.sin(pitch)*distance,Math.cos(yaw)*arm).add(target)
    camera.lookAt(target)
  }
  // Positive Y is up. Keep the lower edge of the sheet in the slot.
  function dispenser({body=0x295770,paper=0xfffbe9}={}){
    const root=new T.Group()
    block(root,[0,.7,0],[3,1.4,1.4],body,.16)
    block(root,[0,1.4,.1],[2.2,.05,.18],0x111722)
    const sheet=part(root,new T.PlaneGeometry(1.96,2),paper,0,1.4,.1)
    const dial=new T.Group()
    root.add(dial)
    dial.position.set(0,.68,.74)
    const wheel=part(dial,new T.CylinderGeometry(.38,.38,.22,32),0xffc548,0,0,0)
    wheel.rotation.x=Math.PI/2
    block(dial,[0,.21,.12],[.05,.24,.05],0x111722)
    function seek(feed,turn){
      if(![feed,turn].every(Number.isFinite))throw Error('无效出纸或旋钮进度')
      const q=Math.max(0,Math.min(1,feed))
      sheet.visible=q>0
      sheet.scale.y=q
      sheet.position.y=1.4+q
      dial.rotation.z=(.5-Math.max(0,Math.min(1,turn)))*Math.PI*1.5
    }
    seek(0,.5)
    return {root,sheet,dial,seek}
  }
  // Each face keeps its own transform. The caller owns its materials and geometry.
  function flip(front,back){
    if(!front?.isObject3D||!back?.isObject3D||front===back||front.parent||back.parent)
      throw Error('翻面需要两个独立且未挂载的对象')
    const root=new T.Group(),pivot=new T.Group()
    const a=new T.Group(),b=new T.Group()
    root.add(pivot);pivot.add(a,b);a.add(front);b.add(back);b.rotation.y=Math.PI
    function seek(t){
      if(!Number.isFinite(t)||t<0||t>1)throw Error('检查翻面进度')
      pivot.rotation.y=t*Math.PI
      a.visible=t<.5;b.visible=!a.visible
    }
    seek(0)
    return {root,seek}
  }
  function counter(count,columns=8,makeCell=()=>key()){
    if(!Number.isInteger(count)||count<1||count>500||!Number.isInteger(columns)||columns<1)
      throw Error('检查数量与列数')
    const root=new T.Group()
    const tiles=Array.from({length:count},(_,i)=>{
      const cell=makeCell(i)
      if(!cell?.root?.isObject3D||cell.root.parent)throw Error("计数格需要独立根对象")
      cell.root.position.set((i%columns)*1.12,0,Math.floor(i/columns)*1.12)
      root.add(cell.root)
      return cell
    })
    function set(value){
      if(!Number.isInteger(value)||value<0||value>count)throw Error('数量越界')
      tiles.forEach((cell,i)=>{cell.root.visible=i<value})
    }
    return {root,tiles,set}
  }
  return {block,terminal,cable,key,lens,dispenser,counter,flip,dispose(){for(const r of own)r.dispose();own.clear()}}
}
if(typeof module!=='undefined')module.exports=createDesk3D
else globalThis.createDesk3D=createDesk3D

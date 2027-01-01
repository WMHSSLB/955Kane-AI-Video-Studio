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
    return {root,pulse,seek}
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
  return {block,terminal,cable,key,lens,dispose(){for(const r of own)r.dispose();own.clear()}}
}
if(typeof module!=='undefined')module.exports=createDesk3D
else globalThis.createDesk3D=createDesk3D

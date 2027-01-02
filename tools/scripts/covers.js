// Local artwork with separate text and subject zones in each orientation.
const fs=require('fs'),path=require('path')
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core')
async function covers(config,out){
  const spec=JSON.parse(fs.readFileSync(config,'utf8').replace(/^\uFEFF/,''))
  const {libraryReader}=require('./production.js')
  const lib=libraryReader(path.resolve(__dirname,'../../library'))
  const used=new Set()
  function art(name){
    if(name.startsWith('@')){
      used.add(name)
      return lib.file(lib.byId(name.slice(1)))
    }
    return path.resolve(path.dirname(config),name)
  }
  function urlFor(name){
    const src=art(name)
    const type=path.extname(src).slice(1).toLowerCase()
    if(!['png','jpg','jpeg','webp'].includes(type))throw Error('请提供本地图片')
    const mime='image/'+(type==='jpg'?'jpeg':type)
    const prefix = 'data:' + mime + ';base64,'
    return prefix + fs.readFileSync(src).toString('base64')
  }
  const url=urlFor(spec.image)
  const back=spec.backdrop && urlFor(spec.backdrop)
  fs.mkdirSync(out)
  if(used.size)lib.save(path.join(out,"dependencies.json"))
  process.env.TEMP=process.env.TMP=path.resolve(out)
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined})
  try{
    const page=await browser.newPage()
    await page.addScriptTag({path:path.join(__dirname,'visual.js')})
    for(const [name,width,height] of [['4x3',1440,1080],['3x4',1080,1440],['16x9',1920,1080],['9x16',1080,1920]]){
      const result=await page.evaluate(async ({spec,url,back,width:w,height:h,name})=>{
        const image=new Image()
        image.src=url
        await image.decode()
        const canvas=document.createElement('canvas')
        canvas.width=w;canvas.height=h
        const ctx=canvas.getContext('2d'), vertical=w<h
        const opts={...spec,...StudioVisual.packaging(spec.packaging).cover,...spec.layouts?.[name]}
        const lines=opts.lines
        if(!Array.isArray(lines)||lines.length<1||lines.length>3)throw Error('标题需要一至三行')
        const gradient=ctx.createLinearGradient(0,0,w,h)
        gradient.addColorStop(0,opts.background||'#10172c')
        gradient.addColorStop(1,opts.end||'#35467b')
        ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h)
        const accent=opts.accent||'#ffd451'
        const comic=opts.style==='comic'
        const [tx,ty]=opts.titleCenter??[vertical ? .5:.29,vertical ? .23:.5]
        const cx=w*tx,cy=h*ty
        const span=vertical?w*.87:w*.48, line=vertical?h*.09:h*.15
        const fit=(opts.scale??1)*Math.min((vertical?w*.9:w*.42)/image.width,(vertical?h*.51:h*.86)/image.height)
        const [ix,iy]=opts.center??[vertical ? .5:.76,vertical ? .67:.5]
        const x=w*ix,y=h*iy
        if(back){
          const scene=new Image()
          scene.src=back
          await scene.decode()
          const zoom=Math.max(w/scene.width,h/scene.height)
          ctx.save()
          ctx.globalAlpha=opts.opacity??.45
          ctx.drawImage(scene,(w-scene.width*zoom)/2,(h-scene.height*zoom)/2,scene.width*zoom,scene.height*zoom)
          ctx.restore()
        }
        if(comic){
          ctx.save()
          ctx.translate(x,y)
          ctx.fillStyle=accent
          ctx.globalAlpha=.18
          for(let i=0;i<34;i++){
            ctx.rotate(Math.PI/17)
            ctx.beginPath()
            ctx.moveTo(0,0)
            ctx.lineTo(w+h,0)
            ctx.lineTo(w+h,(w+h)*.06)
            ctx.fill()
          }
          ctx.restore()
          ctx.shadowColor='#080920'
          ctx.shadowBlur=24
        }else{
          ctx.fillStyle=accent
          ctx.beginPath();ctx.arc(x,y,Math.min(fit*image.width,fit*image.height)*.47,0,2*Math.PI);ctx.fill()
        }
        ctx.drawImage(image,x-image.width*fit/2,y-image.height*fit/2,image.width*fit,image.height*fit)
        ctx.shadowBlur=0
        ctx.save()
        ctx.translate(cx,cy)
        ctx.rotate(opts.angle??(comic?-.065:0))
        lines.forEach((text,i)=>{
          const plaque=comic && lines.length>1 && i===lines.length-1
          StudioVisual.label(ctx,{text,keyword:opts.keyword},0,(i-(lines.length-1)/2)*line,span,line,{
            font:opts.font,size:Math.floor(line*(plaque ? .66:.9)),min:42,accent,weight:900,
            outline:comic&&!plaque?(opts.ink||'#091532'):null,
            background:plaque?(opts.ink||'#091532'):null,pad:comic?28:12})
        })
        ctx.restore()
        return canvas.toDataURL().split(',')[1]
      },{spec,url,back,width,height,name})
      fs.writeFileSync(path.join(out,name+'.png'),Buffer.from(result,'base64'),{flag:'wx'})
    }
  }finally{await browser.close()}
}
module.exports=covers
if(require.main===module)covers(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1})

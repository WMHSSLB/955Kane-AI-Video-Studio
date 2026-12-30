// Local artwork with separate text and subject zones in each orientation.
const fs=require('fs'),path=require('path')
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core')
async function covers(config,out){
  const spec=JSON.parse(fs.readFileSync(config,'utf8').replace(/^\uFEFF/,''))
  const src=path.resolve(path.dirname(config),spec.image)
  const type=path.extname(src).slice(1).toLowerCase()
  if(!['png','jpg','jpeg','webp'].includes(type))throw Error('请提供本地图片')
  const mime='image/'+(type==='jpg'?'jpeg':type)
  const prefix = 'data:' + mime + ';base64,'
  const url = prefix + fs.readFileSync(src).toString('base64')
  fs.mkdirSync(out)
  process.env.TEMP=process.env.TMP=path.resolve(out)
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined})
  try{
    const page=await browser.newPage()
    await page.addScriptTag({path:path.join(__dirname,'visual.js')})
    for(const [name,width,height] of [['4x3',1440,1080],['3x4',1080,1440],['16x9',1920,1080],['9x16',1080,1920]]){
      const result=await page.evaluate(async ({spec,url,width:w,height:h,name})=>{
        const image=new Image()
        image.src=url
        await image.decode()
        const canvas=document.createElement('canvas')
        canvas.width=w;canvas.height=h
        const ctx=canvas.getContext('2d'), vertical=w<h
        const opts={...spec,...spec.layouts?.[name]}
        const lines=opts.lines
        if(!Array.isArray(lines)||lines.length<1||lines.length>3)throw Error('标题需要一至三行')
        const gradient=ctx.createLinearGradient(0,0,w,h)
        gradient.addColorStop(0,opts.background||'#10172c')
        gradient.addColorStop(1,opts.end||'#35467b')
        ctx.fillStyle=gradient;ctx.fillRect(0,0,w,h)
        const accent=opts.accent||'#ffd451'
        const cx=vertical?w/2:w*.29, cy=vertical?h*.23:h*.5
        const span=vertical?w*.87:w*.48, line=vertical?h*.09:h*.15
        const fit=Math.min((vertical?w*.9:w*.42)/image.width,(vertical?h*.51:h*.86)/image.height)
        const x=vertical?w*.5:w*.76,y=vertical?h*.67:h*.5
        ctx.fillStyle=accent
        ctx.beginPath();ctx.arc(x,y,Math.min(fit*image.width,fit*image.height)*.47,0,2*Math.PI);ctx.fill()
        ctx.drawImage(image,x-image.width*fit/2,y-image.height*fit/2,image.width*fit,image.height*fit)
        lines.forEach((text,i)=>StudioVisual.label(ctx,{text,keyword:opts.keyword},cx,
          cy+(i-(lines.length-1)/2)*line,span,line,{font:opts.font,size:Math.floor(line*.9),min:42,accent,weight:900}))
        return canvas.toDataURL().split(',')[1]
      },{spec,url,width,height,name})
      fs.writeFileSync(path.join(out,name+'.png'),Buffer.from(result,'base64'),{flag:'wx'})
    }
  }finally{await browser.close()}
}
module.exports=covers
if(require.main===module)covers(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1})

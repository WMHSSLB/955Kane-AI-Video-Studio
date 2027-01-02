// Local artwork with separate text and subject zones in each orientation.
const fs=require('fs'),path=require('path')
const {chromium}=require(process.env.PLAYWRIGHT_MODULE||'playwright-core')
// Shared lettering and contact sheet for both artwork and text-only layouts.
function poster(ctx,opts,w,h,hasImage){
  const vertical=h>w, ink=opts.ink||'#091532', color=opts.color||'#fff'
  const accent=opts.accent||'#ffdf16', badge=opts.badge
  const [cx,cy]=opts.titleCenter??(hasImage?(vertical?[.5,.24]:[.27,.5]):[.5,.5])
  const span=w*(opts.titleWidth??(vertical||!hasImage ? .81:.43))
  const angle=opts.angle??-.05, lines=opts.lines
  const height=Math.min(h*(vertical&&hasImage ? .34:.72),span*.94)
  if(![cx,cy,span,angle,height].every(Number.isFinite)||height<=0)throw Error('标题尺寸无效')
  const unit=height/((badge ? .31:0)+1+.49*(lines.length-1))
  const width=Math.abs(span*Math.cos(angle))+Math.abs(height*Math.sin(angle))
  const boxH=Math.abs(span*Math.sin(angle))+Math.abs(height*Math.cos(angle))
  if(cx*w<width/2||cx*w+width/2>w||cy*h<boxH/2||cy*h+boxH/2>h)throw Error('标题区域超出画面')
  ctx.save()
  ctx.translate(cx*w,cy*h);ctx.rotate(angle)
  const style={font:opts.font,weight:900,color,accent,min:28,pad:18,radius:5}
  let y=-height/2
  if(badge){
    const bh=unit*.26
    StudioVisual.label(ctx,{text:badge},0,y+bh/2,span*.94,bh,
      {...style,size:Math.floor(bh*.75),min:18,background:opts.badgeColor||'#70ffe9',color:ink})
    y+=unit*.31
  }
  // Measure once at the available width, then reuse the fitted size for every stroke.
  const headline={text:lines[0]}
  const title={...style,size:Math.floor(unit*.88),pad:Math.ceil(unit*.085),color:accent}
  const paint=(dy,sw,tone,fill)=>StudioVisual.label(ctx,headline,0,y+unit*.47+dy,span,unit*.91,
    {...title,outline:tone,stroke:sw,color:fill})
  const px=paint(0,1,color,color).size
  title.size=px
  paint(px*.052,px*.143,color,ink)
  paint(0,px*.143,color,ink)
  paint(px*.052,px*.102,ink,ink)
  paint(0,px*.088,ink,accent)
  y+=unit
  for(const text of lines.slice(1)){
    StudioVisual.label(ctx,{text,keyword:opts.keyword},0,y+unit*.245,span,unit*.434,
      {...style,size:Math.floor(unit*.345),background:ink})
    y+=unit*.49
  }
  ctx.restore()
}

async function thumbnails(images){
  const sheet=document.createElement('canvas')
  sheet.width=1040;sheet.height=460
  const g=sheet.getContext('2d')
  g.fillStyle='#111827';g.fillRect(0,0,sheet.width,sheet.height)
  g.imageSmoothingQuality='high'
  for(const [n,data] of images.entries()){
    const img=new Image()
    img.src=data;await img.decode()
    const s=Math.min(244/img.width,434/img.height)
    g.drawImage(img,130+n*260-img.width*s/2,(460-img.height*s)/2,img.width*s,img.height*s)
  }
  return sheet.toDataURL().split(',')[1]
}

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
  const url=spec.image?urlFor(spec.image):null
  const format=spec.format??'png'
  if(!['jpg','png'].includes(format))throw Error('format 只支持 jpg 或 png')
  const printed=[]
  if(spec.post){
    const {title,description,topics}=spec.post
    if(![title,description].every(v=>typeof v==='string'&&v.trim())||/[\r\n]/.test(title)
      ||!Array.isArray(topics)||!topics.length||!topics.every(s=>typeof s==='string'&&/^#[^#\s]+$/u.test(s)))
      throw Error('需单行标题、简介及带 # 的话题数组')
    if(spec.post.maxTitle!=null&&(!Number.isInteger(spec.post.maxTitle)||[...title].length>spec.post.maxTitle))
      throw Error('发布标题超长')
  }
  const back=spec.backdrop && urlFor(spec.backdrop)
  fs.mkdirSync(out)
  if(used.size)lib.save(path.join(out,"dependencies.json"))
  process.env.TEMP=process.env.TMP=path.resolve(out)
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN||undefined})
  try{
    const page=await browser.newPage()
    await page.addScriptTag({path:path.join(__dirname,'visual.js')})
    await page.addScriptTag({content:'window.coverPoster='+poster.toString()})
    for(const [name,width,height] of [['4x3',1440,1080],['3x4',1080,1440],['16x9',1920,1080],['9x16',1080,1920]]){
      const result=await page.evaluate(async ({spec,url,back,width:w,height:h,name})=>{
        const image=new Image()
        if(url){image.src=url;await image.decode()}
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
        const isPoster=opts.style==='poster'
        if(!url&&!isPoster)throw Error('无主图请使用 poster 样式')
        const comic=opts.style==='comic'||isPoster
        const [tx,ty]=opts.titleCenter??[vertical ? .5:.29,vertical ? .23:.5]
        const cx=w*tx,cy=h*ty
        const span=vertical?w*.87:w*.48, line=vertical?h*.09:h*.15
        const fit=!url?0:(opts.scale??(isPoster&&vertical ? .955:1))*Math.min((vertical?w*.9:w*.42)/image.width,(vertical?h*.51:h*.86)/image.height)
        const [ix,iy]=opts.center??[vertical ? .5:.76,vertical ? (isPoster ? .685:.67):.5]
        const x=w*ix,y=h*iy
        if(isPoster&&url&&(![fit,x,y].every(Number.isFinite)||fit<=0||
          Math.min(x,w-x)<image.width*fit/2||Math.min(y,h-y)<image.height*fit/2))
          throw Error(name+' 主画越界，请调整 center 或 scale')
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
        if(comic&&(!isPoster||opts.rays!==false)){
          ctx.save()
          ctx.translate(url?x:w/2,url?y:h/2)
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
        }else if(!comic){
          ctx.fillStyle=accent
          ctx.beginPath();ctx.arc(x,y,Math.min(fit*image.width,fit*image.height)*.47,0,2*Math.PI);ctx.fill()
        }
        if(url)ctx.drawImage(image,x-image.width*fit/2,y-image.height*fit/2,image.width*fit,image.height*fit)
        ctx.shadowBlur=0
        if(isPoster)coverPoster(ctx,opts,w,h,!!url)
        else{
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
        }
        return canvas.toDataURL(spec.format==='jpg'?'image/jpeg':'image/png',.965)
      },{spec,url,back,width,height,name})
      fs.writeFileSync(path.join(out,name+'.'+format),Buffer.from(result.split(',')[1],'base64'),{flag:'wx'})
      if(spec.preview)printed.push(result)
    }
    if(spec.preview){
      const png=await page.evaluate(thumbnails,printed)
      fs.writeFileSync(path.join(out,'preview.png'),Buffer.from(png,'base64'),{flag:'wx'})
    }
    if(spec.post){
      const {title,description,topics}=spec.post
      fs.writeFileSync(path.join(out,'post.txt'),[title,description,topics.join(' ')].join('\n\n')+'\n',{flag:'wx'})
    }
  }finally{await browser.close()}
}
module.exports=covers
if(require.main===module)covers(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1})

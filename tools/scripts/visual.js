// Canvas 2D utilities. All coordinates use the caller's logical canvas.
globalThis.StudioVisual = (() => {
  function label(ctx, cue, x, y, width, height, style = {}) {
    const {size=36, min=18, font='sans-serif', weight=800, pad=12,
      color='white', accent='#ffd451', background, radius=10, stripe} = style
    const {text, keyword=''} = cue
    if (!text || /[\r\n]/.test(text) || width<=2*pad || height<=0) throw Error('检查单行文本和可用空间')
    const at = keyword ? text.indexOf(keyword) : -1
    const parts = at<0 ? [text] : [text.slice(0,at), keyword, text.slice(at+keyword.length)]
    ctx.save()
    try {
      ctx.textBaseline='alphabetic'
      ctx.textAlign='left'
      for(let px=size;px>=min;px--){
        ctx.font=weight+' '+px+'px '+font
        const metrics=parts.map(s=>ctx.measureText(s))
        const top=Math.max(...metrics.map(m=>m.actualBoundingBoxAscent))
        const bottom=Math.max(...metrics.map(m=>m.actualBoundingBoxDescent))
        const w=metrics.reduce((sum,m)=>sum+m.width,0)+2*pad
        if(w>width || top+bottom>height-4)continue
        const baseline=y+(top-bottom)/2
        let left=x-w/2
        if(background){
          for(const [offset,fill] of stripe?[[0,stripe],[6,background]]:[[0,background]]){
            ctx.fillStyle=fill
            ctx.beginPath()
            ctx.roundRect(left+offset,y-height/2,w-offset,height,radius)
            ctx.fill()
          }
        }
        left+=pad
        parts.forEach((s,i)=>{
          ctx.fillStyle=i===1?accent:color
          ctx.fillText(s,left,baseline)
          left+=metrics[i].width
        })
        return {size:px,baseline,top:baseline-top,bottom:baseline+bottom,width:w}
      }
      throw Error('文字超出安全区，请拆句或重新排版')
    } finally {ctx.restore()}
  }

  function chapters(ctx, names, current, fraction, opts){
    const {x,y,width,height=40,gap=6,active='#ffd451',track='#333',fill='white',font}=opts
    const step=width/names.length
    if(!(current>=0 && current<names.length && Number.isInteger(current)) || step<=gap)throw Error('章节越界')
    ctx.save()
    try {
      names.forEach((text,i)=>{
        label(ctx,{text},x+(i+.5)*step,y+height/2,step-gap,height,
          {font, size:22, min:10, pad:2, color:i===current?active:'white'})
        const q=i<current?1:i===current?Math.max(0,Math.min(1,fraction)):0
        ctx.fillStyle=track
        ctx.fillRect(x+i*step,y+height,step-gap,5)
        ctx.fillStyle=fill
        ctx.fillRect(x+i*step,y+height,(step-gap)*q,5)
      })
    } finally {ctx.restore()}
  }

  // Interpolate a camera or a prop anchor on a long scene, with holds at both ends.
  function pose(keys,t){
    if(!keys.length || keys.some((k,i)=>![k.at,k.x,k.y,k.zoom??1,k.angle??0].every(Number.isFinite)
        || (k.zoom??1)<=0 || (i && k.at<=keys[i-1].at)))throw Error('检查关键帧')
    const i=keys.findIndex(k=>k.at>=t)
    const b=keys[i<0?keys.length-1:i], a=i>0?keys[i-1]:b
    const q=a===b?1:(t-a.at)/(b.at-a.at)
    const mix=(u,v)=>u+(v-u)*q*q*(3-2*q)
    return {x:mix(a.x,b.x),y:mix(a.y,b.y),zoom:mix(a.zoom??1,b.zoom??1),angle:mix(a.angle??0,b.angle??0)}
  }
  function camera(ctx,keys,t,cx,cy){
    const p=pose(keys,t)
    ctx.translate(cx,cy)
    ctx.rotate(-p.angle)
    ctx.scale(p.zoom,p.zoom)
    ctx.translate(-p.x,-p.y)
  }
  function hold(ctx,hand,grip,draw){
    ctx.save()
    try {
      ctx.translate(hand.x,hand.y)
      ctx.rotate(hand.angle??0)
      ctx.scale(hand.zoom??1,hand.zoom??1)
      ctx.translate(-grip.x,-grip.y)
      draw(ctx)
    } finally {ctx.restore()}
  }
  return {label,chapters,pose,camera,hold}
})()

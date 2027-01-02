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
          if(style.outline){
            ctx.strokeStyle=style.outline
            ctx.lineWidth=style.stroke??Math.max(2,px*.09)
            ctx.lineJoin='round'
            ctx.strokeText(s,left,baseline)
          }
          ctx.fillText(s,left,baseline)
          left+=metrics[i].width
        })
        if(style.record)style.record({id:cue.id,text,keyword:parts[1]||null,accent:parts[1]?accent:null})
        return {size:px,baseline,top:baseline-top,bottom:baseline+bottom,width:w}
      }
      throw Error('文字超出安全区，请拆句或重新排版')
    } finally {ctx.restore()}
  }

  function chapters(ctx, names, current, fraction, opts){
    const {x,y,width,height=40,gap=6,active='#ffd451',inactive='white',track='#333',fill='white',font}=opts
    const step=width/names.length
    if(!(current>=0 && current<names.length && Number.isInteger(current)) || step<=gap)throw Error('章节越界')
    ctx.save()
    try {
      names.forEach((text,i)=>{
        label(ctx,{text},x+(i+.5)*step,y+height/2,step-gap,height,
          {font, size:22, min:10, pad:2, color:i===current?active:inactive})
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
  // Local origin is the base centre. Draw the contents between the rear and front walls.
  function carton(ctx,{x,y,width=320,open=0,angle=0,edge='#713d32',paper='#edb276'},inside){
    if(!(width>0 && open>=0 && open<=1))throw Error('检查箱体宽度和开合进度')
    ctx.save()
    try {
      ctx.translate(x,y)
      ctx.rotate(angle)
      ctx.scale(width/320,width/320)
      function polygon(coords,fill){
        ctx.beginPath()
        for(let i=0;i<coords.length;i+=2)ctx.lineTo(coords[i],coords[i+1])
        ctx.closePath()
        ctx.fillStyle=fill
        ctx.fill()
        ctx.strokeStyle=edge
        ctx.lineWidth=4
        ctx.lineJoin='round'
        ctx.stroke()
      }
      ctx.fillStyle='#060d294f'
      ctx.beginPath()
      ctx.ellipse(0,1,184,21,0,0,Math.PI*2)
      ctx.fill()
      polygon([-160,-222,-132,-278,132,-278,160,-222],'#673c36')
      if(open && inside){
        ctx.save()
        try{
          ctx.beginPath()
          ctx.rect(-158,-2000,316,2000)
          ctx.clip()
          inside(ctx,open)
        }finally{ctx.restore()}
      }
      for(const side of [-1,1]){
        ctx.save()
        ctx.translate(side*160,-222)
        ctx.scale(side,1)
        ctx.rotate(2.52*open)
        polygon([0,0,-28,-56,-160,-56,-160,0],paper)
        ctx.fillStyle='#ffefae99'
        ctx.fillRect(-150,-34,128,16)
        ctx.restore()
      }
      const shade=ctx.createLinearGradient(-160,-220,160,0)
      shade.addColorStop(0,'#ffe6ac')
      shade.addColorStop(.51,paper)
      shade.addColorStop(1,'#a65c39')
      polygon([-160,-222,160,-222,160,0,-160,0],shade)
      ctx.fillStyle='#fff0b282'
      ctx.fillRect(-28,-220,56,65)
      ctx.fillStyle='#ffefd6'
      ctx.fillRect(-133,-69,66,46)
      ctx.fillStyle=edge
      for(let i=0;i<13;i++)ctx.fillRect(-127+4.4*i,-62,1+i%3,31)
      for(const j of [94,119]){
        ctx.fillRect(j-2,-62,5,38)
        polygon([j-7,-59,j,-69,j+7,-59],edge)
      }
    } finally {ctx.restore()}
  }
  // Cues are complete states in caller time. A cue may also describe off-screen speech.
  function cueAt(cues,t){
    if(!Array.isArray(cues)||!cues.length||cues.some((c,i)=>!Number.isFinite(c.at)||(i&&c.at<=cues[i-1].at)))
      throw Error('检查表演提示时间')
    return cues.findLast(c=>c.at<=t)
  }
  function speech(levels,i,fps,{quiet=.012,loud=.115,blinks=[]}={}){
    if(!(loud>quiet && quiet>=0 && fps>0))throw Error('检查口播阈值')
    const level=levels[i]??0
    const energy=level<=quiet?0:Math.min(1,(.7*level+.3*(levels[i-1]??level))/loud)
    return {energy,blink:blinks.some(at=>i/fps>=at && i/fps<at+.105)}
  }
  // Same ground anchor as hold(). Phase follows distance, so holds freeze the feet.
  function travel(keys,t,{stride=180,steps=8,rest=0}={}){
    const p=pose(keys,t)
    if(!(stride>0 && Number.isInteger(steps) && steps>0 && Number.isInteger(rest) && rest>=0 && rest<steps))
      throw Error('检查步幅、帧数与站姿')
    let distance=0,face=keys[0].face??1,moving=false,lift=0,listen=0
    for(let i=1;i<keys.length && t>=keys[i-1].at;i++){
      const a=keys[i-1],b=keys[i],dx=b.x-a.x,dy=b.y-a.y
      const q=Math.min(1,(t-a.at)/(b.at-a.at))
      distance+=Math.hypot(dx,dy)*q*q*(3-2*q)
      face=(q===1?b.face:undefined)??(Math.sign(dx)||a.face||face)
      moving=q<1 && !!(dx||dy)
      lift=(a.jump??0)*4*q*(1-q)
      listen=(a.listen??0)*Math.sin(Math.PI*q)
    }
    return {...p,y:p.y-lift,angle:p.angle+listen,face,lift,moving,
      step:moving?Math.floor(distance/stride*steps)%steps:rest}
  }
  // Anchor each pose to the same contact point, even with different crop origins.
  function plant(ctx,contact,anchor,draw){
    const {x,y,angle=0,zoom=1,face=1}=contact
    if(![x,y,angle,zoom,anchor.x,anchor.y].every(Number.isFinite)||zoom<=0||![1,-1].includes(face))
      throw Error('检查支撑点和朝向')
    ctx.save()
    try{
      ctx.translate(x,y)
      ctx.rotate(angle)
      ctx.scale(zoom*face,zoom)
      ctx.translate(-anchor.x,-anchor.y)
      draw(ctx)
    }finally{ctx.restore()}
  }
  function packaging({subtitle={},progress={},cover={}}={}){
    return {subtitle:{...subtitle},progress:{...progress},cover:{...cover}}
  }
  return {plant,packaging,label,chapters,pose,camera,hold,carton,cueAt,speech,travel}
})()

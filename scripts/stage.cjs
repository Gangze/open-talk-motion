#!/usr/bin/env node
// Regenerate the illustrative backdrop for the eight motion examples.
const path=require('node:path'),fs=require('node:fs'),{execFileSync}=require('node:child_process');
const {launch}=require('./render.cjs');
const rows=[
  ['05B','三步留屏','说到第三步，','第一步还在。','步骤逐项亮起，完成项原位保留。','right'],
  ['01C','漫画叫停','手一停，','大字就落下。','在语气转折处清掉上一层信息。','left'],
  ['03H','方格扣减','报完用量，','还剩多少？','总量固定，格子和数字同步减少。','right'],
  ['02F','两条对比','两次耗时，','用一把尺。','先讲基准，再展示新结果。','left'],
  ['06E','双掌数字牌','分别托起两组数','', '第一枚先稳住，再让第二枚出现。','center'],
  ['04B','局部聚焦','先让观众看全屏，再指出目标。','','光标停稳才框选，滚动之前就撤掉。','screen'],
  ['05L','口令键帽','把长步骤','压成短口令。','让最后两个字变色，给观众一拍。','left'],
  ['06N','分句打字','收尾只留','一个小任务。','最后一个动作词说完，整句再停一拍。','left']
];
async function main(){
  const out=path.resolve(process.argv[2]||'stage.mp4');
  if(fs.existsSync(out)||!out.endsWith('.mp4'))throw Error('请指定一个新的 MP4 文件名');
  const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'motion-stage-'));
  const br=await launch();
  try{
    const p=await br.newPage();
    for(let i=0;i<rows.length;i++){
      const b=await p.evaluate(({i,row})=>{
        const [num,title,first,second,caption,side]=row;
        const canvas=document.createElement('canvas');canvas.width=1920;canvas.height=1080;
        const c=canvas.getContext('2d'),mint='#88f2c4',white='#faf9ef',yellow='#f5d75d',light='#b9cec6';
        function text(t,x,y,size,color=white,wt=700,align='left',max=1680){
          c.textAlign=align;c.textBaseline='middle';c.fillStyle=color;
          c.font=wt+' '+size+'px "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif';
          c.fillText(t,x,y,max)
        }
        function rect(x,y,w,h,r,color){c.fillStyle=color;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
        const grad=c.createRadialGradient(side==='left'?420:1500,500,0,920,530,1290);
        grad.addColorStop(0,'#1c504d');grad.addColorStop(.49,'#142e30');grad.addColorStop(1,'#081516');
        c.fillStyle=grad;c.fillRect(0,0,1920,1080);
        for(let x=0;x<1920;x+=42)for(let y=0;y<1080;y+=42)rect(x,y,2.6,2.6,1.3,'#d8ffe51c');
        for(let n=0;n<3;n++)rect(98+n*21,73+(2-n)*7,13,23+n*7,3,n===2?white:mint);
        text('OPEN TALK MOTION',182,94,29,white,780);
        text('教程示意   /   示例数据',1825,94,26,light,550,'right');
        rect(98,151,1727,2,1,'#c9fede38');
        const X=side==='left'?1120:125;
        if(side==='screen'){
          text('导出照片',902,263,59,white,800,'center');
          for(let k=0;k<3;k++){
            const y=424+k*126,hl=k===1;
            rect(580,y-53,644,104,22,hl?'#edf7f1':'#426260');
            rect(623,y-19,54,39,6,hl?'#178365':mint);
            rect(623,y-25,27,14,4,hl?'#178365':mint);
            text(['本地文件','精选相册','待整理'][k],713,y,38,hl?'#123e32':white,670);
            text('›',1161,y-4,50,hl?'#178365':mint)
          }
        }else if(side==='center'){
          text(first,960,338,83,white,850,'center');
          text('同一组照片   /   两次选择',960,431,35,mint,600,'center')
        }else{
          text(num+'   /   '+title,X,301,39,mint,670);
          text(first,X,445,94,white,800,'left',720);
          text(second,X,572,94,yellow,800,'left',720);
          rect(X,686,81,7,3,mint);
        }
        rect(95,880,1730,2,1,'#b0ecd851');
        text(String(i+1).padStart(2,'0')+' / 08',97,964,39,mint,750);
        text(caption,960,966,40,white,650,'center',1190);
        for(let j=0;j<8;j++)rect(1577+j*32,955,22,12,5,j<=i?mint:'#426463');
        return canvas.toDataURL('image/png').split(',')[1];
      },{i,row:rows[i]});
      fs.writeFileSync(path.join(dir,i+'.png'),Buffer.from(b,'base64'));
    }
    execFileSync('ffmpeg',['-v','error','-n','-framerate','1/4','-i',path.join(dir,'%d.png'),'-an','-vf','fps=30,scale=1280:720:flags=lanczos,format=yuv420p','-c:v','libx264','-crf','16','-movflags','+faststart',out]);
  }finally{await br.close();fs.rmSync(dir,{recursive:true,force:true})}
}
main().catch(e=>{console.error(e.message);process.exitCode=1})


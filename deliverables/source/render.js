const {chromium}=require('playwright');const {spawn}=require('child_process');
(async()=>{
 const FPS=30,DUR=16.136,N=Math.ceil(DUR*FPS);
 const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate',String(FPS),'-c:v','png','-i','-',
  '-i','../src/orig.mp4','-map','0:v','-map','1:a','-c:v','libx264','-preset','slow','-crf','14','-profile:v','high','-level','4.2',
  '-pix_fmt','yuv420p','-maxrate','14M','-bufsize','28M','-r','30','-g','30','-movflags','+faststart','-c:a','copy','-shortest','rent2play_en.mp4'],{stdio:['pipe','inherit','inherit']});
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920},deviceScaleFactor:1});
 await p.goto('file://'+process.cwd()+'/reel.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
 for(let i=0;i<N;i++){await p.evaluate(t=>render(t),i/FPS);const buf=await p.screenshot({type:'png'});
  if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r)); if(i%60==0) console.log('frame',i,'/',N);}
 ff.stdin.end();await b.close();await new Promise(r=>ff.on('close',r));console.log('done');
})();

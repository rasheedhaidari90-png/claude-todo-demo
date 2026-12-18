const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();
 for(const n of ['post_plans','post_deliver']){
  const p=await b.newPage({viewport:{width:1080,height:1350},deviceScaleFactor:2});
  await p.goto('file://'+process.cwd()+'/'+n+'.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
  await p.screenshot({path:n+'@2x.png'});await p.close();}
 await b.close();})();

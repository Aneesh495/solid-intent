const fs=require('node:fs/promises'),assert=require('node:assert/strict'),http=require('node:http'),path=require('node:path'),crypto=require('node:crypto');
const {chromium}=require('playwright');
async function main(){
 let base=process.argv[2],server;const rev=process.argv[3];
 if(!base.startsWith('https://')){
  const root=path.resolve(base),types={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json'};
  const names={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/view.js':'view.js','/style.css':'style.css','/evidence.json':'evidence.json'};
  server=http.createServer(async(req,res)=>{const n=names[new URL(req.url,'http://localhost').pathname];if(!n){res.writeHead(404).end();return;}try{const b=await fs.readFile(path.join(root,n));res.writeHead(200,{'content-type':types[path.extname(n)]});res.end(b);}catch{res.writeHead(404).end();}});
  await new Promise(r=>server.listen(0,'127.0.0.1',r));base='http://127.0.0.1:'+server.address().port+'/';
 }
 const browser=await chromium.launch({headless:true,args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  const page=await browser.newPage({viewport:{width:1280,height:720},acceptDownloads:true}),errors=[],reqs=[];
  page.on('pageerror',e=>errors.push(e.message));page.on('request',r=>reqs.push(r.url()));
  await page.goto(base);await page.waitForFunction(v=>document.body.dataset.revision===v,rev,{timeout:45000});
  const get=id=>page.locator('#'+id);
  assert.match(await get('status').innerText(),/verification passed/);
  assert.equal(await get('size').innerText(),'24 × 12 × 8 mm');
  assert.ok(await get('mesh').isVisible());
  const geometryBefore=await get('mesh').screenshot();const viewBox=await get('mesh').boundingBox();
  await page.mouse.move(viewBox.x+viewBox.width/2,viewBox.y+viewBox.height/2);await page.mouse.down();await page.mouse.move(viewBox.x+viewBox.width/2+65,viewBox.y+viewBox.height/2+30,{steps:5});await page.mouse.up();
  const geometryAfter=await get('mesh').screenshot();assert.notDeepEqual(geometryAfter,geometryBefore,'original mesh must rotate visibly');
  await page.locator('[data-view=front]').click();assert.ok(await get('sketch').isVisible());
  assert.match(await get('plane').innerText(),/Y = 6.00 mm/);
  await get('preset').selectOption('revision');assert.equal(await get('size').innerText(),'24 × 12 × 8 mm');
  assert.match(await get('report').innerText(),/clearance[\s\S]*0.5 mm/);
  await page.locator('[data-view=top]').click();assert.match(await get('plane').innerText(),/Z = 4.00 mm/);
  await page.locator('[data-view=support]').click();assert.ok(await get('sketch').isVisible());
  await get('format').selectOption('model.stl');const digest=await get('digest').innerText();
  const ev=page.waitForEvent('download');await get('download').click();const bytes=await fs.readFile(await (await ev).path());
  assert.equal(digest,'SHA-256: '+crypto.createHash('sha256').update(bytes).digest('hex'));
  await get('preset').selectOption('organizer');assert.match(await get('report').innerText(),/organizer/);
  await get('preset').selectOption('box');assert.match(await get('report').innerText(),/box/);
  await page.setViewportSize({width:390,height:844});await page.waitForFunction(()=>document.documentElement.scrollWidth<=innerWidth);
  assert.deepEqual(errors,[]);assert.ok(reqs.every(url=>url.startsWith(base)||url.startsWith('blob:')));
  console.log('Original native Solid Intent viewer: fixed and revised cable clip, cross-sections/support, organizer and bin, exact STL hash export and mobile.');
 }finally{await browser.close();if(server)await new Promise(r=>server.close(r));}
}
main().catch(e=>{console.error(e);process.exit(1);});

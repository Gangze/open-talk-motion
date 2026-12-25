#!/usr/bin/env node
// Optional CLI. The editor also runs by double-click without Node or Playwright.
'use strict';
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');
const {pathToFileURL} = require('node:url');
const dir = path.resolve(__dirname,'..');
const help = 'node scripts/render.cjs --template flow --out step.mov [--words "标题|第一步|第二步|第三步"] [--seconds 4] [--format wide|tall|poster]\n也可用 --settings 保存的参数.json。输出支持 .mov、.png、.zip。加 --force 可覆盖原输出。';
function args(input) {
  const opts={};
  while(input.length) {
    const k=input.shift();
    if(k==='--help'||k==='-h'){console.log(help);process.exit(0)}
    if(k==='--force'){opts.force=true;continue}
    if(!['--out','--template','--settings','--words','--seconds','--format'].includes(k)||!input.length)
      throw Error('参数不完整或不支持。'+help);
    opts[k.slice(2)]=input.shift();
  }
  return opts;
}
async function launch(){
  const {chromium}=require('playwright');
  const opts={headless:true,args:['--disable-background-networking','--no-first-run']};
  if(process.env.CHROME_PATH)opts.executablePath=process.env.CHROME_PATH;
  if(!opts.executablePath && !fs.existsSync(chromium.executablePath())) {
    const found=['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium',path.join(process.env.PROGRAMFILES||os.homedir(),'Google','Chrome','Application','chrome.exe')].find(f=>fs.existsSync(f));
    if(found)opts.executablePath=found;
  }
  return chromium.launch(opts);
}
async function main() {
  const opts=args(process.argv.slice(2));
  const dest=path.resolve(opts.out||''),ext=path.extname(dest).toLowerCase();
  const button={'.mov':'#mov','.png':'#keyshot','.zip':'#zip'}[ext];
  if(!button)throw Error(help);
  if(fs.existsSync(dest)&&(!opts.force||!fs.lstatSync(dest).isFile()))throw Error('目标已存在或不可替换。');
  let settings={};
  if(opts.settings) {
    if(fs.statSync(opts.settings).size>100000)throw Error('设置文件过大');
    settings=JSON.parse(fs.readFileSync(opts.settings,'utf8'));
    if(!settings||Array.isArray(settings)||typeof settings!=='object')throw Error('请提供编辑器导出的设置对象');
  }
  if(opts.template)settings.id=opts.template;
  if(opts.words!==undefined)settings.words=opts.words.split('|');
  if(opts.seconds)settings.dur=Number(opts.seconds);
  if(opts.format)settings.format=opts.format;
  const browser=await launch();
  try{
    const page=await browser.newPage({acceptDownloads:true});
    page.setDefaultTimeout(180000);
    await page.goto(pathToFileURL(path.join(dir,'assets/editor.html')).href);
    await page.evaluate(async p=>{
      if(typeof p.id!=='string'||!Object.hasOwn(snippets,p.id))throw Error('请选择 flow、compare、budget、hands、spot、keys、badge 或 type。');
      const o={...defaults(p.id),...p};
      if(!Array.isArray(o.words)||o.words.length!==snippets[o.id].fields.length||o.words.some((s,i)=>typeof s!=='string'||Array.from(s).length>maxChars(o.id,i)))throw Error('字段数量、类型或长度不符合该模板，请在编辑器中核对。');
      if(!['wide','tall','poster'].includes(o.format)||![...id('duration').options].some(x=>+x.value===o.dur))throw Error('画幅或秒数不支持。请使用编辑器里的选项。');
      await document.fonts.ready;
      pick(o.id,o);
      if(!validate())throw Error(id('warning').textContent);
    },settings);
    const waiting=page.waitForEvent('download');
    await page.click(button);
    const file=await waiting;
    fs.mkdirSync(path.dirname(dest),{recursive:true});
    fs.copyFileSync(await file.path(),dest,opts.force?0:fs.constants.COPYFILE_EXCL);
    console.log('已导出 '+path.basename(dest));
  } finally {await browser.close()}
}
if(require.main===module)main().catch(e=>{console.error(e.code==='MODULE_NOT_FOUND'?'命令行导出需先安装 playwright。也可直接打开 assets/editor.html 导出。':e.message);process.exitCode=1});
module.exports={launch};


// Optional development dependency only. Run after starting the local web server.
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path"), fs=require("node:fs");
const out=path.resolve(process.argv[2]||"reports");
const origin="http://127.0.0.1:"+(process.env.PORT||8765);
fs.mkdirSync(out,{recursive:true});
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH||undefined});
  const results=[];
  try {
    for(const [prefix,width,height] of [["desktop",1440,900],["mobile",390,844]]) {
      const context=await browser.newContext({viewport:{width,height},deviceScaleFactor:prefix==="mobile"?2:1,
        locale:"zh-CN",acceptDownloads:true});
      const errors=[],external=[],overflows=[];
      const page=await context.newPage();
      page.setDefaultTimeout(5000);
      page.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
      page.on("pageerror",err=>errors.push(err.message));
      await context.route("**/*",route=>{
        const url=route.request().url();
        if(new URL(url).origin!==origin){external.push(url);return route.abort()}
        return route.continue();
      });
      await page.goto(origin);
      await page.waitForSelector(".finding");
      async function check(name,shot=false,fullPage=false) {
        const dimensions=await page.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
        if(dimensions[0]>dimensions[1]) overflows.push({name,dimensions});
        if(shot) await page.screenshot({path:path.join(out,prefix+"-"+name+".png"),fullPage});
      }
      await check("overview",true);
      const titles=["ESP32-S3","STM32","RP2040","Type-C","工业"];
      for(let i=0;i<5;i++){
        await page.locator("[data-case]").nth(i).click();
        await page.waitForFunction(t=>document.querySelector("h1").textContent.startsWith(t),titles[i]);
        await check("case"+i,prefix==="desktop" && i===2);
        const rows=page.locator(".finding");
        for(let j=0;j<await rows.count();j++){
          await rows.nth(j).click();
          const code=await rows.nth(j).locator("em").innerText();
          assert((await page.locator("#detail .tag").innerText()).includes(code));
          assert(JSON.parse(await page.locator("pre").textContent()));
          await check(code,prefix==="mobile"&&i===3&&j===0);
        }
      }
      await page.locator("#filters [data-filter=saving]").click();
      assert.equal(await page.locator(".finding").count(),3);
      await page.locator("#plus").click();
      assert.notEqual(await page.locator("#board").getAttribute("viewBox"),"0 0 800 300");
      await page.locator("#fit").click();
      await check("savings",prefix==="desktop");
      await page.locator("#rules").click();
      assert.equal(await page.locator("#registry>div").count(),30);
      await check("rules");
      await page.keyboard.press("Escape");
      for (const fmt of ["md","csv","html"]) {
        await page.locator("#openExport").click();
        const done=page.waitForEvent("download");
        await page.locator("[data-format="+fmt+"]").click();
        const download=await done;
        const body=fs.readFileSync(await download.path(),"utf8");
        assert(body.includes(fmt==="csv"?"C25804":"RS485"));
        assert.equal(download.suggestedFilename(),"circuitguard."+fmt);
      }
      await page.locator("#openImport").click();
      await check("import",prefix==="mobile");
      await page.locator('[name=bom_csv]').setInputFiles({name:"BOM.csv",mimeType:"text/csv",
        buffer:Buffer.from("位号,器件名,封装,立创商城编号\nR1,10k,R0603,C98220")});
      await page.locator('[name=fee]').fill("12.75");
      await page.locator("#importForm button").click();
      await page.waitForSelector("#importDialog",{state:"hidden"});
      assert((await page.locator("#stats").innerText()).includes("12.75"));
      await check("custom");
      const kit=path.resolve(__dirname,"../examples/import");
      async function importDesign(pairs) {
        await page.locator("#openImport").click();
        for(const [field,file] of Object.entries(pairs))
          await page.locator("[name="+field+"]").setInputFiles(path.join(kit,file));
        await page.locator("#importForm button").click();
        await page.waitForSelector("#importDialog",{state:"hidden"});
      }
      await importDesign({enet:"power.enet",bom_csv:"bom.csv",cpl_csv:"cpl.csv"});
      assert.equal(await page.locator("#total").innerText(),"1");
      assert.equal(await page.locator(".finding em").innerText(),"USB01");
      await importDesign({board:"fix.json"});
      assert.equal(await page.locator(".finding em").innerText(),"DFM06");
      await importDesign({cpl_csv:"cpl-fixed.csv"});
      assert.equal(await page.locator("#total").innerText(),"0");
      await check("repaired");
      results.push({width,height,errors,external,overflows,version:browser.version(),
        cases:titles.length,downloads:["md","csv","html"],importFlow:["USB01","DFM06","clear"]});
      await context.close();
    }
    console.log(JSON.stringify(results,null,2));
    for(const r of results) for(const field of ["errors","external","overflows"])assert.deepEqual(r[field],[]);
  } finally {await browser.close()}
})().catch(err=>{console.error(err); process.exitCode=1});

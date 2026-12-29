// Optional independent integration test with @modelcontextprotocol/sdk v1.
const {Client}=require("@modelcontextprotocol/sdk/client/index.js");
const {StdioClientTransport}=require("@modelcontextprotocol/sdk/client/stdio.js");
const assert=require("node:assert/strict");
const path=require("node:path");
(async()=>{
  const client=new Client({name:"circuitguard-test",version:"1.0.0"});
  const transport=new StdioClientTransport({
    command:"python3", args:[path.resolve(__dirname,"../mcp_server.py")],stderr:"inherit"
  });
  await client.connect(transport);
  try {
    await client.ping();
    const {tools}=await client.listTools();
    assert.equal(tools.length,5);
    for(const {name} of tools) {
      const args=name==="list_rules"?{}:{example:"01-esp32"};
      const response=await client.callTool({name,arguments:args});
      assert.equal(response.isError,false);
      const data=response.structuredContent;
      if(name==="list_rules") assert.equal(data.rules.length,30);
      if(name==="optimize_jlcpcb_bom") assert.equal(data.saved,40);
      if(name==="generate_review_report") assert(data.text.includes("J1.CC2"));
      if(name==="check_usbc_power_tree" || name==="audit_schematic")
        assert.equal(data.findings[0].code,"USB01");
      console.log(name,"OK");
    }
  } finally {await client.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

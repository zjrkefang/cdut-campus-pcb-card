function b64(a){let s='';for(let i=0;i<a.length;i+=4096)s+=String.fromCharCode(...a.slice(i,i+4096));return btoa(s)}
const st=await eda.dmt_EditorControl.openDocument('9c193de09a135a55');
if(!st||!await eda.dmt_EditorControl.waitForDocumentReady(st))throw Error('Schematic not ready');
const sf=await eda.sch_ManufactureData.getExportDocumentFile('V5原理图','PDF',undefined,'Current Schematic Page');
const tab=await eda.dmt_EditorControl.openDocument('782edf4ce0915a55');
if(!tab||!await eda.dmt_EditorControl.waitForDocumentReady(tab))throw Error('PCB not ready');
const drc=await eda.pcb_Drc.check(true,false,true);
const f=await eda.pcb_ManufactureData.getGerberFile('CDUT-NFC-V5-ENGINEERING');
const bom=await eda.pcb_ManufactureData.getBomFile('V5-BOM','csv',undefined,[{property:'Add into BOM',includeValue:'yes'}]);
const pnp=await eda.pcb_ManufactureData.getPickAndPlaceFile('V5-PickAndPlace.tsv','csv','mm');
const files=[];for(const [name,v] of [['EDA-BOM-UTF16.tsv',bom],['EDA-PickAndPlace-ALL-UTF16.tsv',pnp]])if(v)files.push({name,data:b64(new Uint8Array(await v.arrayBuffer()))});
return {drc,gerberBytes:f.size,gerberBase64:b64(new Uint8Array(await f.arrayBuffer())),schematicBase64:sf?b64(new Uint8Array(await sf.arrayBuffer())):undefined,pcbNetlist:await eda.pcb_Net.getNetlist(),files};

const tab=await eda.dmt_EditorControl.openDocument('782edf4ce0915a55');
if(!tab||!await eda.dmt_EditorControl.waitForDocumentReady(tab))throw Error('PCB not ready');
const before=await eda.pcb_Net.getNetlist();
if(!await eda.pcb_Document.importChanges('728d72bfd0075a55',true))throw Error('Import failed');
const after=await eda.pcb_Net.getNetlist();
const saved=await eda.pcb_Document.save();
return {before,after,saved,drc:await eda.pcb_Drc.check(true,false,true)};

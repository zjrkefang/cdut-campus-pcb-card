const tab=await eda.dmt_EditorControl.openDocument('782edf4ce0915a55');
if(!tab||!await eda.dmt_EditorControl.waitForDocumentReady(tab))throw Error('PCB not ready');
await eda.pcb_Document.zoomToBoardOutline();
const preview=await eda.dmt_EditorControl.openPcb3DPreview(tab);
if(preview)await eda.dmt_EditorControl.waitForDocumentReady(preview);
return {tab,preview};

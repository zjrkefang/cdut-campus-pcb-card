const boards=await eda.dmt_Board.getAllBoardsInfo();
const tab=await eda.dmt_EditorControl.openDocument('9c193de09a135a55');
if(!tab||!await eda.dmt_EditorControl.waitForDocumentReady(tab))throw Error('Schematic not ready');
await eda.sch_Document.waitForAllDocsConsistent();
const netlist=await eda.sch_Netlist.getNetlist();
const drc=await eda.sch_Drc.check(true,false,true);
return {boards,netlist,drc};

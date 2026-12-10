/** @OnlyCurrentDoc */

const ROUTES = ["drive", "mail", "onboarding", "network"];

function onOpen() {
  DocumentApp.getUi().createMenu("Support Handoff")
    .addItem("Export runbook", "exportRunbook")
    .addToUi();
}

function exportRunbook() {
  const ui = DocumentApp.getUi();
  const prompt = ui.prompt("Export runbook", "Enter a route: drive, mail, onboarding, or network.", ui.ButtonSet.OK_CANCEL);
  if (prompt.getSelectedButton() !== ui.Button.OK) return;
  const route = prompt.getResponseText().trim().toLowerCase();
  if (!ROUTES.includes(route)) {
    ui.alert("Choose drive, mail, onboarding, or network.");
    return;
  }
  const document = DocumentApp.getActiveDocument();
  const title = document.getName().trim();
  const text = document.getActiveTab().asDocumentTab().getBody().getText().trim();
  if (!title || title.length > 180 || !text || text.length > 5000) {
    ui.alert("Use a title up to 180 characters and a document body of 1 to 5,000 characters.");
    return;
  }
  const dialog = HtmlService.createTemplateFromFile("Runbook");
  dialog.payload = JSON.stringify({route, title, text}, null, 2);
  ui.showModalDialog(dialog.evaluate().setWidth(540).setHeight(330), "Runbook JSON");
}

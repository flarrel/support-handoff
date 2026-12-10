"use strict";

const form = document.querySelector("#intake");
const feedback = document.querySelector("#feedback");
const queue = document.querySelector("#queue");
const statuses = {
  needs_details: "Needs details",
  pending: "Ready for review",
  approved: "Approved",
  returned: "Returned",
};

async function request(path, payload) {
  const init = payload === undefined ? {} : {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload),
  };
  const response = await fetch(path, init);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function append(parent, tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  parent.append(node);
  return node;
}

function button(parent, label, action) {
  const control = append(parent, "button", label, "secondary");
  control.type = "button";
  control.addEventListener("click", async () => {
    control.disabled = true;
    try {
      await action();
    } catch (error) {
      feedback.textContent = error.message;
    } finally {
      control.disabled = false;
    }
  });
}

function renderItem(item) {
  const card = append(queue, "article", "");
  const {request: entry, draft, id, status} = item;
  const meta = append(card, "div", "", "meta");
  append(meta, "h3", entry.resource || "Resource needed");
  append(meta, "span", statuses[status], "status " + status);
  append(card, "p", entry.details, "details");
  if (draft.questions.length) {
    const list = append(card, "ul", "");
    draft.questions.forEach(question => append(list, "li", question));
    return;
  }
  append(card, "p", draft.queue, "route");
  append(card, "p", draft.source.title + (draft.source.kind === "imported" ? " · Imported runbook" : " · Runbook"), "source-title");
  append(card, "blockquote", draft.source.excerpt);
  const actions = append(card, "div", "", "actions");
  if (status === "pending") {
    for (const [label, decision] of [["Approve", "approved"], ["Return", "returned"]]) {
      button(actions, label, async () => {
        await request("/api/handoffs/" + id + "/review", {decision});
        await refresh();
      });
    }
  }
  if (status === "approved") {
    button(actions, "Export handoff", () => {
      const blob = new Blob([JSON.stringify(item, null, 2)], {type: "application/json"});
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "handoff-" + id + ".json";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
  }
}

async function refresh() {
  const data = await request("/api/handoffs");
  document.querySelector("#router").textContent = data.router;
  queue.replaceChildren();
  if (!data.items.length) append(queue, "p", "New handoffs will appear here.", "empty");
  data.items.forEach(renderItem);
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const submit = form.querySelector("button");
  submit.disabled = true;
  try {
    const {resource, details, locale, runbook} = Object.fromEntries(new FormData(form));
    const payload = {resource, details, locale};
    if (runbook.size) {
      if (runbook.size > 25000) throw new Error("Choose a smaller runbook (under 25 KB).");
      try {
        payload.runbook = JSON.parse(await runbook.text());
      } catch {
        throw new Error("Choose a JSON runbook exported from Google Docs.");
      }
    }
    const {item} = await request("/api/handoffs", payload);
    await refresh();
    feedback.textContent = "Handoff #" + item.id + " · " + statuses[item.status];
  } catch (error) {
    feedback.textContent = error.message;
  } finally {
    submit.disabled = false;
  }
});

refresh().catch(error => { feedback.textContent = error.message; });

# Set up the support queue

## Google Docs

1. Use a test document that contains one short runbook.
2. From **Extensions → Apps Script**, paste [Code.gs](../workspace/Code.gs) into the script editor and add an HTML file named **Runbook** using [Runbook.html](../workspace/Runbook.html).
3. Save, reload the document, then use **Support Handoff → Export runbook**. Allow access to the current document when prompted. Choose the matching route.
4. Download the JSON. If downloads are unavailable, copy the text shown in the dialog and save it as a JSON file. In Support Handoff, choose it under **Import a runbook** and submit a matching request.
5. Check that the card says **Imported runbook**, shows the right title, and quotes the instructions you exported.

Import the [sample runbook](../examples/docs-runbook.json) to try the mailbox workflow locally. If your Workspace account includes Gemini in Docs, you can use it to draft a mailbox troubleshooting checklist. Review the checklist in Docs before exporting it.

## Google Cloud

The app starts in local mode. For a live test, use an approved Google Cloud project with a Gemini express-mode key and a supported model. Check the project’s billing status and quota first. Keep the key in the shell environment and use a sample request to check the connection.

```sh
python3 -B app.py --gemini --port 8000
```

Set `GOOGLE_CLOUD_API_KEY` and `GEMINI_MODEL` in the environment before starting that command. The server sends only the issue description to the Gemini routing endpoint. The chosen runbook, database, and approval remain local. A service error appears in the form so an operator can retry or restart in local mode.

## Penyiapan singkat

Pakai dokumen uji berisi satu panduan. Pasang skrip di **Extensions → Apps Script**, buka ulang dokumen, lalu pilih **Support Handoff → Export runbook**. Impor JSON-nya di aplikasi dan cek judul serta kutipannya. Untuk uji lokal, pakai contoh JSON yang sudah tersedia.

Jalankan aplikasi dengan `--gemini` hanya jika proyek Google Cloud sudah diizinkan dan batas pemakaiannya sudah dicek. Pakai permintaan contoh saat menguji.

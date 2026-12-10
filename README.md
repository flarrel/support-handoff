# Support Handoff

Support Handoff turns incoming cloud support requests into drafts that a reviewer can check and export. It covers Drive access, shared mailboxes, account onboarding, and office connectivity.

## Run locally

Requires Python 3.12 and a browser. From this directory, run:

```sh
python3 -B app.py
```

Open [the local queue](http://127.0.0.1:8000). Enter `operations@example.test` as the affected resource and use this request:

> The shared mailbox is missing incoming messages. Delivery to the team inbox started failing this morning.

The app should route the request to **Shared mailbox** and quote the runbook. A reviewer can approve or return the draft, then export an approved draft as JSON. Use **Draft language** for the queue labels and clarification questions. Runbook text stays in its original language.

The default SQLite database is stored in `../internal/runtime/`. Set `--db` to use a different database or `--port` if port 8000 is occupied.

## How it works

The local classifier learns word frequencies from 32 labeled examples. It chooses a route when the top result is sufficiently ahead of the next one. If the route or required details are unclear, the queue asks for clarification. Routed drafts quote the selected runbook directly. Repeating the same request, language, and runbook returns its existing handoff.

The Google Docs exporter lets a team supply its own runbook without giving the local app access to Drive. The optional Google Cloud Gemini adapter can choose a route in place of the local classifier. See [team setup](docs/team-setup.md) for both integrations.

## Tests and routing results

```sh
python3 -B -m unittest discover -s tests
python3 -B evaluate.py
```

On the 30 sample requests held out from training, the local classifier matched 28 expected outcomes. Keyword routing matched 16. The classifier asked for details on all six ambiguous requests and on two requests with expected routes. Every routed draft quoted the matching runbook. The tests cover review decisions and simultaneous submissions. The Gemini adapter test uses a stubbed API response.

- [Quick guide in English and Bahasa Indonesia](docs/quick-guide.md)
- [Google Docs and Google Cloud setup](docs/team-setup.md)
- [Shared mailbox walkthrough in English and Bahasa Indonesia](docs/demo.md)

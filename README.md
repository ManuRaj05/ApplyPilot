# ApplyPilot

**A local job search and application assistant for early-career roles in India.** ApplyPilot collects public listings, shows which skills match each role and helps candidates prepare applications. Candidates review the details and submit on the employer's website themselves.

[Watch the 40-second demo](docs/demo.mp4) · [Architecture diagram](docs/architecture.png) · [Quick start](#quick-start) · [Tests](#tests)

![ApplyPilot dashboard with fictional employers and synthetic skill scores](docs/dashboard.png)

## Why this project

Two listings for similar jobs can lead to different workflows. One employer wants an email, another uses a login portal, and a third provides a form. ApplyPilot estimates the route before the candidate opens the listing. Uncertain cases get a **Check source** label.

The dashboard supports location preferences, paid-status filters, saved jobs, manual verification and application tracking. A normalized employer, role family, seniority category and location help suppress reposts. Similar jobs can collide, so users can undo an applied marker.

## How it works

![Public sources feed a local Python collector and dashboard. Approved fields pass through a browser extension to the employer website.](docs/architecture.png)

| Component | Responsibility |
| --- | --- |
| [Collector](collect.py) and [discovery](discover.py) | Read public feeds and career pages, cache responses and filter by entry-level signals, role and region. |
| [Route detection](routes.py) | Inspect page markup for application forms, recruitment email instructions and sign-in requirements. |
| [Local server](website.py) | Serve the dashboard on loopback, extract recognized skills, rank jobs and persist application state. |
| [Profile](personal.py) | Protect profile and PDF data with Windows DPAPI or a local Fernet key on other platforms. |
| [Drafts](drafts.html) | Generate editable text using an optional local language model. |
| [Extension](extension/fields.js) | Detect application fields and apply approved values using browser APIs. Selected sites have additional adapters. |

### Where AI fits

The optional AI workflow extracts text from a saved PDF and uses a short evidence excerpt plus profile facts to draft answers or cover letters. Users can edit the result before reuse. The default model is Qwen 2.5 0.5B running in the browser through Wllama. An alternative backend calls Llama 3.2 3B through local Ollama. Neither requires a paid inference API.

Ranking and email templates run without a model. The score is the percentage of recognized job skills also found in the candidate's skill list. A match on three of four skills gives 75%. Listings with fewer than four recognized skills show limited evidence. A score does not predict hiring outcomes.

## Quick start

**Tested on Windows with Python 3.13 and Microsoft Edge.** Use a separate local installation for each person. Internet access is needed for initial dependency installation, job refreshes and optional model downloads.

Windows users with Git can run these commands in PowerShell.

```powershell
git clone https://github.com/ManuRaj05/ApplyPilot.git
cd ApplyPilot
.\Start.cmd
```

1. Alternatively, extract the source ZIP into a writable directory.
2. With Python 3.11–3.14 on PATH, run **Start.cmd**. Keep the terminal open.
3. Open [the local dashboard](http://127.0.0.1:8765/). The examples are snapshots and may be expired.
4. Save roles and comma-separated locations under **My Profile**. Refresh jobs. Use the dashboard résumé upload to calculate skill matches.
5. To preview autofill, open `chrome://extensions` or `edge://extensions`, enable Developer mode, choose **Load unpacked** and select the repository's `extension` folder. Pin ApplyPilot.

<details>
<summary>Manual setup on macOS or Linux (untested)</summary>

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python website.py --open
```

Install Chromium with `python -m playwright install chromium` for the browser test.

</details>

### Optional local models

- **Qwen** — Run `Install AI.cmd` after first launch, or run `python install_ai.py` from the activated environment.
- **Llama** — Install Ollama, run `ollama pull llama3.2:3b`, start the local service on port 11434 and select Llama under **My Profile**.
- Save a text-readable PDF up to 1.5 MB in **My Profile** for AI drafts. Review every factual claim. Short extracted excerpts can omit important experience.

## Application workflow

- **Email** — Open **Draft email**, verify the recipient and required subject, edit the template and copy it into a mail client. Add attachments manually. Draft edits are temporary. Example listings omit recipient addresses.
- **Login** — Sign in yourself and navigate to the application. The extension skips common login and registration forms.
- **Direct apply** — Select jobs and choose **Review selection**. Keep the batch tab open in the same browser profile. Verify the employer domain, open the actual form and click the extension. Confirm the matching job and inspect each suggestion before filling. PDF uploads require explicit selection.
- **Check source** — Read the original instructions. Page markup and application routes change over time.

The candidate handles declarations, consent and final submission. Mark the job applied after receiving confirmation. Optional offline Playwright previews disable submission.

## Tests

On Windows, after setup, run the isolated browser smoke test.

```powershell
.\.venv\Scripts\python.exe test_review.py
```

The test uses a temporary database, synthetic profile, simulated employer page and mocked Chrome APIs. It checks profile persistence, email drafts, filters, bulk selection, editable fields and zero form submissions.

In a separate five-form experiment, **56 of 62 fields** matched expected values or files. The test loaded employer pages before disabling external traffic, used cached dropdown responses and included site-specific adapters. This measures coverage on those forms only. It does not verify server acceptance. The demo uses fictional data and shows the dashboard workflow.

## Privacy and deployment

This is a single-user desktop project. The Python service binds to 127.0.0.1. Keep it private. Anyone with access to the running local session may be able to read profile data. Job history, search cache and ranking skills are separate from encrypted profile data.

Public job sources may receive search terms and locations. Employer sites can autosave values or upload files immediately. Check the destination before approving anything. Follow each site's usage terms.

Share the clean source package. Keep databases, local keys, documents, cache files, models and browser profiles private. The Git allowlist excludes new files by default. Review changes before publishing.

A shared hosted service would need authentication, per-user data isolation, secure storage, HTTPS and a redesigned extension connection. The current extension expects a local server.

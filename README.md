# CodeDrop

A tiny, single-file code sharing app. Write code, create a URL, and share it.
HTML and CSS can be previewed, and JavaScript runs in a time-limited browser Worker. Other languages can be shared but are not executed.

## Run locally

```bash
python app.py
```

Open `http://localhost:10000`.

## Deploy on Render

1. Create a **Web Service** on [Render](https://render.com/) and connect this repository.
2. Select **Python 3** as the runtime.
3. Set the build command to `python -m compileall -q app.py` and the start command to `python app.py`.
4. Deploy. Render sets the `PORT` environment variable automatically.

No dependencies, database, or extra application files are needed.

## How sharing works

The code and selected language are compressed in the browser into the URL fragment (`/#...`), so the code is not sent to the app server and no database or persistent disk is required. Anyone with the link can read its code. The app accepts up to 1 MiB of UTF-8 code. Large snippets produce very long URLs, which some messaging services may refuse to send.

The runner is browser-only: HTML previews disable scripts and external network access; JavaScript runs in an isolated Worker with a three-second timeout and no network access. Submitted code is never executed on the Render server.

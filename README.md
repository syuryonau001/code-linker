# CodeDrop

A tiny, single-file code sharing app. Write code, create a URL, and share it.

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

The code and selected language are compressed into the URL itself. There is no server-side code storage, so links keep working as long as this app is deployed, and no database or persistent disk is required. Anyone with a link can read its code. The app accepts code up to 32 KB.

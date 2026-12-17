# Free public demo (no ML models, precomputed analysis)

**What this is.** Whisper and pyannote need about 8 GB of RAM, so a free host cannot run them. The public demo therefore runs in
`DEMO_MODE`: the 8 sample calls are recognised by the SHA-256 of their bytes and answered with the analysis the **real pipeline**
produced earlier on your PC (`backend/api/demo/demo_calls.json`). Any other file is refused with a clear message.
Dashboards, reports, teams and companies are the real code on real (seeded) data. Say this honestly in your README.

```
Visitor ──▶ Vercel (Next.js)  ──/api/* proxy──▶  Render (Django + SQLite, re-seeded at every start)
```
The proxy keeps the browser on ONE site, so the login cookies (SameSite=Lax) work.

## 1. Produce the precomputed analyses (once, on your PC)
1. `docker compose up -d`, log in as `agent_test` and press **Analyse this call** on each of the 8 samples. Wait until each is done.
2. `docker compose exec web python manage.py export_demo agent_test`
3. This writes `backend/api/demo/demo_calls.json`. Commit it. (If you ever change a file in `frontend/public/samples/`, repeat 1-3:
   the match is by file content.)

## 2. Backend on Render (free)
1. Push the repo to GitHub. Render: **New → Blueprint** → choose the repo (it reads `render.yaml`).
2. Set `DEMO_PASSWORD` (a public showcase password) and make `ALLOWED_HOSTS` equal to the host Render gives you.
3. Free services sleep after ~15 min idle; the first visit takes 30-60 s. SQLite is wiped on every restart and re-seeded, which is fine for a showcase.

## 3. Frontend on Vercel (free)
1. **Add New Project** → the same repo → **Root Directory: `frontend`**.
2. Environment variables:
   - `BACKEND_URL` = `https://agentsights-api.onrender.com` (your Render URL, no trailing slash)
   - `NEXT_PUBLIC_API_URL` = `/api`
   - `NEXT_PUBLIC_DEMO_MODE` = `1`
   - `NEXT_PUBLIC_DEMO_PASSWORD` = the same value as `DEMO_PASSWORD` (it is public on purpose)
3. Deploy. Open the Vercel URL, press a demo account button, log in.

## Limits to write in the README
- Real audio is not analysed on the public demo; run `docker compose up` locally for the full pipeline (Whisper, pyannote, LLM).
- Cold start of the free backend, data resets on restart, no real customer data anywhere.
- Never put the real `LLM_API_KEY` / `HF_TOKEN` on the demo: it does not need them.

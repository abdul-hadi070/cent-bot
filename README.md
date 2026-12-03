# CENT@CASA seat watcher (free, runs 24/7 without your laptop)

Checks the official CISIA CEnT-S calendar every minute and alerts your phone when:
- a CENT@CASA date has **available seats** (loud urgent alert 🚨), or
- a **new** CENT@CASA date is listed.

Calendar: https://testcisia.it/calendario.php?tolc=cents&lingua=inglese

How it works (all free):
- **ntfy app** on your phone receives the alerts (no VPN needed)
- **GitHub** runs the check (free & unlimited for PUBLIC repos)
- **cron-job.org** starts the check every minute

---

## Step 1 – ntfy app on your phone
1. Install **ntfy** (Play Store / App Store).
2. Tap **+**, make up a secret topic name that only you know (your name + random letters and numbers), server `ntfy.sh`, **Subscribe**.
3. Android: allow sound + "override Do Not Disturb", and turn off battery optimisation for ntfy.

## Step 2 – Put the bot on GitHub
1. Sign up at github.com.
2. **+ → New repository** → name `cent-bot` → choose **Public** → **Create**.
   (Public = unlimited free runs. Your topic name stays hidden in Secrets.)
3. Click **uploading an existing file** and drag in: `cent_bot.py`, `requirements.txt`, `README.md` → **Commit**.
4. **Add file → Create new file** → name it exactly `.github/workflows/check.yml`
   → paste the contents of that file from the zip → **Commit**.
5. **Settings → Secrets and variables → Actions → New repository secret**
   Name `NTFY_TOPIC`, value = your topic name.
6. **Settings → Actions → General → Workflow permissions → Read and write** → Save.
7. **Actions** tab → "Check CENT@CASA seats" → **Run workflow**. Wait ~1 min for a green ✓.
   (The first run only records the current dates. To test alerts, see "Test" below.)

## Step 3 – Make a GitHub key for cron-job.org
1. GitHub → your profile picture → **Settings → Developer settings →
   Personal access tokens → Fine-grained tokens → Generate new token**.
2. Name: `cron`. Expiration: 90 days (or longer).
3. **Repository access → Only select repositories → cent-bot**.
4. **Permissions → Repository permissions → Actions → Read and write**.
5. **Generate token** and copy it (starts with `github_pat_`). Keep it private.

## Step 4 – cron-job.org (every minute)
1. Sign up at **cron-job.org** (free) → **Create cronjob**.
2. **URL** (replace YOUR-USERNAME):
   `https://api.github.com/repos/YOUR-USERNAME/cent-bot/actions/workflows/check.yml/dispatches`
3. **Execution schedule:** Every **1** minute.
4. Open the **Advanced** tab:
   - **Request method:** POST
   - **Headers** (add three):
     - `Authorization` = `Bearer github_pat_xxx...` (your token)
     - `Accept` = `application/vnd.github+json`
     - `X-GitHub-Api-Version` = `2022-11-28`
   - **Request body:** `{"ref":"main"}`
5. Click **Test run**. Status **204** = working.
6. **Create**. Check GitHub's **Actions** tab – a new run should appear every minute.

## Test that alerts reach your phone
Easiest: on your phone, open `https://ntfy.sh/YOUR-TOPIC` in a browser,
type a message and send it – your ntfy app should ring.

---

## Optional: run on your PC instead
Edit `start_windows.bat` (put your topic after `NTFY_TOPIC=`), then double-click it.

## Options (environment variables / secrets)
- `INCLUDE_UNI=1` – also alert for in-person CENT@UNI sessions.
- `TELEGRAM_TOKEN` + `TELEGRAM_CHAT_ID` – also send to Telegram.

## Notes
- Seats go fast: when the alert comes, book immediately in your CISIA account.
- If the Actions log says "no sessions parsed", CISIA changed the page layout.
- If cron-job.org shows 401/403: the token expired or lacks Actions: Read and write.
- If it shows 404: check your username / repo name / that check.yml exists.

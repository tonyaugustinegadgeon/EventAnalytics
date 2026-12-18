# Log Search

Find every log event for one user on one date and get an Excel report. Everything runs
on GitHub, so there is nothing to install on your computer.

## How to use

1. Open the **Actions** tab of this repo.
2. Click **Log Search** in the left sidebar, then the **Run workflow** dropdown on the right.
3. Fill in the form:
   | Field | What to enter |
   |---|---|
   | Environment | `qa` or `prod` (dropdown) |
   | Log date | `dd/mm/yyyy`, for example `17/12/2026` |
   | User ID | The user's ID, for example `c420b755-6018-4bdf-a297-6def969e8e3f`. No quotes needed. |
4. Click the green **Run workflow** button.
5. Click the new run that appears and wait for the green tick (usually a few minutes).
6. Scroll to **Artifacts** at the bottom of the run page and download `log-results-...`.
7. Unzip it. It contains:
   - `results.xlsx`: one sheet per device, with each distinct event listed once
   - `search_results.txt`: every matching log line

A short summary (files scanned, matching events, devices found) also appears at the top of
the run page.

> Results are deleted automatically after **7 days**. Download what you need before then.

## Troubleshooting

| Problem | What to do |
|---|---|
| No **Run workflow** button | You need **Write** access to the repo. Ask the repo admin. |
| Red cross on "Validate inputs" | The date or user ID is in the wrong format. Use `dd/mm/yyyy` and a full user ID. |
| Red cross on "Download logs from S3" | No logs exist for that date and environment, or the AWS secrets are wrong or expired. Tell the admin. |
| Green tick but 0 matching events | The user had no activity that day, or the ID or environment is wrong. Double-check both. |
| Other errors | Open the red step, copy the error text and send it to the admin. |

## Admin setup (one time)

1. Keep this repo **private**: it handles log data.
2. Add these under **Settings > Secrets and variables > Actions > New repository secret**:

   | Secret | Value |
   |---|---|
   | `AWS_ACCESS_KEY_ID_QA` | QA access key ID |
   | `AWS_SECRET_ACCESS_KEY_QA` | QA secret access key |
   | `S3_BUCKET_QA` | QA bucket name |
   | `AWS_ACCESS_KEY_ID_PROD` | Prod access key ID |
   | `AWS_SECRET_ACCESS_KEY_PROD` | Prod secret access key |
   | `S3_BUCKET_PROD` | Prod bucket name |

3. Optional: if the buckets are not in `us-east-1`, add a **Variable** (same page, Variables tab)
   named `AWS_REGION` with the correct region, for example `ap-south-1`.
4. Give teammates **Write** access under **Settings > Collaborators** so they can run the
   workflow and download results.

## Security notes

- Use IAM keys with **read-only** access to the log buckets only.
- Rotate the keys if they were ever shared in chat, email or a file.
- Never commit keys to the repo. They belong only in repository secrets.
- Anyone with Write access can run the workflow and read the results, so only add people
  who are allowed to see these logs.

## How it works

The workflow downloads that day's logs from S3
(`raw/app/year=YYYY/month=MM/day=DD/`), runs `python.py` to filter them by user ID and build
the report, then uploads the `output/` folder as a downloadable artifact.

| File | Purpose |
|---|---|
| `.github/workflows/log-search.yml` | The workflow and its input form |
| `python.py` | Searches the logs and builds `results.xlsx` and `search_results.txt` |

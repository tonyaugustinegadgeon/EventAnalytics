# Log Search

Find every log event for one user on one date and get an Excel report. Everything runs
on GitHub, so there is nothing to install on your computer.

## How to use

1. Open the **Actions** tab of this repo.
2. Click **Log Search** in the left sidebar, then the **Run workflow** dropdown on the right.
3. Fill in the form (each field has an example under it):
   | Field | What to enter |
   |---|---|
   | Environment | `QA` or `PROD` |
   | Date | `dd/mm/yyyy` in **India time**, e.g. `18/12/2026`. **Leave blank for today.** |
   | User ID | The user's ID. No quotes needed. |
4. Click the green **Run workflow** button, then open the new run that appears.
5. Watch the progress: the log shows STEP 1 to 4 with file counts and percentages.
6. When it finishes, scroll to **Artifacts** at the bottom and download `log-results-...`:
   - `results.xlsx`: one sheet per device
   - `search_results.txt`: every matching log line

The run page shows a summary at the top, with a green tick and the number of events found,
or a red message that explains what went wrong and what to do.

> Dates are treated as India time (IST). Times inside the report are in UTC.
> Results are deleted automatically after **7 days**.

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

3. The bucket region is detected automatically. Only if that ever fails, add a **Variable**
   (same page, Variables tab) named `AWS_REGION`, for example `ap-south-1`.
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

# Log Search (GitHub Actions)

Search app logs for one user on one date and get an Excel report.

## How to use (everyone)
1. Open the repo's **Actions** tab -> **Log Search** -> **Run workflow**.
2. Choose environment (qa / prod), type the date (dd/mm/yyyy) and the user ID (no quotes).
3. Click **Run workflow**, wait for the run to finish (green tick).
4. Open the run, scroll to **Artifacts** and download `log-results-...`. It contains
   `results.xlsx` and `search_results.txt`. Artifacts are deleted after 7 days.

## One-time setup (admin)
1. Create a **private** GitHub repo and upload everything in this folder
   (keep the `.github/workflows/` path).
2. Repo -> Settings -> Secrets and variables -> Actions -> **New repository secret**. Add:
   - `AWS_ACCESS_KEY_ID_QA`, `AWS_SECRET_ACCESS_KEY_QA`, `S3_BUCKET_QA`
   - `AWS_ACCESS_KEY_ID_PROD`, `AWS_SECRET_ACCESS_KEY_PROD`, `S3_BUCKET_PROD`
3. Optional: Settings -> Variables -> add `AWS_REGION` (default is `us-east-1`).
4. Give teammates **Write** access (they can run workflows and download results).

## Security notes
- Use IAM keys with **read-only** access to the log buckets, and rotate any keys that were
  ever shared in chat or files.
- Never commit keys to the repo. Anyone with Write access can run the workflow and read
  the results, so only add people who are allowed to see these logs.

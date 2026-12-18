# Log Search

Get every log event for one user on one day as an Excel report. It runs on GitHub, so
there is nothing to install.

**Bookmark this link:** https://github.com/tonyaugustinegadgeon/EventAnalytics/actions/workflows/log-search.yml

---

## First time here? (one time only)

1. **Create a free GitHub account** at https://github.com/signup (skip if you have one).
   GitHub may ask you to set up two-step sign-in. Follow its prompts.
2. **Send your GitHub username** to the repo owner (`tonyaugustinegadgeon`) and ask for access.
3. **Accept the invitation** in the email GitHub sends you.
4. **Bookmark the link above.** Next time, skip straight to "Run a search".

## Run a search

1. Open the bookmarked link and click the **Run workflow** dropdown on the right.
2. Fill in the form:

   | Field | What to choose or enter |
   |---|---|
   | Environment | `QA` or `PROD` |
   | Account email | The email (username) of the account to search |
   | Account password | The password of that account (see the warning below) |
   | Day | `Today`, `Yesterday` or `Custom date` (India date) |
   | Custom date | Only if Day is Custom date. Type it as `dd/mm/yyyy`, e.g. `18/12/2026` |

   The tool logs in with that email and password, finds the account's user ID by itself,
   and searches the logs for it. You do not need to know the user ID.

   > **Note: the password is visible.** What you type in this form can be seen by anyone
   > with access to this repo, and it is kept with the run. The tool hides the password in
   > the run log, but not in the form or the run details. Only use it with accounts you are
   > allowed to share with the people who have access to this repo.

3. Click the green **Run workflow** button, wait a moment, then click the new run at the top
   of the list.
4. Watch the progress. The log shows STEP 1 to 5 (account lookup, file check, download, search, done) with file counts and percentages.
5. When it finishes, open the **Summary** page of the run and click the download link at the
   bottom. You get a zip with:
   - `results.xlsx`: the Excel report (see below)
   - `search_results.txt`: every matching log line, as it appears in the logs

### What is in results.xlsx

| Sheet | What it shows |
|---|---|
| **Summary** | Environment, user ID, date searched, total events, first and last event time, events per device and per event type |
| **All Events** | Every event from every device in one list, oldest first, so you can follow the user's whole journey |
| **One sheet per device model** | The same events for just that model, oldest first |

Every event is its own row, with no merging of repeats. Each row shows the time in India time
(IST) and UTC, the device model and ID, platform, OS and app version, subscription, screen,
event type and details. An **Alert Message** column appears only if the logs contain messages.
The header row stays in place when you scroll and has filters you can use.

Good to know:
- Dates are India time. Times inside the report are in UTC.
- Results are deleted after **7 days**, so download what you need.
- The Summary shows a green tick and the number of events found, or a red message that says
  what went wrong and what to do.

## If something goes wrong

| What you see | What to do |
|---|---|
| No **Run workflow** button | You need access. Ask the repo owner. |
| "Login failed" | The email or password was not accepted. Check both, and that it is a QA account when QA is selected. |
| "Lookup not available" (PROD) | The PROD login addresses are not set up yet. Ask the repo owner. |
| Red message "Invalid email" or "date" | Fix the value as the message says and run again. |
| "No logs found" | Check QA vs PROD and the date. Very recent logs may not have arrived yet. |
| "No matching events" (warning) | The account had no activity that day, or the account, environment or date is wrong. |
| "AWS ..." errors | Tell the repo owner. The message says which key or permission is the problem. |
| Anything else | Copy the red error text and send it to the repo owner. |

---

<details>
<summary><b>Admin setup (repo owner only)</b></summary>

1. Keep this repo **private**.
2. Add under **Settings > Secrets and variables > Actions > New repository secret**:

   | Secret | Value |
   |---|---|
   | `AWS_ACCESS_KEY_ID_QA` | QA access key ID |
   | `AWS_SECRET_ACCESS_KEY_QA` | QA secret access key |
   | `S3_BUCKET_QA` | QA bucket name |
   | `AWS_ACCESS_KEY_ID_PROD` | Prod access key ID |
   | `AWS_SECRET_ACCESS_KEY_PROD` | Prod secret access key |
   | `S3_BUCKET_PROD` | Prod bucket name |

3. **Account lookup addresses.** QA works out of the box (it uses the QA login and user addresses).
   For PROD, add these **Variables** (Variables tab): `LOGIN_URL_PROD` and `USER_URL_PROD`.
   To change the QA addresses, add `LOGIN_URL_QA` and `USER_URL_QA`.
4. The bucket region is detected automatically. Only if that fails, add a **Variable**
   named `AWS_REGION` (for example `ap-south-1`).
5. Invite teammates under **Settings > Collaborators** with **Write** access.

**Security**
- Use IAM keys with read-only access to the log buckets only, and rotate any keys that were
  ever shared in chat, email or a file.
- Write access also allows editing the workflow file, which could expose the AWS secrets.
  Only invite people you trust with the logs, and consider restricting the PROD secrets to
  the `main` branch (GitHub Environments / branch protection, depending on your plan).

**How it works:** the workflow first logs in with the email and password and reads every ID inside the login token and the user details. It downloads that day's logs from S3
(`raw/app/year=YYYY/month=MM/day=DD/`, plus the previous folder to cover India time),
runs `python.py` to keep only the account's events for the chosen India date, and
uploads `results.xlsx` and `search_results.txt` as a download.

</details>

"""
Log Search Tool

Folder Structure

python.py
input/
output/

USER_ID is asked for by run.command (or edit the default below).
"""
#QA
#"email": "qa1981@yopmail.com", "id": "cf7c2ec6-1fa6-4224-84a7-3d88ad9d5179",
#"email": "quilt@yopmail.com","id": "9ef6403d-8036-4baa-86b5-b675a70dd9a2",
#"email": "cc@cc.cc","id": "ecc461f6-a9df-4329-8ab6-453de37fb223",



#Prod
#"email": "alex.paul.arotha.ext@svpworldwide.com", "id": "ac1d3b3a-492b-4220-9157-08cfd358391e",
#"email": "aa@aa.aa", "id": "4262d4d1-9b3d-4002-b282-1becc3c1ae74",
#"email": "te@te.com", "id": "fb041b25-8aa2-402a-8a75-cd8326d74a39",
#"email": "qw@qw.qw", "id": "29a2cfaf-d668-45cc-8d76-ca8e082e2972",
#"email": "alextest@prod.com", "id": "ab8a3059-84e1-4c0a-9ddf-b9670f1bffdc",
# "email": "alexqa@prod.com","id": "8c0a1d6c-fd45-4630-bdde-aa2e5dbd4b08",
#"email": "tony1@prod.com", "id": "92b27743-026b-4240-970a-67c63ce04ce9",
#"email": "tony@prod.com",   "id": "756ce8e9-bdc2-4d1f-aa65-16d5cac6b6e6",
# "email": "alex@prod.com", "id": "9e7aee62-0c54-4123-9650-a8c552c07c0c",
#"email": "testuse5@qa.com", "id": "3dd25e46-4904-4453-8ff0-5fd537747f9f",
# "email": "testuse6@qa.com","id": "c420b755-6018-4bdf-a297-6def969e8e3f",
       
   
   
import os
USER_ID = os.environ.get("USER_ID", "c420b755-6018-4bdf-a297-6def969e8e3f")  # run.command asks for this
# Several candidate IDs can be given (comma separated) in USER_IDS; any of them matches.
USER_IDS = [x.strip().lower() for x in os.environ.get("USER_IDS", "").split(",") if x.strip()] or [USER_ID.lower()]
matched_ids = set()

import re
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# ----------------------------------------------------
# Settings (the GitHub workflow / run.command set these)
#   FILTER_IST_DATE : dd/mm/yyyy in India time. When set, only events that
#                     fall on that India date are kept. Empty = keep all.
#   ENVIRONMENT     : shown on the Summary sheet (QA / PROD)
# ----------------------------------------------------

FILTER_IST_DATE = os.environ.get("FILTER_IST_DATE", "").strip()
ENVIRONMENT_NAME = os.environ.get("ENVIRONMENT", "").strip()
IST = timezone(timedelta(hours=5, minutes=30))

_TS = re.compile(
    r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})?$"
)


def parse_ts(ts):
    """Return a timezone-aware datetime for an ISO timestamp, or None if unreadable."""
    m = _TS.match(str(ts).strip())
    if not m:
        return None
    day, clock, frac, tz = m.groups()
    frac = (frac or "0")[:6].ljust(6, "0")
    if tz in (None, "Z"):
        tz = "+00:00"
    try:
        return datetime.fromisoformat(f"{day}T{clock}.{frac}{tz}")
    except ValueError:
        return None


def to_ist_date(ts):
    """India date (dd/mm/yyyy) of an ISO timestamp, or None if unreadable."""
    moment = parse_ts(ts)
    return moment.astimezone(IST).strftime("%d/%m/%Y") if moment else None


# ----------------------------------------------------
# Setup
# ----------------------------------------------------

BASE_DIR = Path(__file__).parent

INPUT_FOLDER = BASE_DIR / "input"
OUTPUT_FOLDER = BASE_DIR / "output"

OUTPUT_FOLDER.mkdir(exist_ok=True)

TXT_OUTPUT_FILE = OUTPUT_FOLDER / "search_results.txt"
XLSX_OUTPUT_FILE = OUTPUT_FOLDER / "results.xlsx"

matches = 0
files_scanned = 0
outside_date = 0
unreadable_ts = 0
total_files = sum(len(f) for _, _, f in os.walk(INPUT_FOLDER))
next_report = 0.1

events = []  # every matching event, one entry per log line

IGNORE_KEYS = {"alert_message", "message", "description"}

# ----------------------------------------------------
# Search Files
# ----------------------------------------------------

with open(TXT_OUTPUT_FILE, "w", encoding="utf-8") as txt_output:

    txt_output.write("=" * 80 + "\n")
    txt_output.write("Log Search Results\n")
    txt_output.write("=" * 80 + "\n\n")

    txt_output.write(f"User ID(s) searched : {', '.join(USER_IDS)}\n\n")

    print(f"Scanning {total_files} log files...", flush=True)

    for root, dirs, files in os.walk(INPUT_FOLDER):

        for filename in sorted(files):

            filepath = os.path.join(root, filename)
            files_scanned += 1

            if total_files and files_scanned / total_files >= next_report:
                print(
                    f"  Scanned {files_scanned} of {total_files} files "
                    f"({files_scanned * 100 // total_files}%)",
                    flush=True
                )
                next_report += 0.1

            try:

                with open(
                    filepath,
                    "r",
                    encoding="utf-8",
                    errors="ignore"
                ) as file:

                    for line_number, line in enumerate(file, start=1):

                        low = line.lower()
                        if not any(u in low for u in USER_IDS):
                            continue

                        try:

                            event = json.loads(line)

                            identity = event.get("identity", {})
                            context = event.get("context", {})
                            payload = event.get("event_payload", {}) or {}

                            found_id = str(identity.get("user_id", "")).lower()
                            if found_id not in USER_IDS:
                                continue
                            matched_ids.add(found_id)

                            if FILTER_IST_DATE:
                                ist_date = to_ist_date(event.get("event_ts", ""))
                                if ist_date is None:
                                    unreadable_ts += 1
                                elif ist_date != FILTER_IST_DATE:
                                    outside_date += 1
                                    continue

                            matches += 1

                            txt_output.write(f"File : {filepath}\n")
                            txt_output.write(f"Line : {line_number}\n")
                            txt_output.write(line.rstrip())
                            txt_output.write("\n")
                            txt_output.write("-" * 80)
                            txt_output.write("\n")

                            event_type = event.get("event_type", "")
                            if not event_type:
                                continue

                            raw_ts = event.get("event_ts", "")

                            # Details: every key/value in the payload except message fields,
                            # e.g. "source_screen: Home, destination_screen: Crafting"
                            pairs = []
                            for key, value in payload.items():
                                if key in IGNORE_KEYS or value is None:
                                    continue
                                value_str = str(value).strip()
                                if value_str:
                                    pairs.append(f"{key}: {value_str}")

                            message = payload.get("alert_message", payload.get("message", ""))

                            events.append({
                                "utc": parse_ts(raw_ts),
                                "raw_ts": str(raw_ts),
                                "device_model": context.get("device_model", "Unknown Device"),
                                "device_id": identity.get("device_id", ""),
                                "platform": context.get("platform", ""),
                                "os_version": context.get("os_version", ""),
                                "app_version": context.get("app_version", ""),
                                "subscription_tier": context.get("subscription_tier", ""),
                                "screen_name": context.get("screen_name", ""),
                                "event_type": event_type,
                                "details": ", ".join(pairs),
                                "message": "" if message is None else str(message),
                                "order": (filepath, line_number),
                            })

                        except Exception:
                            pass

            except Exception:
                pass

    txt_output.write("\n")
    txt_output.write("=" * 80 + "\n")
    txt_output.write(f"Files scanned : {files_scanned}\n")
    txt_output.write(f"Matches found : {matches}\n")

# ----------------------------------------------------
# Sort every event by time (oldest first); unreadable times go last
# ----------------------------------------------------

_MIN = datetime.min.replace(tzinfo=timezone.utc)

events.sort(key=lambda e: (e["utc"] is None, e["utc"] or _MIN, e["order"]))


def ist_naive(e):
    return e["utc"].astimezone(IST).replace(tzinfo=None) if e["utc"] else None


def utc_naive(e):
    return e["utc"].replace(tzinfo=None) if e["utc"] else None


# ----------------------------------------------------
# Excel Workbook
# ----------------------------------------------------

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
DATE_FORMAT = "dd-mmm-yyyy hh:mm:ss.000"

HAS_MESSAGE = any(e["message"].strip() for e in events)

# (header, value function, column width)
COLUMNS = [
    ("#", None, 6),
    ("Date & Time (IST)", lambda e: ist_naive(e), 26),
    ("Date & Time (UTC)", lambda e: utc_naive(e) or e["raw_ts"], 26),
    ("Device Model", lambda e: e["device_model"], 22),
    ("Device ID", lambda e: e["device_id"], 24),
    ("Platform", lambda e: e["platform"], 10),
    ("OS Version", lambda e: e["os_version"], 11),
    ("App Version", lambda e: e["app_version"], 12),
    ("Subscription", lambda e: e["subscription_tier"], 13),
    ("Screen", lambda e: e["screen_name"], 28),
    ("Event Type", lambda e: e["event_type"], 40),
    ("Details", lambda e: e["details"], 55),
]
if HAS_MESSAGE:
    COLUMNS.append(("Alert Message", lambda e: e["message"], 40))


def safe_sheet_name(name, used):
    cleaned = re.sub(r"[\\/*\[\]:?]", "_", str(name)).strip() or "Unknown"
    cleaned = cleaned[:31]
    candidate, n = cleaned, 2
    while candidate.lower() in used:
        suffix = f" ({n})"
        candidate = cleaned[:31 - len(suffix)] + suffix
        n += 1
    used.add(candidate.lower())
    return candidate


def write_events_sheet(ws, rows):
    ws.append([c[0] for c in COLUMNS])
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(vertical="center", wrap_text=True)

    for index, e in enumerate(rows, start=1):
        ws.append([index if c[1] is None else c[1](e) for c in COLUMNS])

    for col_index, (header, _, width) in enumerate(COLUMNS, start=1):
        letter = get_column_letter(col_index)
        ws.column_dimensions[letter].width = width
        for row in ws.iter_rows(min_row=2, min_col=col_index, max_col=col_index):
            cell = row[0]
            cell.alignment = Alignment(vertical="top", wrap_text=(header == "Details"))
            if header.startswith("Date & Time") and isinstance(cell.value, datetime):
                cell.number_format = DATE_FORMAT

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def fmt_ist(e):
    return ist_naive(e).strftime("%d-%b-%Y %H:%M:%S") if e["utc"] else "n/a"


def add_table(ws, title, headers, rows):
    ws.append([])
    ws.append([title])
    ws.cell(row=ws.max_row, column=1).font = Font(bold=True, size=12)
    ws.append(headers)
    for cell in ws[ws.max_row]:
        if cell.value is not None:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
    for r in rows:
        ws.append(r)


wb = Workbook()
summary = wb.active
summary.title = "Summary"

used_names = {"summary"}

if not events:
    summary.append(["Log Search Summary"])
    summary["A1"].font = Font(bold=True, size=14)
    summary.append([])
    summary.append(["User ID(s) searched", ", ".join(USER_IDS)])
    summary.append(["No matching events found"])
else:
    by_device = defaultdict(list)
    for e in events:
        by_device[e["device_model"]].append(e)

    timed = [e for e in events if e["utc"]]

    summary.append(["Log Search Summary"])
    summary["A1"].font = Font(bold=True, size=14)
    summary.append([])
    info = [
        ("Environment", ENVIRONMENT_NAME or "n/a"),
        ("User ID that matched", ", ".join(sorted(matched_ids)) or "none"),
        ("India date searched", FILTER_IST_DATE or "All dates in the downloaded logs"),
        ("Report created (IST)", datetime.now(IST).strftime("%d-%b-%Y %H:%M:%S")),
        ("Total events", len(events)),
        ("Devices (models)", len(by_device)),
        ("First event (IST)", fmt_ist(timed[0]) if timed else "n/a"),
        ("Last event (IST)", fmt_ist(timed[-1]) if timed else "n/a"),
    ]
    if FILTER_IST_DATE:
        info.append(("Events skipped (other India date)", outside_date))
    if unreadable_ts:
        info.append(("Events with unreadable time (shown last)", unreadable_ts))
    for label, value in info:
        summary.append([label, value])
        summary.cell(row=summary.max_row, column=1).font = Font(bold=True)
    summary.append([])
    summary.append(["Times are shown in India time (IST) and UTC. Sheets are sorted oldest first."])

    device_rows = []
    for model, rows in sorted(
        by_device.items(),
        key=lambda kv: (kv[1][0]["utc"] is None, kv[1][0]["utc"] or _MIN)
    ):
        device_rows.append([
            model,
            len(rows),
            fmt_ist(rows[0]),
            fmt_ist(rows[-1]),
        ])
    add_table(summary, "Events by device", ["Device Model", "Events", "First (IST)", "Last (IST)"], device_rows)

    type_counts = Counter(e["event_type"] for e in events)
    type_rows = [[t, n] for t, n in sorted(type_counts.items(), key=lambda kv: (-kv[1], kv[0]))]
    add_table(summary, "Events by type", ["Event Type", "Count"], type_rows)

    summary.column_dimensions["A"].width = 42
    summary.column_dimensions["B"].width = 44
    summary.column_dimensions["C"].width = 24
    summary.column_dimensions["D"].width = 24

    # All devices together, in time order (the user's whole journey)
    ws_all = wb.create_sheet(safe_sheet_name("All Events", used_names))
    write_events_sheet(ws_all, events)

    # One sheet per device model
    for model, rows in sorted(
        by_device.items(),
        key=lambda kv: (kv[1][0]["utc"] is None, kv[1][0]["utc"] or _MIN)
    ):
        ws = wb.create_sheet(safe_sheet_name(model, used_names))
        write_events_sheet(ws, rows)

wb.save(XLSX_OUTPUT_FILE)

# ----------------------------------------------------
# Summary
# ----------------------------------------------------

print()
print("Search Complete")
print(f"Files scanned       : {files_scanned}")
print(f"Matching events     : {matches}")
print(f"Unique event types  : {len(set(e['event_type'] for e in events))}")
print(f"Device models found : {len(set(e['device_model'] for e in events))}")
if matched_ids:
    print(f"User ID matched     : {', '.join(sorted(matched_ids))}")
if FILTER_IST_DATE:
    print(f"India date filter   : {FILTER_IST_DATE}")
    print(f"Skipped (other date): {outside_date}")
    if unreadable_ts:
        print(f"Kept, unreadable time: {unreadable_ts}")
print()
print(f"TXT Report   : {TXT_OUTPUT_FILE}")
print(f"Excel Report : {XLSX_OUTPUT_FILE}")

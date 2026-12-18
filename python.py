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

import os
import re
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from collections import defaultdict
from openpyxl import Workbook
from openpyxl.utils import get_column_letter

# ----------------------------------------------------
# Optional date filter (used by the GitHub workflow)
# FILTER_IST_DATE = dd/mm/yyyy in India time. When set, only events whose
# timestamp falls on that India date are kept. When empty, nothing is filtered.
# ----------------------------------------------------

FILTER_IST_DATE = os.environ.get("FILTER_IST_DATE", "").strip()
IST = timezone(timedelta(hours=5, minutes=30))

_TS = re.compile(
    r"^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})?$"
)


def to_ist_date(ts):
    """Return the India date (dd/mm/yyyy) of an ISO timestamp, or None if unreadable."""
    m = _TS.match(str(ts).strip())
    if not m:
        return None
    day, clock, frac, tz = m.groups()
    frac = (frac or "0")[:6].ljust(6, "0")
    if tz in (None, "Z"):
        tz = "+00:00"
    try:
        moment = datetime.fromisoformat(f"{day}T{clock}.{frac}{tz}")
    except ValueError:
        return None
    return moment.astimezone(IST).strftime("%d/%m/%Y")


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

# device_model -> {(event_type, alert_event_type) -> event_details}
device_data = defaultdict(dict)

# device_model -> metadata
device_metadata = {}

# ----------------------------------------------------
# Search Files
# ----------------------------------------------------

with open(TXT_OUTPUT_FILE, "w", encoding="utf-8") as txt_output:

    txt_output.write("=" * 80 + "\n")
    txt_output.write("Log Search Results\n")
    txt_output.write("=" * 80 + "\n\n")

    txt_output.write(f"User ID : {USER_ID}\n\n")

    print(f"Scanning {total_files} log files...", flush=True)

    for root, dirs, files in os.walk(INPUT_FOLDER):

        for filename in files:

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

                        if USER_ID not in line:
                            continue

                        try:

                            event = json.loads(line)

                            identity = event.get("identity", {})
                            context = event.get("context", {})
                            payload = event.get("event_payload", {})

                            user_id = identity.get(
                                "user_id",
                                ""
                            )

                            if user_id != USER_ID:
                                continue

                            if FILTER_IST_DATE:
                                ist_date = to_ist_date(event.get("event_ts", ""))
                                if ist_date is None:
                                    unreadable_ts += 1
                                elif ist_date != FILTER_IST_DATE:
                                    outside_date += 1
                                    continue

                            matches += 1

                            txt_output.write(
                                f"File : {filepath}\n"
                            )
                            txt_output.write(
                                f"Line : {line_number}\n"
                            )
                            txt_output.write(
                                line.rstrip()
                            )
                            txt_output.write("\n")
                            txt_output.write(
                                "-" * 80
                            )
                            txt_output.write("\n")

                            event_type = event.get(
                                "event_type",
                                ""
                            )

                            if not event_type:
                                continue

                            event_ts = event.get(
                                "event_ts",
                                ""
                            )

                            device_model = context.get(
                                "device_model",
                                "Unknown Device"
                            )

                            platform = context.get(
                                "platform",
                                ""
                            )

                            os_version = context.get(
                                "os_version",
                                ""
                            )

                            # --------------------------------
                            # Alert/Event Type
                            # Combine ALL key/value pairs found
                            # in the payload (excluding message
                            # fields) into a single string, e.g.:
                            # "fabric_id: 1, fabric_name: Reinforced straight stitch C"
                            # --------------------------------

                            alert_event_type = ""

                            if payload:

                                ignore_keys = {
                                    "alert_message",
                                    "message",
                                    "description"
                                }

                                pairs = []

                                for key, value in payload.items():

                                    if key in ignore_keys:
                                        continue

                                    if value is None:
                                        continue

                                    value_str = str(value).strip()

                                    if not value_str:
                                        continue

                                    pairs.append(f"{key}: {value_str}")

                                alert_event_type = ", ".join(pairs)

                            alert_message = str(
                                payload.get(
                                    "alert_message",
                                    payload.get(
                                        "message",
                                        ""
                                    )
                                )
                            )

                            # Store metadata
                            device_metadata[device_model] = {
                                "platform": platform,
                                "os_version": os_version
                            }

                            # Keep only first occurrence of each
                            # unique (event_type, alert_event_type)
                            # combination
                            dedup_key = (event_type, alert_event_type)

                            if (
                                dedup_key
                                not in device_data[device_model]
                            ):

                                device_data[
                                    device_model
                                ][dedup_key] = {

                                    "event_ts": event_ts,
                                    "event_type": event_type,
                                    "alert_event_type": alert_event_type,
                                    "alert_message": alert_message
                                }

                        except Exception:
                            pass

            except Exception:
                pass

    txt_output.write("\n")
    txt_output.write("=" * 80 + "\n")
    txt_output.write(
        f"Files scanned : {files_scanned}\n"
    )
    txt_output.write(
        f"Matches found : {matches}\n"
    )

# ----------------------------------------------------
# Create Excel Workbook
# ----------------------------------------------------

wb = Workbook()

default_sheet = wb.active
wb.remove(default_sheet)

for device_model, events in device_data.items():

    sheet_name = (
        device_model
        .replace("/", "_")
        .replace("\\", "_")
        .replace("*", "_")
        .replace("[", "_")
        .replace("]", "_")
        .replace(":", "_")
        .replace("?", "_")
    )[:31]

    ws = wb.create_sheet(title=sheet_name)

    headers = [
        "Serial Number",
        "Device Model",
        "Platform",
        "OS Version",
        "Event Timestamp",
        "Event Type",
        "Alert/Event Type",
        "Alert Message"
    ]

    ws.append(headers)

    platform = device_metadata[device_model]["platform"]
    os_version = device_metadata[device_model]["os_version"]

    # Sort by event_type, then by alert_event_type so that
    # rows sharing the same event_type stay grouped together
    sorted_events = sorted(
        events.values(),
        key=lambda x: (x["event_type"], x["alert_event_type"])
    )

    for index, event in enumerate(
        sorted_events,
        start=1
    ):

        ws.append(
            [
                index,
                device_model,
                platform,
                os_version,
                event["event_ts"],
                event["event_type"],
                event["alert_event_type"],
                event["alert_message"]
            ]
        )

    # Auto-size columns

    for column in ws.columns:

        max_length = 0

        column_letter = get_column_letter(
            column[0].column
        )

        for cell in column:

            try:
                max_length = max(
                    max_length,
                    len(str(cell.value))
                )
            except Exception:
                pass

        ws.column_dimensions[
            column_letter
        ].width = min(max_length + 5, 100)

# Workbook with no results

if len(wb.sheetnames) == 0:

    ws = wb.create_sheet("No Results")

    ws.append(
        [
            "No matching events found"
        ]
    )

wb.save(XLSX_OUTPUT_FILE)

# ----------------------------------------------------
# Summary
# ----------------------------------------------------

total_unique_events = sum(
    len(events)
    for events in device_data.values()
)

print()
print("Search Complete")
print(f"Files scanned       : {files_scanned}")
print(f"Matching events     : {matches}")
print(f"Unique event types  : {total_unique_events}")
print(f"Device models found : {len(device_data)}")
if FILTER_IST_DATE:
    print(f"India date filter   : {FILTER_IST_DATE}")
    print(f"Skipped (other date): {outside_date}")
    if unreadable_ts:
        print(f"Kept, unreadable time: {unreadable_ts}")
print()
print(f"TXT Report   : {TXT_OUTPUT_FILE}")
print(f"Excel Report : {XLSX_OUTPUT_FILE}")
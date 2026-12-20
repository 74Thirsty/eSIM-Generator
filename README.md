# eSIM-Generator
eSIM Test IMEI Generator (README)
A Python tkinter desktop app that generates syntactically valid (Luhn-checked) 15-digit IMEI test fixtures using an eSIM-compatible device dropdown, verified 8-digit Type Allocation Codes (TACs), and optional .env or .dmv imports.
> Important: The script generates the 6-digit serial and 1-digit Luhn check digit. It does not invent or verify GSMA TAC allocations, and it cannot provision devices, generate EIDs, or bypass carrier/EIR checks.
> 
Features
 * eSIM-only dropdown: Filters device entries to esim: True so non-eSIM devices don't appear in the selector.
 * TAC validation: Blocks generation unless you enter (or load) an 8-digit numeric TAC.
 * .env support: Auto-loads .env on startup (if present), plus Load .env and Save .env Template buttons.
 * .dmv support: Load .DMV button to import custom model/TAC lists using |, ,, \t, =, or : delimiters.
 * Deduplication & export: Generates up to 5,000 unique IMEIs per run, displays them in a table, and supports Copy IMEIs, Export CSV, and Export JSON.
Requirements
 * Python 3.10+
 * Standard library only (csv, json, random, re, pathlib, tkinter). On some Linux distros you may need the system Tk package (e.g., python3-tk).
Quick Start
 * Save the script as imei_gui.py.
 * Make sure line 1 is lowercase import csv.
 * Run it:
   python3 imei_gui.py

Using .env
Click Save .env Template to write a starter file, or create .env next to the script:

```text
DEFAULT_COUNT=25
DEFAULT_REGION=Global/US
TAC_IPHONE_15=
TAC_IPHONE_16_PRO=
TAC_GALAXY_S25=
TAC_PIXEL_9_PRO=
```

 * DEFAULT_COUNT: Sets the initial spinbox count if between 1 and 5000.

 * DEFAULT_REGION: Applied when matching or adding TAC_* entries.
   
 * TAC_<MODEL>: Any 8-digit value updates matching built-in models or adds a custom eSIM entry.

 * Keep .env out of version control (add .env to .gitignore).

| model | tac | region | esim |
|---|---|---|---|
| Apple iPhone 15 | 12345678 | US/Global | true |
| Samsung Galaxy S25 | 87654321 | Global | esim |
| Older Non-eSIM Phone | 11112222 | Global | false |

 * Lines starting with # or // and blank lines are ignored.
 * Rows where the 4th field is false, 0, no, or off are skipped.
 * Duplicate model names with different TACs get [TAC] appended to their dropdown label.
Generating & Exporting
 * Pick a device from eSIM Device.
 * Confirm or paste a verified 8-digit TAC (from lab inventory, *#06#, or your own exported TAC dataset).
 * Set Count (1–5000) and click Generate.
 * Use Copy IMEIs, Export CSV, Export JSON, or Clear.


Plain Text / ASCII Bar
+----------+
| ████████ |   <-- hi
+----------+

```text
your text here
```


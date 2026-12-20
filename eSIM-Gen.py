import csv
import json
import re
import secrets
import tkinter as tk

from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


APP_NAME = "eSIM Test Identity Laboratory"
APP_VERSION = "2.0.0"

ESIM_DEVICES = [
    {"model": "iPhone 17 Pro Max", "manufacturer": "Apple", "region": "US"},
    {"model": "iPhone 17 Pro", "manufacturer": "Apple", "region": "US"},
    {"model": "iPhone 17", "manufacturer": "Apple", "region": "US"},
    {"model": "iPhone 16 Pro Max", "manufacturer": "Apple", "region": "US"},
    {"model": "iPhone 16 Pro", "manufacturer": "Apple", "region": "US"},
    {"model": "iPhone 16", "manufacturer": "Apple", "region": "US"},
    {"model": "iPhone 15 Pro Max", "manufacturer": "Apple", "region": "US"},
    {"model": "Samsung Galaxy S25 Ultra", "manufacturer": "Samsung", "region": "US"},
    {"model": "Samsung Galaxy S25", "manufacturer": "Samsung", "region": "US"},
    {"model": "Samsung Galaxy S24 Ultra", "manufacturer": "Samsung", "region": "US"},
    {"model": "Google Pixel 10 Pro", "manufacturer": "Google", "region": "US"},
    {"model": "Google Pixel 10", "manufacturer": "Google", "region": "US"},
    {"model": "Google Pixel 9 Pro", "manufacturer": "Google", "region": "US"},
    {"model": "Google Pixel 8", "manufacturer": "Google", "region": "US"},
]


def random_digits(length):
    """Generate cryptographically random test digits."""
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


def generate_test_identifiers():
    """
    Generate synthetic identifiers.

    These are test fixtures, not real device identities,
    carrier credentials, or provisionable eSIM profiles.
    """

    token = secrets.token_hex(6).upper()

    return {
        "test_device_id": f"TEST-DEVICE-{token}",
        "test_imei": f"TEST-IMEI-{token}",
        "test_eid": f"TEST-EID-{token}",
        "test_iccid": f"TEST-ICCID-{token}",
        "test_imsi": f"TEST-IMSI-{token}",
    }


def validate_tac_format(tac):
    """Check TAC formatting without asserting GSMA allocation."""

    return (
        isinstance(tac, str)
        and len(tac) == 8
        and tac.isdigit()
    )


def normalize_key(value):
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def parse_env_file(path):
    values = {}

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)

        values[key.strip()] = value.strip().strip("\"'")

    return values


def parse_dmv_file(path):
    entries = []

    for line_number, raw in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        line = raw.strip()

        if not line or line.startswith("#") or line.startswith("//"):
            continue

        parts = [
            part.strip()
            for part in re.split(r"[|\t,=:]", line)
        ]

        if len(parts) < 2:
            raise ValueError(
                f"Line {line_number}: expected model and TAC."
            )

        model = parts[0]
        tac = parts[1]

        if not validate_tac_format(tac):
            raise ValueError(
                f"Line {line_number}: invalid TAC formatting."
            )

        region = parts[2] if len(parts) >= 3 else "Unknown"

        entries.append({
            "model": model,
            "manufacturer": "Unknown",
            "region": region,
            "tac": tac,
            "record_type": "UNVERIFIED",
        })

    return entries


class ImeiGuiApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry("1120x650")
        self.minsize(900, 500)

        self.records = []
        self.devices = list(ESIM_DEVICES)

        self.device_map = {
            device["model"]: device
            for device in self.devices
        }

        self._build_ui()

    # --------------------------------------------------
    # USER INTERFACE
    # --------------------------------------------------

    def _build_ui(self):

        top = ttk.Frame(self)
        top.pack(fill="x", padx=12, pady=12)

        ttk.Label(
            top,
            text="Device Model:"
        ).grid(row=0, column=0, sticky="w")

        self.device_var = tk.StringVar(
            value=self.devices[0]["model"]
        )

        self.combo = ttk.Combobox(
            top,
            textvariable=self.device_var,
            values=list(self.device_map),
            state="readonly",
            width=35
        )

        self.combo.grid(
            row=0, column=1, padx=8, sticky="w"
        )

        ttk.Label(
            top,
            text="Quantity:"
        ).grid(row=0, column=2)

        self.count_var = tk.StringVar(value="10")

        ttk.Spinbox(
            top,
            from_=1,
            to=5000,
            textvariable=self.count_var,
            width=8
        ).grid(row=0, column=3, padx=8)

        ttk.Button(
            top,
            text="Generate Test Records",
            command=self.on_generate
        ).grid(row=0, column=4, padx=8)

        ttk.Separator(
            self,
            orient="horizontal"
        ).pack(fill="x", padx=12, pady=6)

        # TAC metadata

        tac_frame = ttk.LabelFrame(
            self,
            text="Device Allocation Metadata"
        )

        tac_frame.pack(
            fill="x", padx=12, pady=6
        )

        ttk.Label(
            tac_frame,
            text="8-digit TAC:"
        ).grid(row=0, column=0, padx=8, pady=8)

        self.tac_var = tk.StringVar()

        ttk.Entry(
            tac_frame,
            textvariable=self.tac_var,
            width=18
        ).grid(row=0, column=1, padx=8)

        ttk.Label(
            tac_frame,
            text="TAC metadata is informational; formatting does not establish allocation."
        ).grid(row=0, column=2, padx=8)

        # File controls

        controls = ttk.Frame(self)
        controls.pack(fill="x", padx=12, pady=8)

        ttk.Button(
            controls,
            text="Load .DMV",
            command=self.on_load_dmv
        ).pack(side="left", padx=4)

        ttk.Button(
            controls,
            text="Load .ENV",
            command=self.on_load_env
        ).pack(side="left", padx=4)

        ttk.Button(
            controls,
            text="Export CSV",
            command=self.on_export_csv
        ).pack(side="left", padx=4)

        ttk.Button(
            controls,
            text="Export JSON",
            command=self.on_export_json
        ).pack(side="left", padx=4)

        ttk.Button(
            controls,
            text="Copy Records",
            command=self.on_copy
        ).pack(side="left", padx=4)

        ttk.Button(
            controls,
            text="Clear",
            command=self.on_clear
        ).pack(side="right", padx=4)

        # Results

        columns = (
            "device_id",
            "model",
            "tac",
            "eid",
            "iccid",
            "imsi",
            "status"
        )

        self.tree = ttk.Treeview(
            self,
            columns=columns,
            show="headings",
            height=17
        )

        headings = {
            "device_id": ("Test Device ID", 180),
            "model": ("Device Model", 180),
            "tac": ("TAC Metadata", 100),
            "eid": ("Test EID", 170),
            "iccid": ("Test ICCID", 170),
            "imsi": ("Test IMSI", 170),
            "status": ("Status", 110),
        }

        for column, (title, width) in headings.items():

            self.tree.heading(
                column,
                text=title
            )

            self.tree.column(
                column,
                width=width,
                minwidth=80
            )

        scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.tree.yview
        )

        self.tree.configure(
            yscrollcommand=scrollbar.set
        )

        self.tree.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(12, 0),
            pady=8
        )

        scrollbar.pack(
            side="right",
            fill="y",
            padx=(0, 12),
            pady=8
        )

        # Status

        self.status_var = tk.StringVar(
            value="Ready. Synthetic test-data mode."
        )

        ttk.Label(
            self,
            textvariable=self.status_var
        ).pack(
            fill="x",
            padx=12,
            pady=8
        )

    # --------------------------------------------------
    # GENERATION
    # --------------------------------------------------

    def on_generate(self):

        model = self.device_var.get()

        if model not in self.device_map:
            messagebox.showerror(
                "Device Error",
                "Select a valid device model."
            )
            return

        tac = self.tac_var.get().strip()

        if tac and not validate_tac_format(tac):
            messagebox.showerror(
                "TAC Error",
                "TAC must contain exactly eight numeric digits."
            )
            return

        try:
            count = int(self.count_var.get())

            if not 1 <= count <= 5000:
                raise ValueError

        except ValueError:
            messagebox.showerror(
                "Quantity Error",
                "Quantity must be between 1 and 5000."
            )
            return

        existing = {
            record["test_device_id"]
            for record in self.records
        }

        added = 0

        for _ in range(count):

            identifiers = generate_test_identifiers()

            while identifiers["test_device_id"] in existing:
                identifiers = generate_test_identifiers()

            existing.add(
                identifiers["test_device_id"]
            )

            device = self.device_map[model]

            record = {
                **identifiers,

                "model": model,
                "manufacturer": device["manufacturer"],
                "region": device["region"],

                "tac_metadata": tac or None,

                "record_type": "SYNTHETIC_TEST_DATA",

                "provisionable": False,

                "created_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            self.records.append(record)

            self.tree.insert(
                "",
                "end",
                values=(
                    record["test_device_id"],
                    record["model"],
                    record["tac_metadata"] or "N/A",
                    record["test_eid"],
                    record["test_iccid"],
                    record["test_imsi"],
                    "TEST DATA"
                )
            )

            added += 1

        self.status_var.set(
            f"Generated {added} synthetic records for {model}. "
            f"Total records: {len(self.records)}"
        )

    # --------------------------------------------------
    # FILE IMPORT
    # --------------------------------------------------

    def on_load_env(self):

        filename = filedialog.askopenfilename(
            filetypes=[
                ("ENV files", "*.env"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        try:

            values = parse_env_file(
                Path(filename)
            )

            count = values.get("DEFAULT_COUNT")

            if count and count.isdigit():
                self.count_var.set(count)

            tac_values = [
                value
                for key, value in values.items()
                if key.startswith("TAC_")
                and validate_tac_format(value)
            ]

            if tac_values:
                self.tac_var.set(tac_values[0])

            self.status_var.set(
                f"Loaded configuration: {Path(filename).name}"
            )

        except Exception as exc:

            messagebox.showerror(
                "Import Error",
                str(exc)
            )

    def on_load_dmv(self):

        filename = filedialog.askopenfilename(
            filetypes=[
                ("DMV files", "*.dmv"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        try:

            entries = parse_dmv_file(
                Path(filename)
            )

            for entry in entries:

                model = entry["model"]

                self.device_map[model] = {
                    "model": model,
                    "manufacturer": entry["manufacturer"],
                    "region": entry["region"],
                    "tac": entry["tac"],
                }

            self.devices = list(
                self.device_map.values()
            )

            self.combo["values"] = list(
                self.device_map.keys()
            )

            self.status_var.set(
                f"Imported {len(entries)} unverified device records."
            )

        except Exception as exc:

            messagebox.showerror(
                "DMV Import Error",
                str(exc)
            )

    # --------------------------------------------------
    # CLIPBOARD
    # --------------------------------------------------

    def on_copy(self):

        selected = self.tree.selection()

        if not selected:
            messagebox.showinfo(
                "Nothing Selected",
                "Select one or more records first."
            )
            return

        rows = []

        for item in selected:
            rows.append(
                "\t".join(
                    str(value)
                    for value in self.tree.item(
                        item,
                        "values"
                    )
                )
            )

        self.clipboard_clear()
        self.clipboard_append("\n".join(rows))

        self.status_var.set(
            f"Copied {len(rows)} records."
        )

    # --------------------------------------------------
    # EXPORT
    # --------------------------------------------------

    def on_export_csv(self):

        if not self.records:
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")]
        )

        if not filename:
            return

        try:

            with open(
                filename,
                "w",
                newline="",
                encoding="utf-8"
            ) as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=self.records[0].keys()
                )

                writer.writeheader()
                writer.writerows(self.records)

            self.status_var.set(
                f"Exported CSV: {Path(filename).name}"
            )

        except Exception as exc:

            messagebox.showerror(
                "Export Error",
                str(exc)
            )

    def on_export_json(self):

        if not self.records:
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )

        if not filename:
            return

        try:

            with open(
                filename,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    {
                        "application": APP_NAME,
                        "version": APP_VERSION,
                        "record_type": "SYNTHETIC_TEST_DATA",
                        "records": self.records
                    },
                    file,
                    indent=4
                )

            self.status_var.set(
                f"Exported JSON: {Path(filename).name}"
            )

        except Exception as exc:

            messagebox.showerror(
                "Export Error",
                str(exc)
            )

    # --------------------------------------------------
    # CLEAR
    # --------------------------------------------------

    def on_clear(self):

        if not self.records:
            return

        if not messagebox.askyesno(
            "Confirm",
            "Clear all generated test records?"
        ):
            return

        self.records.clear()

        for item in self.tree.get_children():
            self.tree.delete(item)

        self.status_var.set(
            "All test records cleared."
        )


# ------------------------------------------------------
# APPLICATION ENTRY POINT
# ------------------------------------------------------

if __name__ == "__main__":

    app = ImeiGuiApp()
    app.mainloop()

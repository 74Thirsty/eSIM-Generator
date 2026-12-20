import csv
import json
import random
import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# eSIM-compatible models only.
# TAC values stay blank until loaded from .env, entered manually, or loaded from .dmv.
ESIM_DEVICES = [
    {"label": "Apple iPhone 18 Pro Max (eSIM)", "model": "iPhone 18 Pro Max", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 18 Pro (eSIM)", "model": "iPhone 18 Pro", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 17 Pro Max (eSIM)", "model": "iPhone 17 Pro Max", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 17 Pro (eSIM)", "model": "iPhone 17 Pro", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 17 (eSIM)", "model": "iPhone 17", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 16 Pro Max (eSIM)", "model": "iPhone 16 Pro Max", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 16 Pro (eSIM)", "model": "iPhone 16 Pro", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 16 (eSIM)", "model": "iPhone 16", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 15 Pro Max (eSIM)", "model": "iPhone 15 Pro Max", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Apple iPhone 15 (eSIM)", "model": "iPhone 15", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Samsung Galaxy S26 Ultra (eSIM)", "model": "Galaxy S26 Ultra", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Samsung Galaxy S25 Ultra (eSIM)", "model": "Galaxy S25 Ultra", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Samsung Galaxy S25 (eSIM)", "model": "Galaxy S25", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Samsung Galaxy S24 Ultra (eSIM)", "model": "Galaxy S24 Ultra", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Google Pixel 11 Pro XL (eSIM)", "model": "Pixel 11 Pro XL", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Google Pixel 10 Pro (eSIM)", "model": "Pixel 10 Pro", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Google Pixel 10 (eSIM)", "model": "Pixel 10", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Google Pixel 9 Pro (eSIM)", "model": "Pixel 9 Pro", "region": "Global/US", "esim": True, "tac": ""},
    {"label": "Google Pixel 8 (eSIM)", "model": "Pixel 8", "region": "Global/US", "esim": True, "tac": ""},
]


def luhn_check_digit(first_14: str) -> str:
    total = 0
    for idx, ch in enumerate(reversed(first_14)):
        d = int(ch)
        if idx % 2 == 0:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return str((10 - (total % 10)) % 10)


def generate_imei(tac: str, rng: random.Random) -> str:
    if not (len(tac) == 8 and tac.isdigit()):
        raise ValueError("TAC must be exactly 8 numeric digits.")
    serial = f"{rng.randrange(10**6):06d}"
    payload = tac + serial
    return payload + luhn_check_digit(payload)


def normalize_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
            val = val[1:-1]
        values[key] = val.strip()
    return values


def parse_dmv_file(path: Path) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        parts = [p.strip() for p in re.split(r"[|\t,=:]", line) if p.strip()]
        if len(parts) < 2:
            raise ValueError(f"Line {line_no}: expected '<model> <8-digit TAC>', got: {raw}")
        model = parts[0]
        tac = re.sub(r"\D", "", parts[1])
        region = parts[2] if len(parts) >= 3 else "Global"
        esim_ok = True
        if len(parts) >= 4:
            esim_ok = parts[3].lower() in {"1", "true", "yes", "y", "esim", "enabled"}
        if not esim_ok:
            continue
        entries.append(
            {
                "label": f"{model} (eSIM)",
                "model": model,
                "region": region,
                "esim": True,
                "tac": tac,
            }
        )
    return entries


class ImeiGuiApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("eSIM Test IMEI Generator")
        self.geometry("820x490")
        self.rng = random.Random()
        self.records: list[dict[str, str]] = []

        self.devices = [dict(d) for d in ESIM_DEVICES if d.get("esim") is True]
        self.device_map = {str(d["label"]): d for d in self.devices}

        self._build_ui()
        self.load_env_file(Path(".env"), silent=True)

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 6}
        top = ttk.Frame(self)
        top.pack(fill="x", **pad)

        ttk.Label(top, text="eSIM Device:").grid(row=0, column=0, sticky="w")
        self.device_var = tk.StringVar(value=self.devices[0]["label"] if self.devices else "")
        self.combo = ttk.Combobox(
            top,
            textvariable=self.device_var,
            values=list(self.device_map.keys()),
            state="readonly",
            width=42,
        )
        self.combo.grid(row=0, column=1, padx=(6, 12), sticky="w")
        self.combo.bind("<<ComboboxSelected>>", lambda _e: self._sync_tac_field())

        ttk.Label(top, text="Count:").grid(row=0, column=2, sticky="w")
        self.count_var = tk.StringVar(value="10")
        ttk.Spinbox(top, from_=1, to=5000, textvariable=self.count_var, width=7).grid(
            row=0, column=3, padx=(6, 6), sticky="w"
        )
        ttk.Button(top, text="Generate", command=self.on_generate).grid(
            row=0, column=4, sticky="e"
        )

        ttk.Label(top, text="8-digit TAC:").grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.tac_var = tk.StringVar()
        ttk.Entry(top, textvariable=self.tac_var, width=16).grid(
            row=1, column=1, padx=(6, 12), pady=(8, 0), sticky="w"
        )

        btn_bar = ttk.Frame(top)
        btn_bar.grid(row=1, column=2, columnspan=3, pady=(8, 0), sticky="e")
        ttk.Button(btn_bar, text="Load .env", command=self.on_load_env).pack(side="left", padx=(0, 6))
        ttk.Button(btn_bar, text="Save .env Template", command=self.on_save_env_template).pack(
            side="left", padx=(0, 6)
        )
        ttk.Button(btn_bar, text="Load .DMV", command=self.on_load_dmv).pack(side="left")

        self.status_var = tk.StringVar(
            value="Auto-checking .env on startup. Enter a verified 8-digit TAC, then click Generate."
        )
        ttk.Label(self, textvariable=self.status_var, foreground="#444").pack(
            fill="x", padx=10, pady=(0, 4)
        )

        columns = ("imei", "tac", "model", "region")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=14)
        for col, title, width in [
            ("imei", "Generated IMEI", 195),
            ("tac", "TAC", 95),
            ("model", "Device", 320),
            ("region", "Region", 160),
        ]:
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width)
        self.tree.pack(fill="both", expand=True, padx=10, pady=4)

        bottom = ttk.Frame(self)
        bottom.pack(fill="x", **pad)
        ttk.Button(bottom, text="Copy IMEIs", command=self.on_copy).pack(side="left")
        ttk.Button(bottom, text="Export CSV", command=self.on_export_csv).pack(side="left", padx=6)
        ttk.Button(bottom, text="Export JSON", command=self.on_export_json).pack(side="left")
        ttk.Button(bottom, text="Clear", command=self.on_clear).pack(side="right")

        self._sync_tac_field()

    def _sync_tac_field(self) -> None:
        dev = self.device_map.get(self.device_var.get())
        self.tac_var.set(str(dev["tac"]) if dev else "")

    def load_env_file(self, path: Path, silent: bool = False) -> None:
        if not path.exists():
            if not silent:
                messagebox.showwarning("Missing .env", f"File not found: {path}")
            return

        try:
            env_vars = parse_env_file(path)
        except Exception as exc:
            messagebox.showerror(".env Parse Error", str(exc))
            return

        if "DEFAULT_COUNT" in env_vars and env_vars["DEFAULT_COUNT"].isdigit():
            count = int(env_vars["DEFAULT_COUNT"])
            if 1 <= count <= 5000:
                self.count_var.set(str(count))

        default_region = env_vars.get("DEFAULT_REGION") or None
        applied = 0
        added_custom = 0

        for key, val in env_vars.items():
            if not key.startswith("TAC_"):
                continue
            digits = re.sub(r"\D", "", val)
            if len(digits) != 8:
                continue

            slug_norm = normalize_key(key[4:])
            matched = False
            for dev in self.devices:
                model_norm = normalize_key(str(dev["model"]))
                if slug_norm == model_norm or slug_norm in model_norm:
                    dev["tac"] = digits
                    if default_region:
                        dev["region"] = default_region
                    matched = True
                    applied += 1

            if not matched:
                model_name = key[4:].replace("_", " ").title()
                label = f"{model_name} (eSIM)"
                if label in self.device_map and self.device_map[label]["tac"] != digits:
                    label = f"{model_name} [{digits}] (eSIM)"
                entry = {
                    "label": label,
                    "model": model_name,
                    "region": default_region or "Global/US",
                    "esim": True,
                    "tac": digits,
                }
                self.device_map[label] = entry
                added_custom += 1

        self.devices = [d for d in self.device_map.values() if d.get("esim") is True]
        self.combo["values"] = [str(d["label"]) for d in self.devices]
        self._sync_tac_field()
        self.status_var.set(
            f"Loaded {path.name}: updated {applied} TAC(s), added {added_custom} custom device(s)."
        )

    def on_load_env(self) -> None:
        file_path = filedialog.askopenfilename(
            filetypes=[("ENV files", "*.env"), ("All files", "*.*")]
        )
        if file_path:
            self.load_env_file(Path(file_path), silent=False)

    def on_save_env_template(self) -> None:
        file_path = filedialog.asksaveasfilename(
            initialfile=".env",
            defaultextension=".env",
            filetypes=[("ENV files", "*.env"), ("All files", "*.*")],
        )
        if not file_path:
            return
        lines = [
            "DEFAULT_COUNT=10",
            "DEFAULT_REGION=Global/US",
            "",
        ]
        for dev in self.devices:
            key = "TAC_" + re.sub(r"[^A-Z0-9]+", "_", str(dev["model"]).upper()).strip("_")
            lines.append(f"{key}={dev['tac']}")
        Path(file_path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.status_var.set(f"Saved .env template to {Path(file_path).name}.")

    def on_load_dmv(self) -> None:
        file_path = filedialog.askopenfilename(
            filetypes=[("DMV files", "*.dmv"), ("All files", "*.*")]
        )
        if not file_path:
            return
        path = Path(file_path)
        try:
            entries = parse_dmv_file(path)
        except Exception as exc:
            messagebox.showerror("DMV Parse Error", str(exc))
            return

        if not entries:
            messagebox.showwarning("No Devices", "No eSIM-compatible entries found in that .dmv file.")
            return

        for entry in entries:
            label = str(entry["label"])
            if label in self.device_map and self.device_map[label]["tac"] != entry["tac"]:
                label = f"{entry['model']} [{entry['tac']}] (eSIM)"
                entry["label"] = label
            self.device_map[label] = entry

        self.devices = [d for d in self.device_map.values() if d.get("esim") is True]
        self.combo["values"] = [str(d["label"]) for d in self.devices]
        self.device_var.set(str(entries[0]["label"]))
        self._sync_tac_field()
        self.status_var.set(f"Loaded {len(entries)} eSIM devices from {path.name}.")

    def on_generate(self) -> None:
        dev = self.device_map.get(self.device_var.get())
        if not dev:
            messagebox.showerror("Invalid Device", "Select an eSIM-compatible device.")
            return

        tac = self.tac_var.get().strip()
        if not (len(tac) == 8 and tac.isdigit()):
            messagebox.showerror("Missing TAC", "Enter a verified 8-digit numeric TAC first.")
            return

        try:
            count = int(self.count_var.get())
            if not (1 <= count <= 5000):
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Count", "Count must be between 1 and 5000.")
            return

        dev["tac"] = tac
        seen = {r["imei"] for r in self.records}
        added = 0
        attempts = 0
        while added < count and attempts < count * 20 + 100:
            attempts += 1
            imei = generate_imei(tac, self.rng)
            if imei in seen:
                continue
            seen.add(imei)
            row = {
                "imei": imei,
                "tac": tac,
                "model": str(dev["model"]),
                "region": str(dev["region"]),
            }
            self.records.append(row)
            self.tree.insert("", "end", values=(row["imei"], row["tac"], row["model"], row["region"]))
            added += 1
        self.status_var.set(f"Generated {added} unique IMEIs for {dev['model']} (TAC {tac}).")

    def on_copy(self) -> None:
        if not self.records:
            return
        self.clipboard_clear()
        self.clipboard_append("\n".join(r["imei"] for r in self.records))
        self.status_var.set(f"Copied {len(self.records)} IMEIs to clipboard.")

    def on_export_csv(self) -> None:
        if not self.records:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["imei", "tac", "model", "region"])
            writer.writeheader()
            writer.writerows(self.records)
        self.status_var.set(f"Exported CSV to {Path(path).name}.")

    def on_export_json(self) -> None:
        if not self.records:
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON files", "*.json")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.records, f, indent=2)
        self.status_var.set(f"Exported JSON to {Path(path).name}.")

    def on_clear(self) -> None:
        self.records.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.status_var.set("Cleared generated rows.")


if __name__ == "__main__":
    ImeiGuiApp().mainloop()

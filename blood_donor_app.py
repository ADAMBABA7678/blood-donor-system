"""Blood Donor Registration and Search System (Tkinter, standard library only)."""
import csv
import json
import os
import tkinter as tk
from datetime import date, timedelta
from tkinter import ttk, messagebox, filedialog

FOLDER = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(FOLDER, "donors.json")
RED, DARK, GREEN, GREY, BG = "#c62828", "#8e0000", "#2e7d32", "#607d8b", "#f5f6fa"
GROUPS = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]
# recipient -> donor groups they can receive red cells from
CAN_RECEIVE = {
    "O-": ["O-"], "O+": ["O-", "O+"],
    "A-": ["O-", "A-"], "A+": ["O-", "O+", "A-", "A+"],
    "B-": ["O-", "B-"], "B+": ["O-", "O+", "B-", "B+"],
    "AB-": ["O-", "A-", "B-", "AB-"], "AB+": GROUPS,
}
FIELDS = ["name", "group", "age", "gender", "weight", "phone", "email", "city",
          "address", "last", "available", "remarks"]
LABELS = ["Full Name *", "Blood Group *", "Age *", "Gender", "Weight (kg) *",
          "Phone *", "Email", "City / Area *", "Address",
          "Last Donation (YYYY-MM-DD)", "Available", "Medical Remarks"]
CHOICES = {"group": GROUPS, "gender": ["Male", "Female", "Other"],
           "available": ["Yes", "No"]}


def sample_donors():
    """Made-up demo records."""
    rows = [("Aarav Sharma", "O+", 28, "Male", "Mumbai", 120),
            ("Priya Patel", "A+", 24, "Female", "Ahmedabad", None),
            ("Vikram Malhotra", "O-", 35, "Male", "Delhi", 200),
            ("Ananya Sengupta", "B+", 29, "Female", "Kolkata", 45),
            ("Rohan Iyer", "AB+", 31, "Male", "Bengaluru", 120),
            ("Sneha Reddy", "A-", 22, "Female", "Hyderabad", None),
            ("Kabir Das", "B-", 42, "Male", "Pune", 15),
            ("Meera Nair", "AB-", 27, "Female", "Chennai", 200),
            ("Arjun Singh", "O-", 33, "Male", "Jaipur", 150),
            ("Isha Verma", "A+", 26, "Female", "Lucknow", None)]
    donors = []
    for i, (name, group, age, gender, city, days) in enumerate(rows):
        last = "" if days is None else str(date.today() - timedelta(days=days))
        donors.append(dict(
            id=101 + i, name=name, group=group, age=age, gender=gender,
            weight=65.0, phone=f"00000000{i + 1:02d}",
            email=name.split()[0].lower() + "@example.com", city=city,
            address="Sample address, " + city, last=last, available="Yes",
            remarks="Demo record"))
    return donors


def eligibility(d):
    """Return (is_eligible, text). 90-day cooldown between donations."""
    if not d["last"]:
        return True, "Eligible (First Time)"
    days = (date.today() - date.fromisoformat(d["last"])).days
    if days >= 90:
        return True, f"Eligible ({days}d ago)"
    return False, f"Cooldown ({90 - days}d left)"


def button(parent, text, command, color=RED):
    return tk.Button(parent, text=text, command=command, bg=color, fg="white",
                     activebackground=DARK, activeforeground="white",
                     font=("Arial", 10, "bold"), padx=12, pady=4)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Blood Donor Registration and Search System")
        self.geometry("1200x740")
        self.configure(bg=BG)
        self.donors = self.load()
        self.visible = []
        self.edit_id = None
        self.style_widgets()
        self.build_header()
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=8)
        self.search_tab, self.form_tab, self.stats_tab = [
            tk.Frame(self.tabs, bg="white") for _ in range(3)]
        self.tabs.add(self.search_tab, text="Search & Directory")
        self.tabs.add(self.form_tab, text="Donor Registration")
        self.tabs.add(self.stats_tab, text="Compatibility Matrix & Stats")
        self.build_search()
        self.build_form()
        self.build_stats()
        self.refresh()

    # ---------- data ----------
    def load(self):
        if not os.path.exists(DATA_FILE):
            return sample_donors()
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)

    def save(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(self.donors, f, indent=2)

    # ---------- layout ----------
    def style_widgets(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TNotebook.Tab", font=("Arial", 11, "bold"), padding=(20, 7))
        s.map("TNotebook.Tab", background=[("selected", RED)],
              foreground=[("selected", "white")])
        s.configure("Treeview", rowheight=26)
        s.configure("Treeview.Heading", font=("Arial", 10, "bold"))

    def build_header(self):
        head = tk.Frame(self, bg=RED, padx=20, pady=10)
        head.pack(fill="x")
        tk.Label(head, text="Universal Donor: O-  |  Universal Recipient: AB+",
                 bg=DARK, fg="white", padx=14, pady=8,
                 font=("Arial", 10, "bold")).pack(side="right")
        tk.Label(head, text="Blood Donor Registration & Search System", bg=RED,
                 fg="white", font=("Arial", 18, "bold")).pack(anchor="w")
        tk.Label(head, text="Connecting donors with patients in need",
                 bg=RED, fg="#ffcdd2").pack(anchor="w")

    def build_search(self):
        tab = self.search_tab
        cards = tk.Frame(tab, bg="white")
        cards.pack(fill="x", padx=8, pady=6)
        self.cards = []
        for title, color in [("Total Registered Donors", "#1565c0"),
                             ("Ready & Eligible Donors", GREEN),
                             ("Not Currently Eligible", "#e65100"),
                             ("Universal Donors (O-)", RED),
                             ("Active Cities", GREY)]:
            box = tk.Frame(cards, bg="white", bd=1, relief="solid", padx=10, pady=4)
            box.pack(side="left", fill="x", expand=True, padx=4)
            tk.Label(box, text=title, bg="white", fg=GREY).pack(anchor="w")
            value = tk.Label(box, bg="white", fg=color, font=("Arial", 16, "bold"))
            value.pack(anchor="w")
            self.cards.append(value)

        filt = tk.LabelFrame(tab, text="Donor Search & Emergency Compatibility Filter",
                             bg="white", fg=RED, font=("Arial", 10, "bold"))
        filt.pack(fill="x", padx=12)
        self.f_group = tk.StringVar(value="All")
        self.f_mode = tk.StringVar(value="compatible")
        self.f_city, self.f_word = tk.StringVar(), tk.StringVar()
        self.f_ready = tk.BooleanVar()
        r1 = tk.Frame(filt, bg="white")
        r1.pack(anchor="w", padx=8, pady=4)
        r2 = tk.Frame(filt, bg="white")
        r2.pack(anchor="w", padx=8, pady=4)
        tk.Label(r1, text="Blood Group:", bg="white").pack(side="left")
        ttk.Combobox(r1, textvariable=self.f_group, values=["All"] + GROUPS,
                     width=6, state="readonly").pack(side="left", padx=6)
        for text, val in [("Show All Compatible Donors (For Recipient)", "compatible"),
                          ("Exact Group Only", "exact")]:
            tk.Radiobutton(r1, text=text, variable=self.f_mode, value=val,
                           bg="white").pack(side="left", padx=6)
        tk.Label(r1, text="City / Area:", bg="white").pack(side="left", padx=6)
        tk.Entry(r1, textvariable=self.f_city).pack(side="left")
        tk.Label(r2, text="Keyword Search:", bg="white").pack(side="left")
        tk.Entry(r2, textvariable=self.f_word).pack(side="left", padx=6)
        tk.Checkbutton(r2, text="Only Ready & Eligible Donors (90-day cooldown)",
                       variable=self.f_ready, bg="white", fg=GREEN).pack(side="left", padx=10)
        button(r2, "Search Donors", self.refresh).pack(side="left", padx=6)
        button(r2, "Reset Filters", self.reset, GREY).pack(side="left")

        # bottom widgets are packed first so they never get cut off
        bar = tk.Frame(tab, bg="white")
        bar.pack(side="bottom", fill="x", padx=12, pady=6)
        for text, cmd, color in [("Record Donation Today", self.donate, GREEN),
                                 ("Edit Donor Details", self.edit, RED),
                                 ("Delete Donor", self.delete, GREY)]:
            button(bar, text, cmd, color).pack(side="left", padx=4)
        button(bar, "Export Visible to CSV", self.export, GREY).pack(side="right", padx=4)
        button(bar, "+ Register New Donor", self.new_donor).pack(side="right", padx=4)
        self.details = tk.Label(tab, bg="#eceff1", justify="left", anchor="w",
                                padx=10, pady=6, height=4)
        self.details.pack(side="bottom", fill="x", padx=12)

        frame = tk.Frame(tab)
        frame.pack(fill="both", expand=True, padx=12, pady=6)
        cols = ["ID", "Full Name", "Blood Group", "Age", "Gender", "Contact Phone",
                "City / Area", "Last Donation", "Eligibility Status", "Available"]
        self.table = ttk.Treeview(frame, columns=cols, show="headings",
                                  height=5, selectmode="browse")
        for col, width in zip(cols, [50, 150, 95, 50, 70, 120, 110, 110, 170, 80]):
            self.table.heading(col, text=col)
            self.table.column(col, width=width, anchor="center")
        self.table.tag_configure("yes", background="#f1f8e9")
        self.table.tag_configure("no", background="#fff3e0")
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        self.table.bind("<<TreeviewSelect>>", self.show_details)

    def build_form(self):
        form = tk.Frame(self.form_tab, bg="white")
        form.pack(pady=15)
        self.vars = {}
        for row, (key, label) in enumerate(zip(FIELDS, LABELS)):
            tk.Label(form, text=label, bg="white").grid(row=row, column=0, sticky="w", pady=3)
            var = tk.StringVar()
            if key in CHOICES:
                widget = ttk.Combobox(form, textvariable=var, values=CHOICES[key],
                                      state="readonly", width=38)
            else:
                widget = tk.Entry(form, textvariable=var, width=41)
            widget.grid(row=row, column=1, padx=10)
            self.vars[key] = var
        bar = tk.Frame(form, bg="white")
        bar.grid(row=len(FIELDS), column=0, columnspan=2, pady=12)
        button(bar, "Save Donor", self.submit, GREEN).pack(side="left", padx=6)
        button(bar, "Clear Form", self.clear_form, GREY).pack(side="left")
        self.clear_form()

    def build_stats(self):
        tab = self.stats_tab
        tk.Label(tab, text="Red Cell Compatibility Matrix", bg="white", fg=RED,
                 font=("Arial", 13, "bold")).pack(pady=8)
        grid = tk.Frame(tab, bg="white")
        grid.pack()
        for c, text in enumerate(["Recipient / Donor"] + GROUPS):
            tk.Label(grid, text=text, relief="ridge", width=16 if c == 0 else 6,
                     font=("Arial", 10, "bold")).grid(row=0, column=c, sticky="nsew")
        for r, recipient in enumerate(GROUPS, start=1):
            tk.Label(grid, text=recipient, relief="ridge",
                     font=("Arial", 10, "bold")).grid(row=r, column=0, sticky="nsew")
            for c, donor in enumerate(GROUPS, start=1):
                ok = donor in CAN_RECEIVE[recipient]
                tk.Label(grid, text="Yes" if ok else "-", relief="ridge",
                         bg="#c8e6c9" if ok else "white").grid(row=r, column=c, sticky="nsew")
        self.group_stats = tk.Label(tab, bg="white", font=("Arial", 11))
        self.group_stats.pack(pady=15)
        tk.Label(tab, text="Demo project only. Hospitals must confirm eligibility "
                 "and compatibility by medical testing.", bg="white", fg=GREY).pack()

    # ---------- actions ----------
    def refresh(self):
        group, mode = self.f_group.get(), self.f_mode.get()
        city = self.f_city.get().strip().lower()
        word = self.f_word.get().strip().lower()
        allowed = GROUPS if group == "All" else (
            [group] if mode == "exact" else CAN_RECEIVE[group])
        self.visible = [
            d for d in self.donors
            if d["group"] in allowed and city in d["city"].lower()
            and word in " ".join(str(v) for v in d.values()).lower()
            and (not self.f_ready.get()
                 or (eligibility(d)[0] and d["available"] == "Yes"))]
        self.table.delete(*self.table.get_children())
        for d in self.visible:
            ok, status = eligibility(d)
            self.table.insert("", "end", iid=str(d["id"]), tags=("yes" if ok else "no",),
                              values=(d["id"], d["name"], d["group"], d["age"], d["gender"],
                                      d["phone"], d["city"], d["last"] or "Never",
                                      status, d["available"]))
        self.details.config(text="Select a donor in the table to see details."
                            if self.visible else "No donors found.")
        ready = sum(eligibility(d)[0] and d["available"] == "Yes" for d in self.donors)
        values = [len(self.donors), ready, len(self.donors) - ready,
                  sum(d["group"] == "O-" for d in self.donors),
                  len({d["city"].lower() for d in self.donors})]
        for label, value in zip(self.cards, values):
            label.config(text=value)
        self.group_stats.config(text="Registered donors by group:\n" + "    ".join(
            f"{g}: {sum(d['group'] == g for d in self.donors)}" for g in GROUPS))

    def reset(self):
        self.f_group.set("All")
        self.f_mode.set("compatible")
        self.f_city.set("")
        self.f_word.set("")
        self.f_ready.set(False)
        self.refresh()

    def selected(self):
        pick = self.table.selection()
        if not pick:
            messagebox.showinfo("Select donor", "Click a donor in the table first.")
            return None
        return next(d for d in self.donors if d["id"] == int(pick[0]))

    def show_details(self, _event=None):
        if not self.table.selection():
            return
        d = self.selected()
        self.details.config(text=(
            f"Donor #{d['id']} - {d['name']} ({d['age']} yrs, {d['gender']})\n"
            f"Blood Group: {d['group']} | Weight: {d['weight']} kg | Phone: {d['phone']}\n"
            f"Email: {d['email']} | Address: {d['address']}\n"
            f"Status: {eligibility(d)[1]} | Remarks: {d['remarks']}"))

    def donate(self):
        d = self.selected()
        if not d:
            return
        ok, status = eligibility(d)
        if not ok or d["available"] != "Yes":
            messagebox.showwarning("Not allowed", status if not ok else "Donor is unavailable.")
        elif messagebox.askyesno("Confirm", f"Record a donation today for {d['name']}?"):
            d["last"] = str(date.today())
            self.save()
            self.refresh()

    def delete(self):
        d = self.selected()
        if d and messagebox.askyesno("Confirm", f"Delete {d['name']}?"):
            self.donors.remove(d)
            self.save()
            if self.edit_id == d["id"]:
                self.clear_form()
            self.refresh()

    def clear_form(self):
        self.edit_id = None
        for key, var in self.vars.items():
            var.set(CHOICES[key][0] if key in CHOICES else "")

    def new_donor(self):
        self.clear_form()
        self.tabs.select(self.form_tab)

    def edit(self):
        d = self.selected()
        if d:
            self.edit_id = d["id"]
            for key, var in self.vars.items():
                var.set(d[key])
            self.tabs.select(self.form_tab)

    def submit(self):
        d = {key: var.get().strip() for key, var in self.vars.items()}
        try:
            if not (d["name"] and d["city"]):
                raise ValueError("Name and city are required.")
            if not (d["phone"].isdigit() and len(d["phone"]) == 10):
                raise ValueError("Phone must be 10 digits.")
            if not (d["age"].isdigit() and 18 <= int(d["age"]) <= 65):
                raise ValueError("Age must be a whole number from 18 to 65.")
            try:
                weight = float(d["weight"])
            except ValueError:
                raise ValueError("Weight must be a number.")
            if not 50 <= weight <= 250:
                raise ValueError("Weight must be from 50 to 250 kg.")
            if d["last"]:
                try:
                    when = date.fromisoformat(d["last"])
                except ValueError:
                    raise ValueError("Date must look like 2026-01-31.")
                if when > date.today():
                    raise ValueError("Last donation cannot be in the future.")
                d["last"] = str(when)
        except ValueError as error:
            messagebox.showerror("Check the form", str(error))
            return
        d["age"], d["weight"] = int(d["age"]), weight
        if self.edit_id is None:
            d["id"] = max((x["id"] for x in self.donors), default=100) + 1
            self.donors.append(d)
        else:
            d["id"] = self.edit_id
            self.donors = [d if x["id"] == self.edit_id else x for x in self.donors]
        self.save()
        self.clear_form()
        self.reset()
        self.tabs.select(self.search_tab)
        messagebox.showinfo("Saved", "Donor saved successfully.")

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                            filetypes=[("CSV", "*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=["id"] + FIELDS)
                writer.writeheader()
                writer.writerows(self.visible)
            messagebox.showinfo("Exported", "CSV file saved.")


if __name__ == "__main__":
    App().mainloop()
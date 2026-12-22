"""Local multi-device control panel. Run with python dashboard.py."""
from pathlib import Path
from queue import Queue, Empty
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText

from roklib.adb import find_adb

ROOT = Path(__file__).resolve().parent
CITY = ("grow", "grow-wall", "mill", "barracks", "infantry", "harvest", "build-mill", "hero",
        "harvest-wood","harvest-food","harvest-stone")
CAMPAIGN = ("campaign-1","campaign-3","campaign-5")
TASKS = ("status", "auto", "hall10", "inspect", "dry-run", "work", *CITY, *CAMPAIGN)
MODES = ("preview", "open", "execute")
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def command(serial, task, mode="preview"):
    if not re.fullmatch(r"[\w.][\w.:_-]*", serial) or task not in TASKS:
        raise ValueError("Kiểm tra serial và tác vụ.")
    allowed = MODES if task in CITY else (("preview", "execute") if task in ("auto","hall10","work",*CAMPAIGN) else ("preview",))
    if mode not in allowed:
        raise ValueError("Chế độ không phù hợp.")
    args = [sys.executable, "-u", "rokbot.py", "--serial", serial]
    if task in CITY:
        return args + ["city", task, "--mode", mode]
    if task in ("auto","hall10"):
        return args + [task,"--mode",mode]
    if task in CAMPAIGN:
        return args + ["campaign","--battles",task[-1],"--mode",mode]
    if task == "work":
        return args + ["work", "--seconds", "86400", "--mode", mode]
    if task == "dry-run":
        return args + ["run", "--seconds", "60", "--dry-run"]
    return args + [task]


class Dashboard:
    def __init__(self, root):
        self.root = root
        self.jobs = {}
        self.events = Queue()
        root.title("RokBot   /   MuMu")
        root.geometry("900x620")
        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Quản lý thiết bị", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=8)
        self.serial = ttk.Entry(row, width=28)
        self.serial.pack(side="left")
        ttk.Button(row, text="Thêm serial", command=lambda: self.add(self.serial.get().strip())).pack(side="left")
        ttk.Button(row, text="Quét ADB", command=lambda: self.worker(self.scan)).pack(side="left")
        self.table = ttk.Treeview(frame, columns=("serial", "task", "state"), show="headings",
                                  selectmode="browse", height=6)
        for key, title in zip(self.table["columns"], ("Thiết bị", "Tác vụ", "Trạng thái")):
            self.table.heading(key, text=title)
        self.table.pack(fill="x")
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=10)
        self.task = ttk.Combobox(row, values=TASKS, state="readonly", width=17)
        self.task.current(0)
        self.task.pack(side="left")
        self.mode = ttk.Combobox(row, width=13, state="readonly")
        self.mode.pack(side="left", padx=6)
        self.task.bind("<<ComboboxSelected>>", self.reset_mode)
        self.reset_mode()
        ttk.Button(row, text="Bắt đầu", command=self.start).pack(side="left")
        ttk.Button(row, text="Dừng thiết bị", command=self.stop).pack(side="left")
        ttk.Label(frame, text="preview chỉ xem • open có bấm điều hướng • execute có thể dùng tài nguyên, sách EXP\n"
                  "work chỉ thu hoạch trong 24 giờ • dry-run quan sát 60 giây • Chọn một dòng để điều khiển.").pack(anchor="w")
        self.log = ScrolledText(frame, height=12, state="disabled", bg="#142536", fg="#edf6ff")
        self.log.pack(fill="both", expand=True, pady=8)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(100, self.drain)

    def reset_mode(self, event=None):
        task = self.task.get()
        self.mode["values"] = MODES if task in CITY else (("preview", "execute") if task in ("auto","hall10","work",*CAMPAIGN) else ("preview",))
        self.mode.current(0)

    def add(self, serial):
        try:
            command(serial, "status")
        except ValueError as exc:
            return messagebox.showerror("Serial", str(exc))
        if not self.table.exists(serial):
            self.table.insert("", "end", iid=serial, values=(serial, "-", "Sẵn sàng"))
        self.table.selection_set(serial)

    @staticmethod
    def worker(fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def scan(self):
        try:
            out = subprocess.run([find_adb(), "devices"], capture_output=True, text=True,
                                 timeout=12, check=True, creationflags=FLAGS)
            devices = [line.split()[0] for line in out.stdout.splitlines() if line.split()[1:] == ["device"]]
            for serial in devices:
                self.events.put(("add", serial, ""))
            self.events.put(("log", "ADB", f"{len(devices)} thiết bị online"))
        except Exception as exc:
            self.events.put(("log", "ADB", str(exc)))

    def start(self):
        if not self.table.selection():
            return messagebox.showinfo("MuMu", "Thêm hoặc chọn thiết bị.")
        serial = self.table.selection()[0]
        if serial in self.jobs:
            return messagebox.showinfo(serial, "Thiết bị đang chạy.")
        task, mode = self.task.get(), self.mode.get()
        args = command(serial, task, mode)
        if mode != "preview" and not messagebox.askokcancel(
                serial, f"{task} / {mode} sẽ chạm màn hình {serial}. "
                + ("Có thể tiêu tài nguyên hoặc sách EXP. " if mode == "execute" else "")
                + "Tiếp tục?", default="cancel"):
            return
        if serial in self.jobs:
            return
        try:
            proc = subprocess.Popen(args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, encoding="utf-8", errors="replace", creationflags=FLAGS)
        except OSError as exc:
            return messagebox.showerror(serial, str(exc))
        self.jobs[serial] = proc
        self.table.item(serial, values=(serial, f"{task} / {mode}", "Đang chạy"))
        self.worker(self.read, serial, proc)

    def read(self, serial, proc):
        with proc.stdout:
            for line in proc.stdout:
                self.events.put(("log", serial, line.rstrip()))
        self.events.put(("exit", serial, proc.wait()))

    def drain(self):
        for _ in range(150):
            try:
                kind, serial, data = self.events.get_nowait()
            except Empty:
                break
            if kind == "add":
                self.add(serial)
                continue
            if kind == "exit":
                self.jobs.pop(serial)
                state = self.table.set(serial, "state")
                data = "Đã dừng" if state == "Đang dừng" else f"Kết thúc (mã {data})"
                self.table.set(serial, "state", data)
            self.log.configure(state="normal")
            self.log.insert("end", f"[{serial}] {data}\n")
            if int(self.log.index("end").split(".")[0]) > 2000:
                self.log.delete("1.0", "201.0")
            self.log.see("end")
            self.log.configure(state="disabled")
        self.root.after(100, self.drain)

    def stop(self):
        for serial in self.table.selection():
            proc = self.jobs.get(serial)
            if proc and proc.poll() is None:
                proc.terminate()
                self.table.set(serial, "state", "Đang dừng")

    def close(self):
        if self.jobs and not messagebox.askokcancel("RokBot", "Dừng mọi tác vụ do cửa sổ này mở?"):
            return
        for proc in self.jobs.values():
            if proc.poll() is None:
                proc.terminate()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    Dashboard(root)
    root.mainloop()


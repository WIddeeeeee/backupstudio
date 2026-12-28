"""One-button Windows full-system image wizard. Python standard library only.
Windows 10/11; requires elevation for wbadmin. ISO download is optional and
separate from the recoverable WindowsImageBackup system image.
"""
import ctypes
import os
from pathlib import Path
import queue
import re
import subprocess
import threading
import zipfile
import secrets
from datetime import datetime
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

OFFICIAL = 'https://www.microsoft.com/software-download/windows11'


def microsoft_iso(url):
    p = urlsplit(url)
    h = (p.hostname or '').lower().rstrip('.')
    return p.scheme == 'https' and not p.username and not p.password and (
        h == 'microsoft.com' or h.endswith('.microsoft.com')) and p.path.lower().endswith('.iso')


class Wizard(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title('Recovery setup')
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None
        self.target = tk.StringVar(value='E:')
        self.url = tk.StringVar()
        self.save = tk.StringVar(value='E:\\Windows11.iso')
        self.usb = tk.BooleanVar(value=False)
        self.target.trace_add('write', self.sync_iso_target)
        f = ttk.Frame(self, padding=16); f.pack(fill='both', expand=True)
        ttk.Label(f, text='Full PC Recovery Setup', font=('Segoe UI', 15, 'bold')).pack(anchor='w', pady=5)
        ttk.Label(f, text='1. Backup target drive (dedicated external disk, e.g. E:)').pack(anchor='w')
        ttk.Entry(f, textvariable=self.target, width=14).pack(anchor='w', pady=4)
        ttk.Label(f, text='2. Optional Microsoft Windows 11 direct ISO download URL:').pack(anchor='w')
        ttk.Entry(f, textvariable=self.url, width=78).pack(fill='x', pady=4)
        ttk.Label(f, text='Leave blank to skip ISO download. Direct links from Microsoft expire.').pack(anchor='w')
        ttk.Label(f, text='Save optional ISO as:').pack(anchor='w', pady=(10,0))
        row = ttk.Frame(f); row.pack(fill='x')
        ttk.Entry(row, textvariable=self.save, width=63).pack(side='left', fill='x', expand=True)
        def browse():
            v = filedialog.asksaveasfilename(parent=self, defaultextension='.iso', filetypes=[('ISO files','*.iso')])
            if v: self.save.set(v)
        ttk.Button(row, text='Browse', command=browse).pack(side='left', padx=5)
        ttk.Checkbutton(f, text='After backup, offer to open the Windows Recovery USB wizard', variable=self.usb).pack(anchor='w', pady=12)
        ttk.Label(f, text='System image will also be copied into a ZIP on the backup drive. Keep the original WindowsImageBackup folder for Windows recovery.', wraplength=520).pack(anchor='w')
        row = ttk.Frame(f); row.pack(anchor='e', pady=12)
        ttk.Button(row, text='Cancel', command=self.destroy).pack(side='left', padx=5)
        ttk.Button(row, text='Continue', command=self.accept).pack(side='left')
        self.protocol('WM_DELETE_WINDOW', self.destroy)
        self.wait_window()

    def sync_iso_target(self, *_):
        drive = self.target.get().strip().upper()
        if re.fullmatch('[A-Z]:', drive):
            self.save.set(drive + '\\Windows11.iso')

    def accept(self):
        target = self.target.get().strip().upper()
        url = self.url.get().strip()
        if not re.fullmatch('[A-Z]:', target) or not os.path.isdir(target + '\\'):
            messagebox.showerror('Target', 'Enter an existing backup drive, such as E:', parent=self); return
        if target == os.environ.get('SystemDrive', 'C:').upper():
            messagebox.showerror('Target', 'Select a drive other than the system drive.', parent=self); return
        if url and (not microsoft_iso(url) or not self.save.get().lower().endswith('.iso')):
            messagebox.showerror('ISO', 'Provide a direct HTTPS Microsoft .iso URL and an .iso filename.', parent=self); return
        if url and Path(self.save.get()).drive.upper() != target:
            messagebox.showerror('ISO', 'Save the optional ISO on the selected backup drive.', parent=self); return
        if url and Path(self.save.get()).exists():
            messagebox.showerror('ISO', 'ISO output file already exists. Choose another filename.', parent=self); return
        self.result = (target, url, self.save.get(), self.usb.get())
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Full PC Recovery - One Button')
        self.geometry('620x410')
        self.q = queue.Queue()
        self.busy = False
        self.usb_after = False
        f = ttk.Frame(self, padding=20); f.pack(fill='both', expand=True)
        ttk.Label(f, text='Full PC Recovery', font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        ttk.Label(f, text='One button asks for the drive, optional ISO link and recovery USB preference.').pack(anchor='w', pady=8)
        self.button = ttk.Button(f, text='ONE BUTTON: Set up and back up this PC', command=self.start)
        self.button.pack(anchor='w', pady=12)
        ttk.Button(f, text='Credits', command=lambda: messagebox.showinfo('Credits',
            'Microsoft Copilot - AI assistance\nMASON\nNextnox Dept of Software\n\nAcknowledgments only; no Microsoft endorsement claimed.')).pack(anchor='w')
        self.state = tk.StringVar(value='Ready')
        ttk.Label(f, textvariable=self.state).pack(anchor='w', pady=7)
        self.log = tk.Text(f, height=11, wrap='word'); self.log.pack(fill='both', expand=True)
        self.after(150, self.pump)

    def start(self):
        if self.busy: return
        if os.name != 'nt' or not ctypes.windll.shell32.IsUserAnAdmin():
            messagebox.showerror('Administrator required', 'Run this Python app from an Administrator terminal.'); return
        w = Wizard(self)
        if not w.result: return
        target, url, path, usb = w.result
        if not messagebox.askyesno('Start full system image',
            f'Create a Windows system image on {target}, then save a ZIP copy?\n\nThis needs additional free disk space for the ZIP. Windows may manage existing backup versions on that drive. '
            'The app will not manually delete old backups. Use a dedicated external disk. Continue?'):
            return
        self.busy = True; self.button.config(state='disabled'); self.usb_after = usb
        threading.Thread(target=self.run, args=(target, url, path), daemon=True).start()

    def run(self, target, url, path):
        try:
            if url:
                self.q.put(('status','Downloading ISO (4 MiB RAM chunks)...'))
                output = Path(path).expanduser(); output.parent.mkdir(parents=True, exist_ok=True)
                partial = Path(str(output)+'.part')
                try:
                    with urlopen(Request(url, headers={'User-Agent':'Mozilla/5.0'}), timeout=60) as src:
                        if not microsoft_iso(src.url): raise ValueError('Microsoft ISO redirect validation failed')
                        length = int(src.headers.get('Content-Length') or 0); count = 0
                        with partial.open('xb') as dst:
                            while data := src.read(4*1024*1024):
                                dst.write(data); count += len(data)
                                if count % (64*1024*1024) < len(data): self.q.put(('status',f'ISO: {count//(1024*1024)} MiB'))
                        if count < 100*1024*1024 or (length and length != count): raise IOError('ISO download incomplete')
                    partial.replace(output)
                    self.q.put(('log',f'Installer ISO saved: {output}'))
                finally:
                    partial.unlink(missing_ok=True)
            self.q.put(('status','Backing up all critical Windows volumes...'))
            cmd = ['wbadmin','start','backup','-backupTarget:'+target,'-allCritical','-vssCopy','-quiet']
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, errors='replace', creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            for line in proc.stdout:
                self.q.put(('log',line.rstrip()))
            if proc.wait(): raise RuntimeError('Windows backup failed. See log for details.')
            self.q.put(('status','System image complete. Packaging a separate ZIP copy...'))
            image = Path(target + '\\') / 'WindowsImageBackup'
            if not image.is_dir():
                raise RuntimeError('Windows backup completed, but WindowsImageBackup folder was not found. Original backup remains on disk.')
            zip_path = Path(target + '\\') / ('Full_PC_Recovery_' + datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + secrets.token_hex(3) + '.zip')
            partial_zip = Path(str(zip_path) + '.part')
            count = 0
            try:
                with zipfile.ZipFile(partial_zip, 'x', compression=zipfile.ZIP_STORED, allowZip64=True) as archive:
                    for root, dirs, files in os.walk(image, followlinks=False):
                        dirs[:] = [d for d in dirs if not (Path(root) / d).is_symlink()]
                        for filename in files:
                            item = Path(root) / filename
                            if item.is_symlink(): continue
                            archive.write(item, item.relative_to(Path(target + '\\')).as_posix())
                            count += 1
                            if count % 20 == 0:
                                self.q.put(('status', f'ZIP packaging: {count} files'))
                with zipfile.ZipFile(partial_zip) as check:
                    if check.testzip(): raise IOError('ZIP integrity verification failed')
                if not count: raise IOError('No recovery-image files were added to ZIP')
                partial_zip.replace(zip_path)
            finally:
                partial_zip.unlink(missing_ok=True)
            self.q.put(('done', 'System image completed on ' + target + '\nZIP copy saved: ' + str(zip_path) +
                        '\nOriginal WindowsImageBackup folder retained for recovery.'))
        except Exception as e:
            self.q.put(('error',str(e)))

    def pump(self):
        try:
            while True:
                kind, text = self.q.get_nowait()
                if kind == 'status': self.state.set(text)
                elif kind == 'log': self.log.insert('end',text+'\n'); self.log.see('end')
                else:
                    self.busy = False; self.button.config(state='normal'); self.state.set(text)
                    (messagebox.showinfo if kind == 'done' else messagebox.showerror)('Recovery',text)
                    if kind == 'done' and self.usb_after and messagebox.askyesno('Recovery USB',
                        'Open the Recovery Drive wizard? It may erase the USB drive you choose.'):
                        subprocess.Popen(['recoverydrive.exe'])
        except queue.Empty: pass
        self.after(150,self.pump)

if __name__ == '__main__': App().mainloop()

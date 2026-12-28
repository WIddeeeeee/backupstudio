# Full PC Recovery Backup

A simple, one-button **Windows system-image backup assistant** written in Python. It uses Windows' built-in `wbadmin` and Volume Shadow Copy Service (VSS) to back up the critical Windows volumes, then creates a ZIP copy of the resulting `WindowsImageBackup` folder.

> **Status:** Prototype. Python syntax has been checked, but a complete backup, ZIP creation, and bare-metal restore have **not** been tested on a Windows PC. Test recovery before relying on it for important data.

## Features

- **One-button setup wizard** asks for a backup drive, an optional Windows 11 ISO download link, and whether to open the Recovery Drive wizard afterward.
- **Full system image** via `wbadmin start backup -allCritical -vssCopy -quiet`, including the critical volumes required to recover Windows.
- **ZIP copy** of the `WindowsImageBackup` directory, with ZIP integrity checking.
- **Optional Windows 11 ISO download** from a fresh, direct Microsoft-hosted ISO URL. Downloads stream in approximately 4 MiB chunks rather than loading the whole ISO into RAM.
- **Recovery USB handoff** to the built-in Windows Recovery Drive wizard.
- **Basic Tkinter UI** with logs and a credits popup. No PySide6 or additional Python packages required.

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer, with Tkinter
- Administrator privileges to run `wbadmin`
- A **separate external backup drive** with enough space for the Windows system image **and a second ZIP copy** (and optionally a Windows ISO)
- Internet connection only if downloading the optional ISO

## Getting started

1. Download `Full_PC_Recovery_One_Button_Wizard.py` into your Downloads folder.
2. Open **Command Prompt as Administrator**.
3. Run:

   ```cmd
   py "%USERPROFILE%\Downloads\Full_PC_Recovery_One_Button_Wizard.py"
   ```

4. Click **ONE BUTTON: Set up and back up this PC**.
5. Enter your **external backup drive letter**, such as `E:`. Confirm that it is the correct drive.
6. Optionally enter a fresh **direct Windows 11 ISO download URL** from [Microsoft's official Windows 11 download page](https://www.microsoft.com/software-download/windows11). Leave this blank to skip the ISO download.
7. Optionally select **After backup, offer to open the Windows Recovery USB wizard**.
8. Review the confirmation and click **Continue**. Wait for the system-image backup and ZIP packaging to finish.

### Example output

```text
E:\
├── WindowsImageBackup\
└── Full_PC_Recovery_YYYYMMDD_HHMMSS_<id>.zip
```

If you supplied an ISO URL, the downloaded Windows 11 installer ISO is saved to the selected backup drive at the path shown in the wizard.

## Understanding the backup and boot media

**The ZIP is not bootable.** It contains a copy of the Windows system-image backup. The original `WindowsImageBackup` folder is deliberately retained so Windows recovery tools can use it.

**The Windows 11 ISO is an installer, not your personal system image.** Downloading an ISO does not upgrade or restore the PC automatically.

**The recovery USB is separate.** The app can open the Windows Recovery Drive wizard, which requires your choices and can **erase the USB drive you select**. Use an empty USB drive.

For a recovery, boot into the appropriate Windows recovery environment and use its system-image recovery tools. If the backup is only available inside the ZIP, first extract `WindowsImageBackup` to a suitable location. Confirm that your recovery environment can discover the backup before you depend on it.

## Storage and RAM

- The optional ISO download uses **4 MiB chunks** in application memory. Windows may also cache data in RAM.
- `wbadmin` manages the actual system-image backup. The app does not load the full image into RAM.
- ZIP packaging uses `ZIP_STORED` to avoid expensive recompression of already-compressed image data. It still needs substantial extra disk space.
- The app **does not manually delete older backups**. Windows may manage backup versions on the destination drive, so use a dedicated drive and check existing contents first.

## Important limitations

- Only critical Windows volumes are included by `-allCritical`. **Other data drives are not automatically included.** Back them up separately.
- The app does not create a single bootable ZIP or ISO containing your entire computer.
- The optional Microsoft ISO link must be a valid, unexpired direct `.iso` URL; the app does not generate one.
- ZIP integrity verification checks archive readability, **not** whether the image can successfully restore a PC.
- A full system restore can overwrite the target disk. Verify your backups and recovery media carefully.
- Windows-specific operations have not been end-to-end tested in this release.

## Credits

- **Microsoft Copilot**: AI assistance
- **MASON**
- **Nextnox Dept of Software**

Credits are acknowledgments only and do not imply endorsement by Microsoft.

## References

- [Microsoft Learn: wbadmin start backup](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/wbadmin-start-backup)
- [Microsoft Support: Recovery Drive](https://support.microsoft.com/en-us/windows/experience/backup-recovery/recovery-drive)
- [Official Windows 11 download](https://www.microsoft.com/software-download/windows11)

## License

No license has been specified yet. Add a `LICENSE` file before inviting public reuse or contributions.

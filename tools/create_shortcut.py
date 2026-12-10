"""Crea un collegamento sul Desktop per Verbalia."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import APP_USER_MODEL_ID  # noqa: E402


def get_desktop_dir() -> Path:
    userprofile = os.environ.get("USERPROFILE", "")
    if userprofile:
        # Controlla prima Desktop in OneDrive
        onedrive_desktop = Path(userprofile) / "OneDrive" / "Desktop"
        if onedrive_desktop.is_dir():
            return onedrive_desktop
        desktop = Path(userprofile) / "Desktop"
        if desktop.is_dir():
            return desktop
    return Path.home() / "Desktop"


def set_shortcut_app_user_model_id(
    shortcut_path: Path,
    app_id: str = APP_USER_MODEL_ID,
) -> bool:
    """Imposta la proprietà System.AppUserModel.ID sul collegamento .lnk tramite Windows PropertyStore."""
    if sys.platform != "win32" or not shortcut_path.is_file():
        return False
    try:
        import pythoncom
        from win32com.propsys import propsys

        store = propsys.SHGetPropertyStoreFromParsingName(
            str(shortcut_path),
            None,
            2,  # GPS_READWRITE
            propsys.IID_IPropertyStore,
        )
        key = propsys.PSGetPropertyKeyFromName("System.AppUserModel.ID")
        val = propsys.PROPVARIANTType(app_id, pythoncom.VT_LPWSTR)
        store.SetValue(key, val)
        store.Commit()
        store = None
        return True
    except Exception:
        return False


def notify_shell_associations_changed() -> None:
    """Notifica a Windows Shell di aggiornare cache e associazioni di icone."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED
    except Exception:
        pass


def create_desktop_shortcut(
    project_root: Path | None = None,
    shortcut_name: str = "Verbalia.lnk",
    app_user_model_id: str = APP_USER_MODEL_ID,
) -> Path:
    """Crea il collegamento .lnk con icona sul Desktop per avviare Verbalia senza console."""
    if project_root is None:
        project_root = Path(__file__).resolve().parent.parent

    desktop = get_desktop_dir()
    icon_path = project_root / "assets" / "icon.ico"
    main_script = project_root / "main.py"
    shortcut_path = desktop / shortcut_name

    pythonw_path = shutil.which("pythonw")
    if not pythonw_path:
        candidate = Path(sys.executable).parent / "pythonw.exe"
        pythonw_path = str(candidate) if candidate.exists() else sys.executable

    try:
        import win32com.client

        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(str(shortcut_path))
        shortcut.TargetPath = pythonw_path
        shortcut.Arguments = f'"{main_script}"'
        shortcut.WorkingDirectory = str(project_root)
        if icon_path.exists():
            shortcut.IconLocation = f"{icon_path},0"
        shortcut.Description = "Verbalia - Registrazione e verbalizzazione automatica riunioni"
        shortcut.Save()
        shortcut = None
    except Exception:
        import subprocess

        ps_script = (
            f'$WshShell = New-Object -ComObject WScript.Shell; '
            f'$Shortcut = $WshShell.CreateShortcut("{shortcut_path}"); '
            f'$Shortcut.TargetPath = "{pythonw_path}"; '
            f'$Shortcut.Arguments = \'"{main_script}"\'; '
            f'$Shortcut.WorkingDirectory = "{project_root}"; '
            f'$Shortcut.IconLocation = "{icon_path},0"; '
            f'$Shortcut.Description = "Verbalia - Registrazione e verbalizzazione automatica riunioni"; '
            f'$Shortcut.Save()'
        )
        creationflags = int(getattr(subprocess, "CREATE_NO_WINDOW", 0))
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
            check=True,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            creationflags=creationflags,
        )

    set_shortcut_app_user_model_id(shortcut_path, app_user_model_id)
    notify_shell_associations_changed()
    return shortcut_path


if __name__ == "__main__":
    path = create_desktop_shortcut()
    print(f"Collegamento creato con successo in: {path}")

"""Add Contour to the Start menu (so Windows search finds it) and the desktop.

Run once from this folder:

    py make_shortcut.py

The shortcuts start the app with pythonw, so no console window appears.
If you move this folder, run it again.
"""
import os
import subprocess
import sys
from pathlib import Path

POWERSHELL = r"""
$shell = New-Object -ComObject WScript.Shell
$programs = [Environment]::GetFolderPath('Programs')
$desktop  = [Environment]::GetFolderPath('Desktop')
foreach ($folder in @($programs, $desktop)) {
    $link = $shell.CreateShortcut((Join-Path $folder 'Contour.lnk'))
    $link.TargetPath       = $env:CONTOUR_PYTHON
    $link.Arguments        = '"' + $env:CONTOUR_MAIN + '"'
    $link.WorkingDirectory = $env:CONTOUR_DIR
    $link.IconLocation     = $env:CONTOUR_ICON + ',0'
    $link.Description      = 'Audio visualizer'
    $link.Save()
    Write-Output (Join-Path $folder 'Contour.lnk')
}
"""


def main():
    if sys.platform != "win32":
        sys.exit("Shortcuts can only be made on Windows.")

    here = Path(__file__).resolve().parent
    python = Path(sys.executable)
    pythonw = python.with_name("pythonw.exe")      # same Python, without a console window
    env = dict(os.environ,
               CONTOUR_PYTHON=str(pythonw if pythonw.exists() else python),
               CONTOUR_MAIN=str(here / "main.py"),
               CONTOUR_DIR=str(here),
               CONTOUR_ICON=str(here / "assets" / "contour.ico"))

    result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", POWERSHELL],
                            env=env, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"Couldn't create the shortcuts:\n{result.stderr.strip()}")

    print("Created:")
    for line in result.stdout.splitlines():
        print(f"  {line}")
    print("Search for Contour in the Start menu, or double-click it on your desktop.")
    print("Tip: right-click it in the Start menu to pin it to Start or the taskbar.")


if __name__ == "__main__":
    main()

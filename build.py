"""Package the app into dist/StudyToDo.exe.   Run:  python build.py"""
import os

import PyInstaller.__main__

ROOT = os.path.dirname(os.path.abspath(__file__))
ICON = os.path.join(ROOT, "assets", "icon.ico")
FONTS = os.path.join(ROOT, "assets", "fonts")


def main() -> None:
    PyInstaller.__main__.run([
        os.path.join(ROOT, "main.py"),
        "--name=StudyToDo",
        "--onefile",
        "--windowed",
        "--noconfirm",
        "--clean",
        f"--icon={ICON}",
        f"--add-data={ICON}{os.pathsep}assets",
        f"--add-data={FONTS}{os.pathsep}assets/fonts",
        "--collect-all=customtkinter",                      # theme files
        "--hidden-import=babel.numbers",                    # needed by tkcalendar
        "--hidden-import=plyer.platforms.win.notification",  # loaded by name at runtime
        f"--distpath={os.path.join(ROOT, 'dist')}",
        f"--workpath={os.path.join(ROOT, 'build')}",
        f"--specpath={os.path.join(ROOT, 'build')}",
    ])


if __name__ == "__main__":
    main()

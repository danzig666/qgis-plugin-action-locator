"""Build dist/plugin_action_locator-<version>.zip for QGIS "Install from ZIP".

Usage: python scripts/package.py
"""
import configparser
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = "plugin_action_locator"
EXCLUDE_DIRS = {".git", ".github", "__pycache__", "dist", "tests", "scripts",
                ".vscode", ".idea"}
EXCLUDE_FILES = {".gitignore"}


def main():
    meta = configparser.ConfigParser()
    meta.read(os.path.join(ROOT, "metadata.txt"), encoding="utf-8")
    version = meta["general"]["version"]
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    target = os.path.join(ROOT, "dist", "%s-%s.zip" % (PLUGIN, version))
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for folder, dirs, files in os.walk(ROOT):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
            for name in sorted(files):
                if name in EXCLUDE_FILES or name.endswith((".pyc", ".zip")):
                    continue
                path = os.path.join(folder, name)
                rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
                archive.write(path, "%s/%s" % (PLUGIN, rel))
    print(target)


if __name__ == "__main__":
    main()

import os
import sys
from importlib import metadata
from pathlib import Path

from cx_Freeze import Executable, setup


ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
sys.setrecursionlimit(max(sys.getrecursionlimit(), 5000))

include_files = [
    (str(path), str(path.relative_to(ROOT)))
    for directory in ("assets", "configs", "inputs", "models")
    for path in (ROOT / directory).rglob("*")
    if path.is_file() and path.suffix.lower() not in {".py", ".pyc"}
]
for name in ("onnxruntime", "onnxruntime-gpu"):
    try:
        distribution = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        continue
    metadata_file = next(
        (
            file for file in distribution.files or ()
            if file.name == "METADATA" and file.parent.name.endswith(".dist-info")
        ),
        None,
    )
    if metadata_file is None:
        raise RuntimeError(f"Cannot locate package metadata for {name}")
    metadata_dir = Path(distribution.locate_file(metadata_file)).parent
    include_files.append((str(metadata_dir), str(Path("lib") / metadata_dir.name)))

setup(
    name="AI Camera Safety Forklift BUS AC",
    author="Rudiyanto Ganteng cuk!",
    options={
        "build_exe": {
            "include_files": include_files,
            # Project code is compiled into bytecode inside library.zip instead of
            # being copied as raw .py files.
            "packages": [
                "backend",
                "views",
                "cryptography",
                "cv2",
                "imageio_ffmpeg",
                "numpy",
                "pygame",
                "PyQt5",
                "torch",
                "ultralytics",
                "unittest",
            ],
            "includes": ["imports"],
        }
    },
    executables=[
        Executable(
            str(ROOT / "main.py"),
            base="gui",
            target_name="AI Camera Safety Forklift BUS AC.exe",
            icon=str(ROOT / "assets" / "icons" / "icon.ico"),
        )
    ],
)

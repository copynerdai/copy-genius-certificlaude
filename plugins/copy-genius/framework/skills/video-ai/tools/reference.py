"""Acquire a reference and extract significant cuts and additional requested frames."""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit


def extract(project, name, source, extra, threshold):
    root = project.resolve() / "reference"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name):
        raise ValueError("Identificativo reference non valido")
    if not 0 < threshold < 1 or any(not math.isfinite(t) or t < 0 for t in extra):
        raise ValueError("Soglia o tempi non validi")
    root.mkdir(parents=True, exist_ok=True)
    dest = root / name
    if dest.exists():
        raise ValueError("Identificativo già usato: riusa la reference esistente o scegli un altro nome")
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp) / name
        work.mkdir()
        frames = work / "fotogrammi"
        frames.mkdir()
        if urlsplit(source).scheme.lower() in {"http", "https"}:
            subprocess.run(["yt-dlp", "--ignore-config", "--no-playlist", "--no-progress",
                            "-o", str(work / "video.%(ext)s"), "--", source], check=True)
            media, = work.glob("video.*")
        else:
            local = Path(source).resolve(strict=True)
            media = work / ("video" + local.suffix.lower())
            shutil.copyfile(local, media)
        ff = ["ffmpeg", "-nostdin", "-hide_banner"]
        selection = f"select='eq(n,0)+gt(scene,{threshold})',showinfo"
        cuts = subprocess.run(ff + ["-i", str(media), "-an", "-vf", selection, "-fps_mode", "vfr",
                                    str(frames / "taglio-%05d.jpg")], stderr=subprocess.PIPE,
                              text=True, errors="replace", check=True)
        times = [float(t) for t in re.findall(r"\bpts_time:([-+0-9.eE]+)", cuts.stderr)]
        images = sorted(frames.glob("taglio-*.jpg"))
        if not images or len(images) != len(times):
            raise ValueError("Fotogrammi e tempi non corrispondenti")
        rows = []
        for index, (t, file) in enumerate(zip(times, images)):
            target = frames / f"t{round(t * 1000):09d}ms-{index:04d}.jpg"
            file.rename(target)
            rows.append((t, str(target.relative_to(work).as_posix())))
        for i, t in enumerate(extra):
            file = frames / f"t{round(t * 1000):09d}ms-extra{i}.jpg"
            subprocess.run(ff + ["-loglevel", "error", "-ss", str(t), "-i", str(media),
                                 "-frames:v", "1", str(file)], check=True)
            if not file.exists():
                raise ValueError(f"Il tempo {t} è fuori dal video")
            rows.append((t, file.relative_to(work).as_posix()))
        manifest = {"video": media.name, "frames": [
            {"seconds": t, "file": f} for t, f in sorted(rows)]}
        (work / "fotogrammi.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        os.rename(work, dest)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--name", default="ref01")
    parser.add_argument("--source", required=True)
    parser.add_argument("--at", type=float, action="append", default=[])
    parser.add_argument("--threshold", type=float, default=0.25)
    args = parser.parse_args()
    try:
        print(extract(args.project, args.name, args.source, args.at, args.threshold))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Reference non acquisita ({type(exc).__name__}): controlla file, accesso, tempi e strumenti.\n")

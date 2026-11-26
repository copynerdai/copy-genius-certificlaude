#!/usr/bin/env python3
"""Produzione Video AI nel progetto dello studente. Richiede Python 3.10+."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import lru_cache
from tempfile import TemporaryDirectory


def digest(value):
    encoded = json.dumps(value, sort_keys=True, allow_nan=False, ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


@lru_cache(maxsize=None)
def file_hash(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def project_path(project, relative):
    if not isinstance(relative, str) or not relative.strip() or PureWindowsPath(relative).drive:
        raise ValueError(f"Percorso relativo al progetto richiesto: {relative!r}")
    value = Path(relative)
    if value.is_absolute() or ".." in value.parts:
        raise ValueError(f"Percorso esterno al progetto: {relative}")
    path = project / value
    if not path.resolve().is_relative_to(project.resolve()):
        raise ValueError(f"Percorso esterno al progetto: {relative}")
    return path


def existing_file(project, relative):
    path = project_path(project, relative)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError(f"File assente o vuoto: {relative}")
    return path


def atomic_text(path, text):
    with TemporaryDirectory(dir=path.parent) as temp:
        pending = Path(temp) / path.name
        with pending.open("w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        pending.replace(path)


@contextmanager
def project_lock(project):
    # Il lock di sistema si libera anche dopo l'uscita inattesa del processo.
    lock = project_path(project, "montaggio/.produzione.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt
                stream.seek(0, os.SEEK_END)
                if stream.tell() == 0:
                    stream.write(b"0")
                    stream.flush()
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError("Produzione già in corso o lock del progetto indisponibile.") from exc
        yield


@lru_cache(maxsize=None)
def probe_media(path, kind):
    process = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
        "-of", "json", str(path),
    ], capture_output=True, text=True)
    streams = json.loads(process.stdout or "{}").get("streams", [])
    if process.returncode or not any(s.get("codec_type") == kind for s in streams):
        raise ValueError(f"File senza traccia {kind} leggibile: {path.name}")


def source_file(project, item, kind):
    path = existing_file(project, item.get("file"))
    probe_media(path, kind)
    return path


def source_options(spec):
    return {k: v for k, v in spec.items() if k not in ("take", "start", "volume")}


def load_plan(project, selected=None):
    plan = json.loads(existing_file(project, "brief/scene.json").read_text(encoding="utf-8-sig"))
    if not isinstance(plan, dict) or not isinstance(plan.get("scenes"), list) or not plan["scenes"]:
        raise ValueError("Il piano deve contenere scenes con almeno una scena.")
    found = set()
    for scene in plan["scenes"]:
        sid = scene.get("id") if isinstance(scene, dict) else None
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", sid):
            raise ValueError("ID scena richiesto: lettere ASCII, cifre, trattino o underscore.")
        if sid.casefold() in found:
            raise ValueError(f"ID scena duplicato: {sid}")
        found.add(sid.casefold())
    if selected:
        plan["scenes"] = [s for s in plan["scenes"] if s["id"] == selected]
        if not plan["scenes"]:
            raise ValueError(f"Scena assente: {selected}")
    return plan


def validate(plan, project, voice_only=False):
    if not shutil.which("ffprobe"):
        raise ValueError("Installare FFmpeg e ffprobe e renderli disponibili nel PATH.")
    services = set()
    for scene in plan["scenes"]:
        sid = scene["id"]
        text = scene.get("text")
        if not isinstance(text, str):
            raise ValueError(f"{sid}: specificare text (stringa vuota per il silenzio).")
        fields = ["audio"] if voice_only else ["audio", "video"]
        for field in fields:
            spec = scene.get(field)
            if not isinstance(spec, dict):
                raise ValueError(f"{sid}: manca il blocco {field}.")
            kind = spec.get("type")
            if kind == "file":
                source_file(project, spec, field)
            elif field == "audio" and kind == "tts":
                if not text.strip() or not isinstance(spec.get("id"), str) or not spec["id"].strip():
                    raise ValueError(f"{sid}: ElevenLabs richiede testo e ID voce.")
                services.add("ELEVENLABS_API_KEY")
            elif field == "audio" and kind == "none":
                if voice_only:
                    raise ValueError(f"{sid}: campione solo voce richiede una traccia separata.")
                if text.strip():
                    video = scene.get("video", {})
                    if video.get("type") != "file" or video.get("volume", 1) == 0:
                        raise ValueError(f"{sid}: specificare una traccia per il parlato.")
                    source_file(project, video, "audio")
            elif field == "video" and kind == "generate":
                import providers
                providers.validate_video(source_options(spec))
                if "image" in spec:
                    source_file(project, {"file": spec["image"]}, "video")
                services.add("HF_KEY")
            else:
                raise ValueError(f"{sid}: tipo {field} non supportato: {kind}")
    if not voice_only:
        import render
        render.preflight(plan, project)
        if plan.get("music"):
            source_file(project, plan["music"], "audio")
        for scene in plan["scenes"]:
            for effect in scene.get("effects", []):
                source_file(project, effect, "audio")
    return services


def store_source(project, relative):
    source = existing_file(project, relative)
    signature = file_hash(source)
    dest = project_path(project, f"produzione/importati/{signature}{source.suffix.lower()}")
    if dest.is_file() and file_hash(dest) != signature:
        raise ValueError(f"Copia locale modificata: {dest}. Ripristinare il materiale archiviato.")
    if not dest.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=dest.parent) as folder:
            temp = Path(folder) / dest.name
            shutil.copyfile(source, temp)
            if file_hash(temp) != signature:
                raise ValueError(f"Sorgente cambiata durante la copia: {relative}. Ripetere.")
            temp.replace(dest)
    return dest


def generation_target(project, scene, field):
    spec = scene[field]
    identity = source_options(spec)
    identity["take"] = spec.get("take", 1)
    if field == "audio":
        identity["text"] = scene["text"]
        folder, extension = "voce", ".wav"
    else:
        if "image" in spec:
            identity["image"] = file_hash(existing_file(project, spec["image"]))
        folder, extension = "clip", ".mp4"
    return project_path(project, f"produzione/{folder}/{digest(identity)}{extension}")


def missing_services(plan, project, voice_only):
    needed = set()
    for scene in plan["scenes"]:
        for field in (["audio"] if voice_only else ["audio", "video"]):
            kind = scene[field]["type"]
            if kind in ("generate", "tts") and not generation_target(project, scene, field).exists():
                needed.add("HF_KEY" if kind == "generate" else "ELEVENLABS_API_KEY")
    return needed


def material(project, scene, field, keys):
    spec = scene[field]
    if spec["type"] == "none":
        return None
    if spec["type"] == "file":
        return store_source(project, spec["file"])
    import providers
    settings = source_options(spec)
    output = generation_target(project, scene, field)
    if output.exists():
        probe_media(output, field)
        return output
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        target = Path(temp) / output.name
        if field == "audio":
            providers.synthesize(settings, scene["text"], target, keys)
        else:
            if "image" in settings:
                still = store_source(project, settings["image"])
                settings["image"] = still.relative_to(project).as_posix()
            state = project_path(project, f"produzione/job/{output.stem}.json")
            state.parent.mkdir(parents=True, exist_ok=True)
            providers.generate_video(settings, project, target, keys, state)
        probe_media(target, field)
        target.replace(output)
    return output


def snapshot_plan(plan, project):
    snapshot = copy.deepcopy(plan)
    # Music ed effetti sono materiali d'ingresso per il renderer. Lo snapshot
    # conserva i file esatti anche se lo studente sostituisce gli originali.
    tracks = [snapshot["music"]] if snapshot.get("music") else []
    for scene in snapshot["scenes"]:
        tracks.extend(scene.get("effects", []))
    style = snapshot.get("style", {})
    if "font_file" in style:
        font = store_source(project, style["font_file"])
        style["font_file"] = font.relative_to(project).as_posix()
    for track in tracks:
        track["file"] = store_source(project, track["file"]).relative_to(project).as_posix()
    return snapshot


def process_materials(plan, project, keys):
    # Una sola richiesta per materiale, anche quando più scene lo condividono.
    jobs = {}
    scene_keys = []
    for scene in plan["scenes"]:
        pair = {}
        for field in ("audio", "video"):
            spec = scene[field]
            if spec["type"] in ("generate", "tts"):
                key = (field, generation_target(project, scene, field))
            else:
                key = (field, spec.get("file"))
            pair[field] = key
            jobs.setdefault(key, (scene, field))
        scene_keys.append(pair)

    def prepare(job):
        scene, field = job
        try:
            return material(project, scene, field, keys)
        except (ValueError, OSError, RuntimeError) as exc:
            raise ValueError(f"{scene['id']} ({field}): {exc}") from exc

    # Ogni coppia termina prima di lanciare altro lavoro a consumo.
    results = {}
    entries = list(jobs.items())
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0, len(entries), 2):
            batch = entries[i:i + 2]
            print("Preparo " + ", ".join(f"{s['id']} ({f})" for _, (s, f) in batch), flush=True)
            pending = [(key, pool.submit(prepare, job)) for key, job in batch]
            try:
                for key, future in pending:
                    results[key] = future.result()
            except BaseException:
                for _, future in pending:
                    future.cancel()
                raise
    return [(results[pair["video"]], results[pair["audio"]]) for pair in scene_keys]


def exports(project):
    folder = project_path(project, "versioni")
    folder.mkdir(exist_ok=True)
    slug = re.sub(r"[^A-Za-z0-9_-]+", "-", project.name).strip("-") or "video"
    pattern = re.compile(r"([A-Za-z0-9_-]+)-v1\.(\d+)\.mp4$")
    found, names = {}, set()
    for path in folder.iterdir():
        match = pattern.fullmatch(path.name)
        if match:
            names.add(match[1])
            found[int(match[2])] = path
    if len(names) > 1:
        raise ValueError("La cartella versioni contiene serie di più progetti.")
    if names:
        slug = next(iter(names))
    return folder, slug, found


def update_log(project, found):
    log = project_path(project, "revisioni.md")
    text = log.read_text(encoding="utf-8") if log.exists() else "# Revisioni video\n"
    additions = []
    for number, path in sorted(found.items()):
        version = f"v1.{number}"
        marker = f"<!-- video-ai:{path.name} -->"
        timeline = project_path(project, f"montaggio/{version}.json")
        if marker in text or not timeline.is_file():
            continue
        record = json.loads(timeline.read_text(encoding="utf-8"))
        if record.get("export") == path.relative_to(project).as_posix():
            additions.append(f"{marker}\n- [{version}]({record['export']}) — "
                             f"{record['note']} · [montaggio](montaggio/{version}.json)")
    if additions:
        atomic_text(log, text.rstrip() + "\n\n" + "\n".join(additions) + "\n")


def export(plan, project, materials, note):
    import render
    folder, slug, found = exports(project)
    update_log(project, found)  # Ripara il registro dopo un'interruzione post-export.
    snapshot = snapshot_plan(plan, project)
    for scene, (clip, voice) in zip(snapshot["scenes"], materials):
        editing = {k: scene["video"][k] for k in ("start", "volume") if k in scene["video"]}
        scene["video"] = {"type": "file", "file": clip.relative_to(project).as_posix(), **editing}
        scene["audio"] = ({"type": "file", "file": voice.relative_to(project).as_posix()}
                          if voice else {"type": "none"})
    media_hashes = [file_hash(path) for pair in materials for path in pair if path]
    signature = digest({"render": snapshot, "materiali": media_hashes})
    number = max(found, default=-1) + 1
    if found:
        previous = project_path(project, f"montaggio/v1.{number - 1}.json")
        if previous.is_file():
            record = json.loads(previous.read_text(encoding="utf-8"))
            if record.get("fingerprint") == signature:
                probe_media(found[number - 1], "video")
                return found[number - 1]
    version = f"v1.{number}"
    target = folder / f"{slug}-{version}.mp4"
    timeline = project_path(project, f"montaggio/{version}.json")
    record = {"version": version, "note": note, "fingerprint": signature,
              "export": target.relative_to(project).as_posix(), "plan": snapshot,
              "production_plan": plan}
    with TemporaryDirectory(dir=timeline.parent) as temp:
        temp_video = Path(temp) / target.name
        render.render(snapshot, project, materials, temp_video)
        probe_media(temp_video, "video")
        probe_media(temp_video, "audio")
        atomic_text(timeline, json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        temp_video.replace(target)
    found[number] = target
    update_log(project, found)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("check", "sample", "run", "voices"):
        cmd = actions.add_parser(action)
        if action != "voices":
            cmd.add_argument("--project", required=True, type=Path)
        if action != "check":
            cmd.add_argument("--env-file", type=Path)
        if action == "sample":
            cmd.add_argument("--scene", required=True)
            cmd.add_argument("--voice-only", action="store_true")
        if action == "run":
            cmd.add_argument("--approved", action="store_true", required=True,
                             help="Lo studente ha dato il via al lotto.")
            cmd.add_argument("--note", default="Esportazione dal piano approvato")
    args = parser.parse_args()
    if args.action == "voices":
        import providers
        for voice in providers.list_voices(providers.load_keys(args.env_file)):
            labels = voice.get("labels") or {}
            details = ", ".join(str(labels[k]) for k in ("language", "accent") if labels.get(k))
            print(f"{voice['id']}\t{voice['name']}\t{details}")
        return
    project = args.project.resolve(strict=True)
    plan = load_plan(project, getattr(args, "scene", None))
    voice_only = getattr(args, "voice_only", False)
    services = validate(plan, project, voice_only)
    if args.action == "check":
        names = ", ".join(sorted(services)) or "solo file locali"
        print(f"Piano valido: {len(plan['scenes'])} scene. Accessi richiesti: {names}.")
        return
    with project_lock(project):
        keys = {}
        needed = missing_services(plan, project, voice_only)
        if needed:
            import providers
            keys = providers.load_keys(args.env_file)
            missing = needed - keys.keys()
            if missing:
                raise ValueError("Credenziali richieste: " + ", ".join(sorted(missing)))
        if voice_only:
            print(material(project, plan["scenes"][0], "audio", keys))
            return
        materials = process_materials(plan, project, keys)
        if args.action == "sample":
            import render
            output_dir = project_path(project, "produzione/campioni")
            output_dir.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=output_dir) as temp:
                output = Path(temp) / "campione.mp4"
                render.render(plan, project, materials, output)
                probe_media(output, "video")
                target = output_dir / f"{args.scene}-{file_hash(output)[:16]}.mp4"
                output.replace(target)
            print(target)
        else:
            print(export(plan, project, materials, args.note))


if __name__ == "__main__":
    try:
        main()
    except ImportError as exc:
        sys.exit(f"Dipendenza Python assente: {exc.name}. Segui il setup della skill.")
    except (ValueError, KeyError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Produzione interrotta: {exc}")

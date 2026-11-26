"""Render a sequence of local clips/stills and its voice, graphics and mix to MP4."""
from importlib.util import find_spec
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def run_command(args, cwd=None):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, errors="replace")
    if result.returncode:
        detail = result.stderr.strip()[-1600:]
        raise RuntimeError(f"{args[0]}: {detail}")
    return result.stdout


def media_info(path):
    data = run_command(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                        "-of", "json", str(path)])
    return json.loads(data)


def seconds(info):
    return float(info.get("format", {}).get("duration") or 0)


def number(value, name, low=0, high=None):
    if isinstance(value, bool) or not isinstance(value, (float, int)) or not math.isfinite(value):
        raise ValueError(f"{name}: serve un numero finito")
    if value < low or (high is not None and value > high):
        raise ValueError(f"{name}: valore fuori intervallo ({value})")
    return value


def integer(value, name, low, high):
    if type(value) is not int:
        raise ValueError(f"{name}: serve un intero")
    return number(value, name, low, high)


def project_file(project, value):
    if not isinstance(value, str) or not value.strip() or Path(value).is_absolute():
        raise ValueError(f"Atteso un percorso relativo al progetto: {value!r}")
    path = (project / value).resolve()
    if not path.is_relative_to(project.resolve()) or not path.is_file():
        raise ValueError(f"File del progetto assente o esterno: {value}")
    return path


def color(value):
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"Colore non valido: {value!r}. Usare #RRGGBB")
    return value


def objects(data, key):
    rows = data.get(key, [])
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{key}: serve una lista di oggetti")
    return rows


def interval(row, key, duration=None):
    start = number(row.get("start", 0), f"{key}.start")
    end = number(row.get("end", duration), f"{key}.end") if "end" in row or duration is not None else None
    if end is not None and (end <= start or (duration is not None and end > duration + 0.001)):
        raise ValueError(f"{key}: controllare inizio e fine rispetto alla durata della scena")
    return start, end


def validate_text(row, key):
    if not isinstance(row.get("text"), str) or not row["text"].strip():
        raise ValueError(f"{key}.text deve contenere testo")


def validate_scene(scene, project, duration=None):
    if not isinstance(scene.get("text", ""), str):
        raise ValueError("text deve essere una stringa")
    if not isinstance(scene.get("video", {}), dict):
        raise ValueError("video deve essere un oggetto")
    if "duration" in scene:
        duration = number(scene["duration"], "duration", 0.01)
    video = scene.get("video", {})
    number(video.get("volume", 0), "video.volume", 0, 4)
    number(video.get("start", 0), "video.start")
    last_caption_end = 0
    for cue in objects(scene, "captions"):
        validate_text(cue, "captions")
        if "start" not in cue or "end" not in cue:
            raise ValueError("Ogni sottotitolo manuale richiede start ed end")
        start, last_end = interval(cue, "captions", duration)
        if start < last_caption_end:
            raise ValueError("Sottotitoli manuali sovrapposti o fuori ordine")
        last_caption_end = last_end
    if "captions" in scene:
        caption_words = " ".join(c["text"] for c in scene["captions"]).split()
        if caption_words != scene.get("text", "").split():
            raise ValueError("Le battute dei sottotitoli devono coprire l’intero text della scena")
    for overlay in objects(scene, "overlays"):
        validate_text(overlay, "overlays")
        interval(overlay, "overlays", duration)
        if overlay.get("position", "top") not in ("top", "middle", "bottom"):
            raise ValueError("overlays.position: usare top, middle o bottom")
    for rect in objects(scene, "highlights"):
        interval(rect, "highlights", duration)
        x, y, w, h = [number(rect.get(key), "highlights." + key, 0, 1) for key in ("x", "y", "w", "h")]
        if min(w, h) <= 0 or x + w > 1.000001 or y + h > 1.000001:
            raise ValueError("highlights: rettangolo esterno al fotogramma o vuoto")
        color(rect.get("color", "#FF9B36"))
    for effect in objects(scene, "effects"):
        project_file(project, effect.get("file"))
        at = number(effect.get("at", 0), "effects.at")
        if duration is not None and at >= duration:
            raise ValueError("effects.at eccede la durata della scena")
        number(effect.get("volume", 1), "effects.volume", 0, 4)


def load_fonts(style, width, project):
    try:
        from PIL import ImageFont
    except ImportError as exc:
        raise RuntimeError("Il montaggio richiede Pillow >= 10.1 nel Python della skill") from exc
    file = project_file(project, style["font_file"]) if "font_file" in style else None
    default = [
        Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arialbd.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ]
    file = file or next((candidate for candidate in default if candidate.is_file()), None)
    fonts = []
    for key, ratio in (("caption_size", 0.057), ("overlay_size", 0.068)):
        size = integer(style.get(key, max(12, round(width * ratio))), key, 5, width)
        fonts.append(ImageFont.truetype(str(file), size) if file else ImageFont.load_default(size=size))
    return fonts


def preflight(plan, project):
    for binary in ("ffmpeg", "ffprobe"):
        if not shutil.which(binary):
            raise RuntimeError(f"{binary} assente dal PATH")
    width = integer(plan.get("width", 720), "width", 32, 8192)
    height = integer(plan.get("height", 1280), "height", 32, 8192)
    if width % 2 or height % 2:
        raise ValueError("width e height devono essere pari per un MP4 H.264")
    integer(plan.get("fps", 30), "fps", 1, 120)
    style = plan.get("style", {})
    if not isinstance(style, dict):
        raise ValueError("style deve essere un oggetto")
    if style.get("fit", "contain") not in ("contain", "cover"):
        raise ValueError("style.fit: usare contain o cover")
    if style.get("caption_timing", "proportional") not in ("proportional", "speech"):
        raise ValueError("caption_timing: usare proportional o speech")
    for key in ("caption_color", "overlay_color", "outline_color", "background"):
        if key in style:
            color(style[key])
    load_fonts(style, width, project)
    music = plan.get("music")
    if music is not None:
        if not isinstance(music, dict):
            raise ValueError("music deve essere un oggetto")
        project_file(project, music.get("file"))
        number(music.get("volume", 0.1), "music.volume", 0, 4)
        number(music.get("fade_in", 0), "music.fade_in")
        number(music.get("fade_out", 0.35), "music.fade_out")
    scenes = objects(plan, "scenes")
    if not scenes:
        raise ValueError("Il piano deve contenere almeno una scena")
    if (style.get("caption_timing") == "speech"
            and any(s.get("text") and "captions" not in s for s in scenes)
            and find_spec("faster_whisper") is None):
        raise ValueError("Per allineare la voce installare faster-whisper o fornire captions con tempi espliciti")
    for scene in scenes:
        validate_scene(scene, project)


def auto_captions(text, duration):
    """Draft timings. For exact placement use editorial cues or speech alignment."""
    words = text.split()
    if not words:
        return []
    groups, current = [], []
    for word in words:
        if current and (len(current) >= 5 or len(" ".join(current + [word])) > 32):
            groups.append(" ".join(current))
            current = []
        current.append(word)
        if word.rstrip('"»”').endswith((".", "!", "?", ":", ";", ",")):
            groups.append(" ".join(current))
            current = []
    if current:
        groups.append(" ".join(current))
    weights = [len(group.replace(" ", "")) for group in groups]
    total = sum(weights)
    elapsed = 0
    cues = []
    for group, weight in zip(groups, weights):
        start = elapsed * duration / total
        elapsed += weight
        cues.append({"text": group, "start": start, "end": elapsed * duration / total})
    return cues


def draw_text(draw, text, font, color_value, outline, width, target_y):
    """Wrap by rendered pixel width and use an outline on variable backgrounds."""
    lines = []
    for paragraph in text.splitlines():
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}".strip()
            if draw.textlength(candidate, font=font) <= width * 0.87:
                line = candidate
                continue
            if line:
                lines.append(line)
            line = ""
            # A long unbroken word also has to fit on narrow mobile frames.
            for letter in word:
                if line and draw.textlength(line + letter, font=font) > width * 0.87:
                    lines.append(line)
                    line = ""
                line += letter
        lines.append(line)
    draw.multiline_text((width // 2, target_y), "\n".join(lines), font=font, anchor="mm",
                        align="center", fill=color_value, stroke_fill=outline,
                        stroke_width=max(1, round(font.size * 0.075)))


def graphics_track(scene, captions, duration, width, height, fps, style, fonts, work):
    """A VFR RGBA overlay: a single image per distinct visible state."""
    from PIL import Image, ImageDraw
    events = []
    for kind, rows in (("highlight", scene.get("highlights", [])),
                       ("overlay", scene.get("overlays", [])), ("caption", captions)):
        for row in rows:
            start, end = interval(row, kind, duration)
            events.append((round(start * fps), round(end * fps), kind, row))
    if not events:
        return None
    frames = max(1, round(duration * fps))
    boundaries = sorted({0, frames} | {t for a, b, _, _ in events for t in (a, b) if 0 < t < frames})
    listing = ["ffconcat version 1.0"]
    for index, (frame, next_frame) in enumerate(zip(boundaries, boundaries[1:])):
        canvas = Image.new("RGBA", (width, height))
        draw = ImageDraw.Draw(canvas)
        for start, end, kind, row in events:
            if not start <= frame < end:
                continue
            if kind == "highlight":
                x, y = row["x"] * width, row["y"] * height
                draw.rectangle((x, y, x + row["w"] * width, y + row["h"] * height),
                               outline=row.get("color", "#FF9B36"), width=max(2, width // 140))
                continue
            if kind == "caption":
                font, fill, y = fonts[0], style.get("caption_color", "#FFFFFF"), 0.85
            else:
                y = {"top": 0.14, "middle": 0.48, "bottom": 0.69}[row.get("position", "top")]
                font, fill = fonts[1], style.get("overlay_color", "#FFFFFF")
            draw_text(draw, row["text"], font, fill, style.get("outline_color", "#101010"),
                      width, int(height * y))
        image = f"frame-{index:05d}.png"
        canvas.save(work / image, compress_level=2)
        listing.extend([f"file {image}", f"option framerate {fps}",
                        f"duration {(next_frame - frame) / fps:.9f}"])
    listing.extend([f"file {image}", f"option framerate {fps}"])
    path = work / "graphics.ffconcat"
    path.write_text("\n".join(listing) + "\n", encoding="ascii")
    return path


def compile_scene(plan, scene, project, visual, voice, work, fonts):
    width, height, fps = plan.get("width", 720), plan.get("height", 1280), plan.get("fps", 30)
    style = plan.get("style", {})
    visual_info = media_info(visual)
    if not any(s["codec_type"] == "video" for s in visual_info["streams"]):
        raise ValueError("Il materiale visivo non contiene immagini")
    voice_duration = seconds(media_info(voice)) if voice is not None else None
    if voice_duration is not None and voice_duration <= 0:
        raise ValueError("La traccia voce deve avere durata positiva")
    v_duration = seconds(visual_info)
    v_start = scene.get("video", {}).get("start", 0)
    if v_start and (not v_duration or v_start >= v_duration):
        raise ValueError("video.start oltre la fine del materiale")
    duration = scene.get("duration", voice_duration or v_duration - v_start)
    if duration <= 0:
        raise ValueError("Per un’immagine senza voce specificare duration")
    if voice_duration and duration + 1 / fps < voice_duration:
        raise ValueError("La durata della scena taglierebbe la traccia voce")
    validate_scene(scene, project, duration)
    # Frame-align cuts, and use the same duration for the PCM audio bed.
    duration = math.ceil(duration * fps - 1e-6) / fps
    text = scene.get("text", "")
    if "captions" in scene:
        captions = scene["captions"]
    elif text.strip() and style.get("caption_timing") == "speech":
        from captions_align import align_captions
        alignment_audio = voice or visual
        if voice is None and v_start:
            alignment_audio = work / "alignment.wav"
            run_command(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(v_start), "-i", str(visual),
                         "-t", str(duration), "-map", "0:a:0", "-ac", "1", "-ar", "16000", str(alignment_audio)])
        captions = align_captions(text, alignment_audio, voice_duration or duration, plan.get("language", "it"))
    else:
        captions = auto_captions(text, voice_duration or duration)
    graphics = graphics_track(scene, captions, duration, width, height, fps, style, fonts, work)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
    if v_start:
        cmd.extend(["-ss", str(v_start)])
    cmd.extend(["-i", str(visual)])
    filters = []
    if style.get("fit") == "cover":
        sizing = f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}"
    else:
        bg = style.get("background", "#000000")[1:]
        sizing = (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                  f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=0x{bg}")
    filters.append(f"[0:v:0]{sizing},setsar=1,fps={fps},tpad=stop_mode=clone:stop_duration={duration},"
                   f"trim=duration={duration},setpts=PTS-STARTPTS[base]")
    next_input = 1
    video_label = "[base]"
    if graphics:
        cmd.extend(["-f", "concat", "-safe", "0", "-i", str(graphics)])
        filters.append(f"[base][{next_input}:v:0]overlay=eof_action=repeat:format=auto,format=yuv420p[vis]")
        next_input += 1
        video_label = "[vis]"
    cmd.extend(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"])
    filters.append(f"[{next_input}:a:0]atrim=duration={duration}[bed]")
    next_input += 1
    audio_inputs = ["[bed]"]
    video_volume = scene.get("video", {}).get("volume", 0 if voice is not None else 1)
    if video_volume and any(s["codec_type"] == "audio" for s in visual_info["streams"]):
        filters.append(f"[0:a:0]asetpts=PTS-STARTPTS,volume={video_volume}[orig]")
        audio_inputs.append("[orig]")
    if voice is not None:
        cmd.extend(["-i", str(voice)])
        filters.append(f"[{next_input}:a:0]asetpts=PTS-STARTPTS[voice]")
        audio_inputs.append("[voice]")
        next_input += 1
    for index, fx in enumerate(scene.get("effects", [])):
        cmd.extend(["-i", str(project_file(project, fx["file"]))])
        delay = round(fx.get("at", 0) * 1000)
        label = f"[fx{index}]"
        filters.append(f"[{next_input}:a:0]asetpts=PTS-STARTPTS,volume={fx.get('volume',1)},"
                       f"adelay={delay}:all=1{label}")
        audio_inputs.append(label)
        next_input += 1
    filters.append(f"{''.join(audio_inputs)}amix=inputs={len(audio_inputs)}:duration=first:normalize=0,"
                   "aformat=sample_rates=48000:channel_layouts=stereo[mix]")
    target = work / "scene.mkv"
    cmd.extend(["-filter_complex", ";".join(filters), "-map", video_label, "-map", "[mix]",
                "-t", str(duration), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", str(target)])
    run_command(cmd)
    return duration


def render(plan: dict, project: Path, materials: list, output: Path):
    """Build a full MP4 in scratch space. Publish it only after successful muxing."""
    project, output = Path(project).resolve(), Path(output).resolve()
    preflight(plan, project)
    if len(materials) != len(plan["scenes"]):
        raise ValueError("Numero di materiali diverso dal numero di scene")
    fonts = load_fonts(plan.get("style", {}), plan.get("width", 720), project)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".render-", dir=output.parent) as folder:
        work = Path(folder)
        entries = ["ffconcat version 1.0"]
        duration = 0
        for i, (scene, (visual, voice)) in enumerate(zip(plan["scenes"], materials)):
            local = work / f"scene-{i:04d}"
            local.mkdir()
            try:
                visual = Path(visual).resolve()
                voice = Path(voice).resolve() if voice is not None else None
                duration += compile_scene(plan, scene, project, visual, voice, local, fonts)
            except (ValueError, RuntimeError) as exc:
                raise ValueError(f"{scene.get('id', i+1)}: {exc}") from exc
            entries.append(f"file {local.name}/scene.mkv")
        (work / "assembly.ffconcat").write_text("\n".join(entries) + "\n", encoding="ascii")
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
               "-f", "concat", "-safe", "1", "-i", "assembly.ffconcat"]
        tracks = plan.get("music")
        if tracks:
            cmd.extend(["-stream_loop", "-1", "-i", str(project_file(project, tracks["file"]))])
            music_filter = f"[1:a:0]volume={tracks.get('volume',0.1)},atrim=duration={duration}"
            for key, direction in (("fade_in", "in"), ("fade_out", "out")):
                length = min(duration, tracks.get(key, 0 if key == "fade_in" else 0.35))
                if length:
                    start = duration - length if direction == "out" else 0
                    music_filter += f",afade=t={direction}:st={start}:d={length}"
            cmd.extend(["-filter_complex", music_filter + "[bg];[0:a:0][bg]amix=2:duration=first:normalize=0[a]",
                        "-map", "0:v:0", "-map", "[a]"])
        else:
            cmd.extend(["-map", "0:v:0", "-map", "0:a:0"])
        cmd.extend(["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-t", str(duration), "-movflags", "+faststart", "complete.mp4"])
        run_command(cmd, cwd=work)
        (work / "complete.mp4").replace(output)

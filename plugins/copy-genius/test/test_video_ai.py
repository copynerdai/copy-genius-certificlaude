"""Offline release regression: sample reuse, external jobs, revision history and real MP4."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parents[1] / "framework/skills/video-ai/tools"
sys.path.insert(0, str(TOOLS))
import produce
import providers


class ProductionTest(unittest.TestCase):
    def test_sample_batch_edit_reuse(self):
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory).resolve()
            (project / "brief").mkdir()
            clip = project / "demo.mp4"
            sound = project / "demo.wav"
            for source, output in [("color=c=navy:size=96x128:rate=10:duration=1", clip),
                                   ("sine=frequency=220:duration=1", sound)]:
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", source, str(output)], check=True)
            scene = {"id": "S01", "text": "Prima scena.",
                     "audio": {"type": "tts", "id": "test"},
                     "video": {"type": "generate", "model": "bytedance/seedance-2.0/text-to-video",
                               "prompt": "Un foglio su un tavolo.", "duration": 4}}
            plan = {"width": 96, "height": 128, "fps": 10, "scenes": [scene]}
            plan_file = project / "brief/scene.json"
            plan_file.write_text(json.dumps(plan), encoding="utf-8")

            def cli(action, *args):
                with patch.object(sys, "argv", ["produce", action, "--project", str(project), *args]):
                    produce.main()

            with patch.object(providers, "load_keys", return_value={"HF_KEY": "mock", "ELEVENLABS_API_KEY": "mock"}), \
                 patch.object(providers, "synthesize", side_effect=lambda settings, text, out, keys: shutil.copyfile(sound, out)) as tts, \
                 patch.object(providers, "generate_video", side_effect=lambda settings, root, out, keys, state: shutil.copyfile(clip, out)) as video:
                cli("check")
                cli("sample", "--scene", "S01")
                cli("run", "--approved")
                first, = (project / "versioni").glob("*-v1.0.mp4")
                before = first.read_bytes()
                scene["overlays"] = [{"text": "Titolo", "position": "top", "start": 0, "end": 0.8}]
                plan_file.write_text(json.dumps(plan), encoding="utf-8")
                cli("run", "--approved", "--note", "Aggiunto titolo")
                cli("run", "--approved")
                self.assertEqual(tts.call_count, 1)
                self.assertEqual(video.call_count, 1)
                self.assertEqual(len(list((project / "versioni").glob("*.mp4"))), 2)
                self.assertEqual(first.read_bytes(), before)
                second, = (project / "versioni").glob("*-v1.1.mp4")
                self.assertNotEqual(second.read_bytes(), before)
                self.assertIn("Aggiunto titolo", (project / "revisioni.md").read_text(encoding="utf-8"))

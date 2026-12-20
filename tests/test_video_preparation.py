"""Integration tests using real short FFmpeg-generated clips when available."""
import json
import os
from pathlib import Path
import pickle
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "port/ksre/tools"))
sys.path.insert(0, str(ROOT / "port/ksre/game/portmaster-packages"))
import mpv_prepare_core as prep
import pm_prepare


class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.ffmpeg = prep.find_encoder()
        except prep.PreparationError as exc:
            raise unittest.SkipTest(str(exc))
        cls.fixtures = tempfile.TemporaryDirectory(prefix="ksre-conversion-tests-")
        cls.sample = Path(cls.fixtures.name) / "source.mkv"
        subprocess.run([cls.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=640x480:rate=30",
                        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100", "-t", "2",
                        "-c:v", "mpeg4", "-q:v", "5", "-c:a", "libopus", str(cls.sample)], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.fixtures.cleanup()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ksre-preparation-")
        self.addCleanup(self.temp.cleanup)
        self.game = Path(self.temp.name) / "game"
        (self.game / "video").mkdir(parents=True)
        shutil.copy2(self.sample, self.game / "video/intro.mkv")
        self.source = prep.discover_sources(self.game)[0][0]
        self.profile = prep.profile_for_screen(640, 480)

    def dimensions(self, target):
        result = subprocess.run([self.ffmpeg, "-hide_banner", "-i", str(target), "-f", "null", "-"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        match = re.search(r"Video:.*?\b(\d+)x(\d+)(?:\s|,)", result.stderr)
        self.assertIsNotNone(match, result.stderr)
        return tuple(int(n) for n in match.groups())

    def test_four_three_matches_native_screen_and_reuses_cache(self):
        target = prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        self.assertEqual(self.dimensions(target), (640, 480))
        original_mtime = target.stat().st_mtime_ns
        with patch.object(prep.subprocess, "Popen", side_effect=AssertionError("Cached video re-encoded")):
            self.assertEqual(prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile), target)
        self.assertEqual(target.stat().st_mtime_ns, original_mtime)

    def test_anamorphic_widescreen_preserves_display_aspect(self):
        # The same 640x480 pixels with SAR 4:3 should display as 16:9.
        original = self.game / "video/intro.mkv"
        subprocess.run([self.ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y",
                        "-i", str(self.sample), "-vf", "setsar=4/3", "-c:v", "mpeg4",
                        "-c:a", "copy", str(original)], check=True)
        target = prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        self.assertEqual(self.dimensions(target), (640, 480))
        frame = subprocess.run([self.ffmpeg, "-v", "error", "-i", str(target), "-frames:v", "1",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout
        self.assertEqual(len(frame), 640 * 480 * 3)
        self.assertLess(max(frame[:640 * 48 * 3]), 5)  # top letterbox
        row = frame[240 * 640 * 3:241 * 640 * 3]
        self.assertGreater(max(row[:32 * 3]), 40)  # content reaches left edge
        self.assertGreater(max(row[-32 * 3:]), 40)  # and right edge


    def test_archive_source_is_extracted_and_cached(self):
        payload = self.sample.read_bytes()
        header_size = len(b"RPA-2.0 0000000000000000\n")
        index_offset = header_size + len(payload)
        archive = self.game / "videos.rpa"
        index = {"video/archived.mkv": [(header_size, len(payload))]}
        archive.write_bytes(("RPA-2.0 %016x\n" % index_offset).encode() + payload + zlib.compress(pickle.dumps(index, 2)))
        source = next(s for s in prep.discover_sources(self.game)[0] if s.name == "video/archived.mkv")
        before = archive.read_bytes()
        target = prep.prepare_one(self.game, source, self.ffmpeg, self.profile)
        self.assertEqual(self.dimensions(target), (640, 480))
        self.assertEqual(archive.read_bytes(), before)
        self.assertFalse(list(target.parent.glob(".prepare-*")))

    def test_backup_is_preferred_and_cache_survives_copy_to_sd(self):
        backup = self.game / "video-original/intro.mkv"
        backup.parent.mkdir()
        shutil.copy2(self.sample, backup)
        target = prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        metadata = json.loads(target.with_suffix(".mp4.json").read_text())
        self.assertEqual(metadata["source"]["path"], "video-original/intro.mkv")
        relocated = Path(self.temp.name) / "sd-game"
        shutil.copytree(self.game, relocated)
        new_source = prep.discover_sources(relocated)[0][0]
        self.assertIsNotNone(prep.prepared_movie(relocated, new_source, self.profile))

    def test_cancel_and_failed_rebuild_preserve_playable_video(self):
        target = prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        original = target.read_bytes()
        metadata = target.with_suffix(".mp4.json").read_bytes()
        cancelled = threading.Event()
        with self.assertRaises(prep.PreparationCancelled):
            prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile, force=True,
                             cancelled=cancelled.is_set,
                             report=lambda message: cancelled.set() if message.startswith("Converting") else None)
        with self.assertRaises(prep.PreparationError):
            prep.prepare_one(self.game, self.source, sys.executable, self.profile, force=True)
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(target.with_suffix(".mp4.json").read_bytes(), metadata)
        self.assertFalse(list(target.parent.glob(".prepare-*")))

    def test_changed_source_or_screen_invalidates_cache(self):
        prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        self.assertIsNone(prep.prepared_movie(self.game, self.source, prep.profile_for_screen(320, 240)))
        with self.source.loose_path.open("ab") as stream:
            stream.write(b"changed")
        self.assertIsNone(prep.prepared_movie(self.game, self.source, self.profile))

    def test_background_preparation_reuses_files_without_encoder(self):
        prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        manager = pm_prepare.AutoPreparer(self.game, ROOT / "port/ksre", os.environ)
        with patch.object(prep, "find_encoder", side_effect=AssertionError("Unnecessary encoder lookup")):
            job = manager.begin_all((640, 480))
            self.assertTrue(job.done.wait(3))
        self.assertIsNone(job.error)
        self.assertFalse(job.needs_work)
        self.assertTrue(Path(job.results["video/intro.mkv"]).is_file())
        self.assertIs(manager.begin_all((640, 480)), job)

    def test_first_start_prepares_all_and_next_start_needs_no_work(self):
        shutil.copy2(self.sample, self.game / "video/second.mkv")
        manager = pm_prepare.AutoPreparer(self.game, ROOT / "port/ksre", os.environ)
        with patch.object(prep, "find_encoder", return_value=self.ffmpeg):
            job = manager.begin_all((640, 480))
            self.assertTrue(job.done.wait(15))
        self.assertIsNone(job.error)
        self.assertEqual((job.total, job.completed, job.percent), (2, 2, 100))
        self.assertEqual(set(job.results), {"video/intro.mkv", "video/second.mkv"})
        with patch.object(prep, "find_encoder", side_effect=AssertionError("Cached startup converted")):
            next_job = pm_prepare.AutoPreparer(self.game, ROOT / "port/ksre", os.environ).begin_all((640, 480))
            self.assertTrue(next_job.done.wait(3))
        self.assertFalse(next_job.needs_work)
        self.assertIsNone(next_job.error)
        self.assertEqual(next_job.percent, 100)

    def test_normal_ks_mp4_sources_are_discovered(self):
        sample = self.game / "video/base_op_1.mp4"
        shutil.copy2(self.sample, sample)
        sources = prep.discover_sources(self.game)[0]
        source = next(s for s in sources if s.name == "video/base_op_1.mp4")
        target = prep.prepare_one(self.game, source, self.ffmpeg, self.profile)
        self.assertEqual(self.dimensions(target), (640, 480))

    def test_missing_encoder_finishes_batch_and_keeps_old_movies(self):
        original = self.source.loose_path.read_bytes()
        with patch.object(prep, "find_encoder", side_effect=prep.PreparationError("Encoder unavailable")):
            job = pm_prepare.AutoPreparer(self.game, ROOT / "port/ksre", os.environ).begin_all((640, 480))
            self.assertTrue(job.done.wait(3))
        self.assertTrue(job.planned.is_set())
        self.assertEqual(job.error, "Encoder unavailable")
        self.assertEqual(job.percent, 0)
        self.assertEqual(self.source.loose_path.read_bytes(), original)

    def test_interrupted_batch_resumes_only_pending_files(self):
        prep.prepare_one(self.game, self.source, self.ffmpeg, self.profile)
        cached = prep.output_path(self.game, self.source.name)
        old_mtime = cached.stat().st_mtime_ns
        shutil.copy2(self.sample, self.game / "video/pending.mkv")
        with patch.object(prep, "find_encoder", return_value=self.ffmpeg), \
                patch.object(prep, "prepare_one", wraps=prep.prepare_one) as convert:
            job = pm_prepare.AutoPreparer(self.game, ROOT / "port/ksre", os.environ).begin_all((640, 480))
            self.assertTrue(job.done.wait(10))
        self.assertIsNone(job.error)
        self.assertEqual(convert.call_count, 1)
        self.assertEqual(convert.call_args.args[1].name, "video/pending.mkv")
        self.assertEqual(cached.stat().st_mtime_ns, old_mtime)
        self.assertEqual(job.percent, 100)


if __name__ == "__main__":
    unittest.main()

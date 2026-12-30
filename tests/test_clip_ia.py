import tempfile
import unittest
from pathlib import Path

from clip_ia.analysis import heuristic_candidates
from clip_ia.config import Config, validate_config
from clip_ia.media import srt_time, write_srt
from clip_ia.utils import format_timestamp, parse_timestamp


class ConfigTests(unittest.TestCase):
    def test_validate_accepts_authorized_streamer(self):
        config = Config(
            raw={
                "streamers": [
                    {
                        "name": "Test",
                        "url": "https://youtube.com/@test",
                        "authorized": True,
                    }
                ],
                "analysis": {"provider": "heuristic"},
            },
            root=Path("."),
        )
        validate_config(config)

    def test_validate_rejects_missing_authorization(self):
        config = Config(
            raw={
                "streamers": [
                    {"name": "Test", "url": "https://youtube.com/@test"}
                ]
            },
            root=Path("."),
        )
        with self.assertRaises(ValueError):
            validate_config(config)


class UtilityTests(unittest.TestCase):
    def test_timestamp_formats(self):
        self.assertEqual(parse_timestamp("01:02"), 62)
        self.assertEqual(parse_timestamp("01:02:03"), 3723)
        self.assertEqual(format_timestamp(3723), "01:02:03")

    def test_srt_time(self):
        self.assertEqual(srt_time(3723.456), "01:02:03,456")


class AnalysisTests(unittest.TestCase):
    def test_heuristic_finds_marker_without_overlap(self):
        transcript = {
            "duration": 180,
            "segments": [
                {"start": 10, "end": 12, "text": "Oh my god, incroyable"},
                {"start": 100, "end": 102, "text": "Let's go, victory"},
            ],
        }
        clips = heuristic_candidates(transcript, 2)
        self.assertEqual(len(clips), 2)
        self.assertTrue(all(clip["end"] - clip["start"] >= 20 for clip in clips))

    def test_write_srt(self):
        transcript = {
            "segments": [
                {"start": 5, "end": 8, "text": "Bonjour"},
            ]
        }
        clip = {"start": 4, "end": 10}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "clip.srt"
            write_srt(transcript, clip, path)
            content = path.read_text(encoding="utf-8")
            self.assertIn("Bonjour", content)
            self.assertIn("00:00:01,000 --> 00:00:04,000", content)


if __name__ == "__main__":
    unittest.main()

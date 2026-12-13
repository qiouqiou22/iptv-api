import os
import tempfile
import unittest
from unittest.mock import patch

from utils.channel import get_primary_backup_channel_urls, write_channel_to_file
from utils.config import config
from utils.speed import sort_urls, sort_urls_key


class PlaylistSelectionTests(unittest.TestCase):
    def test_output_keeps_eight_lines_per_channel(self):
        sources = [(f"http://stream{i}.example/live.m3u8", None, "1280x720", "subscribe")
                   for i in range(10)]
        selected = get_primary_backup_channel_urls(sources, config.ipv_type_prefer, config.origin_type_prefer)
        self.assertEqual(len(selected), 8)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "result.txt")
            write_channel_to_file({"Test": {"CCTV-1": sources}}, path=path,
                                  url_selector=get_primary_backup_channel_urls)
            with open(path, encoding="utf-8") as result:
                self.assertEqual(sum(line.startswith("CCTV-1,") for line in result), 8)

    def test_speed_beats_resolution_for_sort_order(self):
        fast = {"speed": 1.0, "resolution": "1280x720", "origin": "subscribe"}
        slow = {"speed": 0.3, "resolution": "1920x1080", "origin": "subscribe"}
        self.assertGreater(sort_urls_key(fast), sort_urls_key(slow))

    def test_supply_keeps_failed_measurements_after_working_sources(self):
        sources = [("http://failed/live$cache:failed", None, None, "subscribe"),
                   ("http://working/live$cache:working", None, None, "subscribe")]
        measurements = {
            "failed": [{"speed": None, "delay": None, "resolution": None}],
            "working": [{"speed": 2.0, "delay": 20, "resolution": "1280x720"}],
        }
        with patch("utils.speed.cache", measurements):
            supplied = sort_urls("test", sources, supply=True, filter_speed=True, min_speed=1.5,
                                 filter_resolution=True, min_resolution=720)
            strict = sort_urls("test", sources, supply=False, filter_speed=True, min_speed=1.5,
                               filter_resolution=True, min_resolution=720)
        self.assertEqual([item[0] for item in supplied], ["http://working/live", "http://failed/live"])
        self.assertEqual([item[0] for item in strict], ["http://working/live"])


if __name__ == "__main__":
    unittest.main()

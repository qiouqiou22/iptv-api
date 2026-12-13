import os
import tempfile
import unittest

from utils.channel import get_primary_backup_channel_urls, write_channel_to_file
from utils.config import config
from utils.speed import sort_urls_key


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


if __name__ == "__main__":
    unittest.main()

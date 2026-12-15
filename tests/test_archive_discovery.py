import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import archive_discovery


class ArchiveDiscoveryTests(unittest.TestCase):
    def test_builds_year_partitions_and_author_paths(self):
        jobs = archive_discovery.build_jobs(2020, 2021)
        self.assertEqual(len(jobs), 6)
        self.assertEqual(jobs[0]["from"], "20200101")
        self.assertEqual(jobs[1]["to"], "20211231")
        self.assertEqual(jobs[-1]["matchType"], "prefix")
        self.assertTrue(any("corbin-shanklin" in job["label"] for job in jobs))

    def test_rejects_bad_year_range(self):
        with self.assertRaises(ValueError):
            archive_discovery.build_jobs(2022, 2021)

    def test_parses_rows_and_resume_key(self):
        payload = [
            ["timestamp", "original", "mimetype", "statuscode", "digest", "length"],
            ["20200101000000", "https://theilluminerdi.com/a/", "text/html", "200", "ABC", "100"],
            [],
            ["opaque-resume-key"],
        ]
        rows, key = archive_discovery.parse_cdx_json(payload)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["original"], "https://theilluminerdi.com/a/")
        self.assertEqual(key, "opaque-resume-key")

    def test_atomic_checkpoint_and_resume_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "checkpoint.json"
            inventory = Path(tmp) / "inventory.json"
            fake = [
                ["timestamp", "original", "mimetype", "statuscode", "digest", "length"],
                ["20200101000000", "https://theilluminerdi.com/a/", "text/html", "200", "ABC", "100"],
            ]
            with patch.object(archive_discovery, "fetch_page", return_value=fake):
                state = archive_discovery.run(checkpoint, inventory, 2020, 2020, max_pages=1)
            self.assertTrue(checkpoint.exists())
            self.assertTrue(inventory.exists())
            self.assertEqual(len(state["records"]), 1)
            self.assertEqual(state["job_index"], 1)


if __name__ == "__main__":
    unittest.main()

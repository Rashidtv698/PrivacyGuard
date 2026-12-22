import unittest
from io import BytesIO
from zipfile import ZipFile

from scripts.check_setup import check_dataset


class DatasetCheckTests(unittest.TestCase):
    def archive(self, offset=0):
        stream = BytesIO()
        with ZipFile(stream, "w") as archive:
            for i in range(115):
                archive.writestr(f"raw/sanitized_policies/{i}_example.html", "Policy")
                archive.writestr(f"raw/annotations/{i + offset}_example.csv", "1,2,3,4,5,6,7")
        return stream

    def test_matching_ids(self):
        check_dataset(self.archive())

    def test_mismatched_ids(self):
        with self.assertRaisesRegex(ValueError, "matching"):
            check_dataset(self.archive(1))

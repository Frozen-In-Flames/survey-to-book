"""Tests for the corpus manifest (corpus.json).

The manifest is the machine-readable record of every published
edition's status, and the training corpus for any model built on
this series is defined as exactly its training-eligible entries.
Until now that record lived only in the prose of DEFECTS.md and
the README, where a future book could ship without anyone
classifying its edition. These tests make the classification a
gate: every book directory under books/ and every book folder in
the reader library under docs/ must be covered by the manifest,
each book must have exactly one current edition, and the
training_eligible flag must agree with the status it is derived
from on every entry.
"""

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "corpus.json"
STATUSES = {"current", "superseded", "excluded"}
VERSION_RE = re.compile(r"^v\d+\.\d+\.\d+$")
REQUIRED_FIELDS = {
    "book", "genre", "directory", "slug", "version", "release_tag",
    "commit", "status", "training_eligible", "supersedes",
    "superseded_by", "notes",
}


def load_manifest():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


class TestManifestShape(unittest.TestCase):
    def test_every_entry_is_fully_classified(self):
        for entry in load_manifest()["editions"]:
            label = f"{entry.get('book')} {entry.get('version')}"
            missing = REQUIRED_FIELDS - set(entry)
            self.assertEqual(missing, set(),
                             f"{label}: missing fields {missing}")
            self.assertIn(entry["status"], STATUSES,
                          f"{label}: unrecognised status")
            self.assertTrue(entry["notes"].strip(),
                            f"{label}: notes must record the "
                            "edition's standing, defects included")
            self.assertRegex(entry["version"], VERSION_RE)
            self.assertEqual(entry["release_tag"], entry["version"],
                             f"{label}: release tag must match the "
                             "recorded version")

    def test_training_eligibility_is_derived_from_status(self):
        for entry in load_manifest()["editions"]:
            self.assertEqual(
                entry["training_eligible"],
                entry["status"] == "current",
                f"{entry['book']} {entry['version']}: "
                "training_eligible must be true exactly when the "
                "status is current")

    def test_no_duplicate_editions(self):
        seen = set()
        for entry in load_manifest()["editions"]:
            key = (entry["directory"], entry["version"])
            self.assertNotIn(key, seen,
                             f"duplicate manifest entry for {key}")
            seen.add(key)

    def test_supersession_links_agree(self):
        editions = load_manifest()["editions"]
        by_version = {(e["directory"], e["version"]): e
                      for e in editions}
        for entry in editions:
            label = f"{entry['book']} {entry['version']}"
            if entry["status"] == "superseded":
                self.assertIsNotNone(
                    entry["superseded_by"],
                    f"{label}: a superseded edition must name the "
                    "edition that supersedes it")
            for field, backfield in (("superseded_by", "supersedes"),
                                     ("supersedes", "superseded_by")):
                target_version = entry[field]
                if target_version is None:
                    continue
                target = by_version.get(
                    (entry["directory"], target_version))
                self.assertIsNotNone(
                    target,
                    f"{label}: {field} names {target_version}, "
                    "which has no manifest entry")
                self.assertEqual(
                    target[backfield], entry["version"],
                    f"{label}: supersession link with "
                    f"{target_version} is not reciprocal")


class TestManifestCoverage(unittest.TestCase):
    def test_every_book_directory_has_exactly_one_current_edition(self):
        editions = load_manifest()["editions"]
        book_dirs = sorted(
            d for d in (ROOT / "books").iterdir() if d.is_dir())
        self.assertTrue(book_dirs, "no book directories found")
        for book_dir in book_dirs:
            rel = book_dir.relative_to(ROOT).as_posix()
            entries = [e for e in editions
                       if e["directory"] == rel]
            self.assertTrue(
                entries,
                f"{rel}: published book has no corpus manifest "
                "entry; classify its edition in corpus.json")
            current = [e for e in entries
                       if e["status"] == "current"]
            self.assertEqual(
                len(current), 1,
                f"{rel}: exactly one edition must be current, "
                f"found {[e['version'] for e in current]}")

    def test_every_manifest_directory_exists(self):
        for entry in load_manifest()["editions"]:
            self.assertTrue(
                (ROOT / entry["directory"]).is_dir(),
                f"{entry['book']} {entry['version']}: manifest "
                f"names {entry['directory']}, which is not a "
                "directory in the repo")

    def test_every_library_book_is_in_the_manifest(self):
        slugs = {e["slug"] for e in load_manifest()["editions"]}
        library_dirs = sorted(
            d.name for d in (ROOT / "docs").iterdir() if d.is_dir())
        self.assertTrue(library_dirs, "no library books found")
        for slug in library_dirs:
            self.assertIn(
                slug, slugs,
                f"docs/{slug}: served by the reader library but "
                "absent from corpus.json")

    def test_every_release_tag_has_an_entry(self):
        try:
            result = subprocess.run(
                ["git", "tag", "--list"],
                cwd=ROOT, capture_output=True, text=True,
                timeout=30)
        except (OSError, subprocess.SubprocessError):
            self.skipTest("git is not available in this environment")
        if result.returncode != 0:
            self.skipTest("not a git work tree")
        versions = {e["version"]
                    for e in load_manifest()["editions"]}
        for tag in result.stdout.split():
            if VERSION_RE.match(tag):
                self.assertIn(
                    tag, versions,
                    f"release tag {tag} has no corpus manifest "
                    "entry; classify the edition it published")


if __name__ == "__main__":
    unittest.main()

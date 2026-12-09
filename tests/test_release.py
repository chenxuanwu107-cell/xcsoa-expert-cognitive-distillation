import json
from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import TemporaryDirectory
import unittest

from check_release import ROOT, check_git, check_links, check_tree, run_git, scan_text


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.candidate = Path(temp.name) / "candidate"
        copytree(ROOT, self.candidate, ignore=ignore_patterns(".git", "__pycache__"))

    def test_frozen_candidate_has_consistent_file_and_rights_records(self):
        result = check_tree(self.candidate)
        self.assertGreater(result["relative_links"], 15)
        self.assertEqual(result["issues"], [])

    def test_changed_payload_is_rejected(self):
        (self.candidate / "ROADMAP.md").write_text("Edited after freeze.")
        self.assertIn("ROADMAP.md: release record mismatch", check_tree(self.candidate)["issues"])

    def test_omitted_rights_row_is_rejected(self):
        path = self.candidate / "rights-manifest.json"
        ledger = json.loads(path.read_bytes())
        ledger["files"].pop()
        path.write_text(json.dumps(ledger))
        self.assertIn("rights-manifest: file set differs", check_tree(self.candidate)["issues"])

    def test_changed_inherited_license_is_rejected(self):
        path = self.candidate / "LICENSE"
        path.write_bytes(path.read_bytes().replace(b"worldwide, royalty-free", b"domestic, royalty-free", 1))
        self.assertIn("LICENSE: candidate license mismatch", check_tree(self.candidate)["issues"])

    def test_missing_and_escaping_references_are_rejected(self):
        names = {"docs/a.md": b"[x](../../secret.md) [y](missing.md) [z](../README.md#wrong)",
                 "README.md": b"# About"}
        issues, _ = check_links("docs/a.md", names)
        self.assertEqual(issues, [
            "docs/a.md: reference escapes release", "docs/a.md: missing relative target",
            "docs/a.md: missing anchor",
        ])

    def test_links_cannot_depend_on_files_outside_the_skill(self):
        files = {"skills/ecd/SKILL.md": b"[x](../../README.md)", "README.md": b"# About"}
        issues, _ = check_links("skills/ecd/SKILL.md", files)
        self.assertEqual(issues, ["skills/ecd/SKILL.md: reference outside standalone Skill"])

    def test_secret_scan_redacts_value(self):
        fake = "gh" + "p_" + "notARealToken" * 3
        issues = scan_text("fixture", fake.encode())
        self.assertEqual(issues, ["fixture:1: provider_credentials"])
        self.assertNotIn(fake, repr(issues))

    def test_github_noreply_identity_allowlist_and_private_email_blocks(self):
        self.assertEqual(
            scan_text("fixture", b"yidewen <227710604+chenxuanwu107-cell@users.noreply.github.com>"),
            [],
        )
        for bad in (
            "alice" + "@" + "gmail.com",
            "bob" + "@" + "company.com",
            "user" + "@" + "evil-users.noreply.github.com",
            "user" + "@" + "sub.users.noreply.github.com",
            "user" + "@" + "users.noreply.github.com.evil.com",
        ):
            self.assertEqual(scan_text("fixture", bad.encode()), ["fixture:1: private_email"])

    def test_private_asset_path_is_rejected(self):
        (self.candidate / "extra.sqlite").write_bytes(b"fictional data")
        self.assertIn("extra.sqlite: prohibited release path", check_tree(self.candidate)["issues"])

    def test_symbolic_link_is_rejected(self):
        (self.candidate / "alias.md").symlink_to(self.candidate / "README.md")
        self.assertIn("alias.md: non-regular entry", check_tree(self.candidate)["issues"])

    def test_unreachable_git_object_is_scanned(self):
        root = self.candidate
        run_git(root, "init", "-q", "-b", "main")
        run_git(root, "add", ".")
        run_git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@invalid",
                "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                "commit", "-qm", "Fixture candidate")
        self.assertEqual(check_git(root)["issues"], [])
        orphan = root.parent / "fixture.md"
        orphan.write_text("gh" + "p_" + "notARealToken" * 3)
        oid = run_git(root, "hash-object", "-w", str(orphan)).decode().strip()
        self.assertIn(f"blob {oid}:1: provider_credentials", check_git(root)["issues"])


class WorkshopWalkthrough(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((ROOT / "tests/workshop.json").read_bytes())
        cls.records = {record["id"]: record for record in cls.fixture["records"]}
        cls.expected = cls.fixture["expected"]

    def test_only_contemporaneous_source_supplies_options(self):
        known = [key for key, row in self.records.items()
                 if row["minute"] <= self.fixture["decision_minute"]]
        self.assertEqual(known, self.expected["at_time"])
        self.assertEqual(len(self.records[known[0]]["options"]), 2)
        self.assertEqual(self.records[self.expected["actual_action"]]["type"], "observed_opening")
        self.assertEqual(self.expected["coordinator_motive"], "UNKNOWN")
        self.assertEqual(self.expected["safety_outcome"], "UNKNOWN")

    def test_retelling_keeps_original_source_family(self):
        retelling = self.records["E4"]
        self.assertEqual(retelling["type"], "retelling")
        self.assertEqual(retelling["family"], self.records[retelling["parent"]]["family"])
        self.assertEqual(len({item["family"] for item in self.records.values()}), 3)

    def test_reversal_and_invariance_compare_to_same_baseline(self):
        baseline = self.expected["recommendation"]
        self.assertEqual(self.expected["irrelevant_colour_change"], baseline)
        self.assertNotEqual(self.expected["without_supervisor"], baseline)
        self.assertEqual(self.expected["no_options_source"], "UNKNOWN")
        self.assertEqual(self.fixture["model_behavior"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()

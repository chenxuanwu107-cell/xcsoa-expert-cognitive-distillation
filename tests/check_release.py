"""Check a local candidate or source archive. No network, models or installation."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
RULES = {
    "private_path": r'/(?:Users|home|private/tmp|Volumes|workspace|tmp)/[^\s"`<>]+|[A-Za-z]:\\Users\\[^\s"]+',
    "private_key_block": r"-----BEGIN [A-Z ]{0,35}PRIVATE KEY-----",
    "provider_credentials": r"\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|ASIA[A-Z0-9]{16}|AIza[\w-]{30,}|xox[baprs]-[\w-]{16,})\b",
    "credential_value": r"(?i)\bbearer\s+[\w.~+-]{16,}|\b(?:api[_-]?key|password|client[_-]?secret|access[_-]?token)\s*[:=]\s*[\"']?[\w+/=-]{16,}",
    "private_platform_locator": r"\b(?:ou_|oc_|cli_|libfile_)[A-Za-z0-9]{12,}\b|https://(?:drive|docs)\.google\.com/",
    "private_email": r"\b(?![0-9A-Za-z._+-]+@users\.noreply\.github\.com(?![A-Za-z0-9-]|\.[A-Za-z0-9.-]))[\w.+-]+@(?!(?:[\w-]+\.)*(?:invalid|example)\b)[\w.-]+\.[A-Za-z]{2,}\b",
    "internal_fingerprint": r"\b(?:original_workspace" r"_path|F7_EXACT_" r"REPORTS|RESEARCH_ONLY/" r"CANDIDATES|NEGATIVE_CONTROL_AUDIT\.json|DELTA_M2P\.txt|XUANWU_[A-Z0-9_]+)\b",
}
RULES = {name: re.compile(pattern) for name, pattern in RULES.items()}
DENIED_PATH = re.compile(
    r"(?i)(?:^|/)(?:\.env(?:[./]|$)|\.DS_Store$|\.agents/|\.codex/|\.aws/|\.git/|dist/|review/|private/|__pycache__/)"
    r"|(?:\.(?:zip|tar|gz|sqlite3?|db|pem|key|pdf|log|pyc|docx)|~)$"
)
LINK = re.compile(r"\[[^\]\n]+\]\((<?[^\s)>]+>?)(?:\s+\"[^\"]*\")?\)")
PUBLIC_LICENSE = "LICENSE"
INHERITED_SECTIONS = {
    PUBLIC_LICENSE: "912545e14da0423ce08d4496ff133a60f473d7d5a0b2252e50b1987f9e1af4d6",
    "legal/LICENSE-CANDIDATE.zh-CN.md": "1128f961f882fa2b7175fa15d38dd981732e8de312f36af6f34147e8aee79499",
}
RESEARCH = ["RESEARCH_CANDIDATE", "NOT_ACTIVE", "NOT_PRODUCTION_QUALIFIED"]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def scan_text(origin, data):
    """Emit rule and line only, including when input contains a credential."""
    try:
        decoded = data.decode("utf-8")
    except UnicodeDecodeError:
        return [f"{origin}: non-UTF-8 content"]
    if "\x00" in decoded:
        return [f"{origin}: binary content"]
    return [
        f"{origin}:{decoded.count(chr(10), 0, match.start()) + 1}: {rule}"
        for rule, pattern in RULES.items()
        for match in pattern.finditer(decoded)
    ]


def inventory(root):
    files, issues = {}, []
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if rel == ".git" and not path.is_dir():
            issues.append(".git: expected ordinary local Git directory")
        if rel == ".git" and path.is_symlink():
            issues.append(".git: symbolic link")
        if PurePosixPath(rel).parts[0] == ".git":
            continue
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            issues.append(f"{rel}: non-regular entry")
        elif DENIED_PATH.search(rel):
            issues.append(f"{rel}: prohibited release path")
        elif path.is_file():
            if path.suffix not in {".md", ".json", ".py"} and rel not in {PUBLIC_LICENSE, ".gitignore"}:
                issues.append(f"{rel}: unexpected file type")
            else:
                files[rel] = path.read_bytes()
                issues.extend(scan_text(rel, files[rel]))
    return files, issues


def anchor_ids(text):
    seen = Counter()
    for title in re.findall(r"^#{1,6}\s+(.+)$", text, re.M):
        base = re.sub(r"[^\w -]", "", title.replace("_", "").lower()).replace(" ", "-")
        count = seen[base]
        seen[base] += 1
        yield base if not count else f"{base}-{count}"


def check_links(origin, files):
    issues, count = [], 0
    for match in LINK.finditer(files[origin].decode("utf-8", errors="replace")):
        target = urlsplit(match[1].strip("<>"))
        if target.scheme or target.netloc:
            if target.scheme != "https" or not target.hostname or target.username or target.password:
                issues.append(f"{origin}: unsafe external link")
            continue
        count += 1
        parts = list(PurePosixPath(origin).parent.parts)
        path = unquote(target.path)
        if path.startswith("/") or "\\" in path:
            issues.append(f"{origin}: absolute local reference")
            continue
        for part in PurePosixPath(path).parts:
            if part == ".." and parts:
                parts.pop()
            elif part == "..":
                issues.append(f"{origin}: reference escapes release")
                break
            elif part != ".":
                parts.append(part)
        else:
            key = "/".join(parts) if path else origin
            if key not in files:
                issues.append(f"{origin}: missing relative target")
            elif origin.startswith("skills/ecd/") and not key.startswith("skills/ecd/"):
                issues.append(f"{origin}: reference outside standalone Skill")
            elif target.fragment and unquote(target.fragment) not in set(
                anchor_ids(files[key].decode("utf-8", errors="replace"))
            ):
                issues.append(f"{origin}: missing anchor")
    return issues, count


def check_license(files, release):
    issues = []
    for name, entry in release["license"].items():
        if name not in INHERITED_SECTIONS:
            issues.append("release-manifest: unexpected license file")
            continue
        content = files.get(name, b"")
        start, end = content.find(b"## 2."), content.find(b"## 10.")
        if sha256(content) != entry["sha256"] or not 0 < start < end:
            issues.append(f"{name}: candidate license mismatch")
        elif sha256(content[start:end]) != INHERITED_SECTIONS[name] or (
            entry["unchanged_sections_2_to_9_sha256"] != INHERITED_SECTIONS[name]
        ):
            issues.append(f"{name}: inherited license sections changed")
    if set(release["license"]) != set(INHERITED_SECTIONS):
        issues.append("release-manifest: missing license record")
    return issues


def check_tree(root=ROOT):
    files, issues = inventory(root)
    relative_links = 0
    for name in files:
        if name.endswith(".md") or name == PUBLIC_LICENSE:
            link_issues, count = check_links(name, files)
            issues.extend(link_issues)
            relative_links += count
    try:
        documents = {name: json.loads(data) for name, data in files.items() if name.endswith(".json")}
        release = documents["release-manifest.json"]
        rights = documents["rights-manifest.json"]
        rows = release["files"]
        indexed = {entry["path"]: entry for entry in rows}
        if len(indexed) != len(rows) or set(indexed) != set(files) - {"release-manifest.json"}:
            issues.append("release-manifest: file set differs")
        if release["file_count_including_manifest"] != len(files):
            issues.append("release-manifest: incorrect file count")
        if release["qualification"] != RESEARCH or release["license_effectiveness"] != "PENDING_EXPRESS_ADOPTION_AND_AUTHORIZED_PUBLICATION":
            issues.append("release-manifest: research or adoption status differs")
        for name, entry in indexed.items():
            data = files.get(name)
            if data is None or sha256(data) != entry["sha256"] or len(data) != entry["bytes"]:
                issues.append(f"{name}: release record mismatch")
        listed = re.findall(r"^- `([^`]+)`$", files["FILE_LIST.md"].decode(), re.M)
        if len(listed) != len(set(listed)) or set(listed) != set(files):
            issues.append("FILE_LIST: release inventory differs")
        right_paths = [entry["path"] for entry in rights["files"]]
        if len(right_paths) != len(set(right_paths)) or set(right_paths) != set(files):
            issues.append("rights-manifest: file set differs")
        for entry in rights["files"]:
            if not all(entry[key] for key in (
                "content_basis", "authority_status", "ecd_license_designation", "source", "treatment"
            )):
                issues.append(f'{entry["path"]}: incomplete rights record')
            if entry["third_party_material_bundled"] is not False:
                issues.append(f'{entry["path"]}: third-party payload needs separate review')
        issues.extend(check_license(files, release))
    except (AttributeError, KeyError, TypeError, ValueError):
        issues.append("malformed or missing release, rights or inventory data")
    skill = files.get("skills/ecd/SKILL.md", b"").decode("utf-8", errors="replace")
    frontmatter = re.match(r"\A---\nname: ecd\ndescription: ([^\n:]{20,1024})\n---\n", skill)
    if not frontmatter or not re.search(r"^# .+", skill, re.M):
        issues.append("skills/ecd/SKILL.md: invalid candidate frontmatter or entrypoint")
    skill_references = set(re.findall(r"\]\((references/[^)]+)\)", skill))
    expected = {name.removeprefix("skills/ecd/") for name in files if name.startswith("skills/ecd/references/")}
    if not expected or skill_references != expected:
        issues.append("skills/ecd/SKILL.md: supporting module coverage differs")
    return {"files": len(files), "relative_links": relative_links, "issues": issues}


def run_git(root, *args):
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    environment.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_LAZY_FETCH="1")
    return subprocess.run(
        ["git", "--no-optional-locks", "--no-replace-objects", "-C", str(root), *args],
        check=True, capture_output=True, env=environment,
    ).stdout


def check_git(root=ROOT):
    issues = []
    git_dir = root / ".git"
    if not git_dir.is_dir() or git_dir.is_symlink():
        return {"objects": 0, "issues": ["Git history check requires a local .git directory"]}
    for rel in ("objects/info/alternates", "shallow", "commondir"):
        if (git_dir / rel).exists() or (git_dir / rel).is_symlink():
            issues.append("Git history: inherited or incomplete object storage")
    if issues:
        return {"objects": 0, "issues": issues}
    try:
        run_git(root, "fsck", "--full", "--strict", "--no-reflogs")
        if len(run_git(root, "rev-list", "--all", "--parents").split()) != 1:
            issues.append("Git history: expected a single root commit")
        refs = run_git(root, "for-each-ref", "--format=%(refname)").decode().splitlines()
        allowed = {"refs/heads/main", "refs/tags/v0.1.0-rc.1", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"}
        if not set(refs) <= allowed or "refs/heads/main" not in refs:
            issues.append("Git history: unexpected refs")
        head = run_git(root, "rev-parse", "HEAD").strip()
        for ref in set(refs) & allowed:
            if run_git(root, "rev-parse", f"{ref}^{{commit}}").strip() != head:
                issues.append("Git history: ref differs from candidate commit")
        if run_git(root, "status", "--porcelain=v1", "--untracked-files=all").strip():
            issues.append("Git history: dirty checkout")
        commit_tree = dict(entry.split(b"\t", 1)[::-1] for entry in
                           run_git(root, "ls-tree", "-rz", "HEAD").split(b"\0") if entry)
        files, tree_issues = inventory(root)
        issues.extend(tree_issues)
        if set(commit_tree) != {name.encode() for name in files}:
            issues.append("Git history: tree differs from candidate inventory")
        for name, entry in commit_tree.items():
            if not entry.startswith(b"100644 blob ") or DENIED_PATH.search(name.decode()):
                issues.append("Git history: disallowed committed mode or path")
        objects = run_git(
            root, "cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)"
        ).decode().splitlines()
        commits = 0
        for entry in objects:
            oid, kind = entry.split()
            data = run_git(root, "cat-file", kind, oid)
            if kind == "tree":
                for line in run_git(root, "ls-tree", "-z", oid).split(b"\0"):
                    if line:
                        name = line.split(b"\t", 1)[1]
                        issues.extend(scan_text(f"tree {oid}", name))
                        if DENIED_PATH.search(name.decode("utf-8", errors="replace")):
                            issues.append(f"tree {oid}: prohibited path")
                continue
            if kind == "commit":
                commits += 1
            if kind in {"blob", "commit", "tag"}:
                issues.extend(scan_text(f"{kind} {oid}", data))
        if commits != 1:
            issues.append("Git history: found additional commit objects")
        return {"objects": len(objects), "issues": issues}
    except (subprocess.CalledProcessError, UnicodeError, ValueError):
        return {"objects": 0, "issues": issues + ["Git history: unable to verify objects and refs"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", action="store_true", help="also inspect the clean candidate Git history")
    args = parser.parse_args()
    result = check_tree()
    if args.git:
        git_result = check_git()
        result["git_objects"] = git_result["objects"]
        result["issues"].extend(git_result["issues"])
    result["status"] = "FAIL" if result["issues"] else "PASS"
    print(json.dumps(result, indent=2))
    return bool(result["issues"])


if __name__ == "__main__":
    sys.exit(main())

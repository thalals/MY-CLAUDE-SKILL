"""iCloud 백업 폴더와 이 Mac 의 스킬 폴더를 스킬마다 견줘 상태를 낸다. 읽기만 한다.

사용: python3 status.py [스킬 이름 ...] [--diff] [--local <경로>] [--icloud <경로>]

- 스킬 이름을 비우면 양쪽의 모든 스킬을 견준다.
- --diff 는 이름을 적은 스킬의 파일별 차이(한쪽에만 있는 파일, 내용이 다른 파일의 줄 차이)를 낸다.
- 스킬은 바로 아래에 SKILL.md 가 있는 폴더다. 그 밖의 폴더(계정에서 내려온 synced 등)는 건너뛴다.
- 내용은 파일별 해시로 견준다. .DS_Store, __pycache__, *.pyc 는 뺀다.
- 방향(어느 쪽이 새것인지)은 폴더 안 파일의 마지막 수정 시각으로 낸 추천이다. 복사만 해도 시각이 바뀔 수 있으니
  덮어쓰기 전에는 --diff 로 차이를 본다.
- iCloud 쪽에 아직 내려받지 않은 파일(.이름.icloud)이 있으면 '내려받는 중' 으로 내고 견주지 않는다.
- 다른 것이 사용자 홈 경로(/Users/<이름>)뿐이면 '경로만 다름' 으로 낸다. Mac 마다 사용자 이름이 달라 생기는 차이라
  어느 쪽으로도 옮기지 않는다.
"""
import argparse
import datetime
import difflib
import hashlib
import os
import re
import sys
import unicodedata

LOCAL = os.path.expanduser("~/.claude/skills")
ICLOUD = os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs/claude/skills")
SKIP_NAMES = {".DS_Store"}
SKIP_DIRS = {"__pycache__"}

SAME = "같음"
ICLOUD_ONLY = "iCloud 에만"
LOCAL_ONLY = "로컬에만"
ICLOUD_NEWER = "iCloud 가 새것"
LOCAL_NEWER = "로컬이 새것"
DOWNLOADING = "내려받는 중"
PATH_ONLY = "경로만 다름"
HOME_PATH = re.compile(rb"/Users/[A-Za-z0-9._-]+")


def nfc(text):
    return unicodedata.normalize("NFC", text)


def is_placeholder(name):
    return name.startswith(".") and name.endswith(".icloud")


def list_skills(root):
    """root 바로 아래에서 스킬 폴더와 스킬이 아닌 폴더를 가른다."""
    skills, others = set(), set()
    if not os.path.isdir(root):
        sys.exit(f"폴더가 없습니다: {root}")
    for name in os.listdir(root):
        path = os.path.join(root, name)
        if not os.path.isdir(path):
            continue
        entries = set(os.listdir(path))
        if "SKILL.md" in entries or ".SKILL.md.icloud" in entries:
            skills.add(name)
        else:
            others.add(name)
    return skills, others


def scan(skill_dir):
    """상대 경로 → (해시, 수정 시각, 전체 경로, 홈 경로를 지운 해시). 내려받지 않은 파일은 placeholders 에 모은다."""
    files, placeholders = {}, []
    for base, dirs, names in os.walk(skill_dir):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in names:
            if name in SKIP_NAMES or name.endswith(".pyc"):
                continue
            full = os.path.join(base, name)
            rel = nfc(os.path.relpath(full, skill_dir))
            if is_placeholder(name):
                placeholders.append(rel)
                continue
            with open(full, "rb") as handle:
                data = handle.read()
            digest = hashlib.sha256(data).hexdigest()
            homeless = hashlib.sha256(HOME_PATH.sub(b"/Users/~", data)).hexdigest()
            files[rel] = (digest, os.path.getmtime(full), full, homeless)
    return files, placeholders


def last_modified(files):
    if not files:
        return None
    return max(entry[1] for entry in files.values())


def fmt(ts):
    if ts is None:
        return "—"
    return datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def compare(name, local_root, icloud_root, local_skills, icloud_skills):
    in_local, in_icloud = name in local_skills, name in icloud_skills
    local_files = scan(os.path.join(local_root, name))[0] if in_local else {}
    icloud_files, placeholders = scan(os.path.join(icloud_root, name)) if in_icloud else ({}, [])
    result = {
        "name": name,
        "local": local_files,
        "icloud": icloud_files,
        "local_time": last_modified(local_files),
        "icloud_time": last_modified(icloud_files),
        "only_local": [],
        "only_icloud": [],
        "differ": [],
    }
    if placeholders:
        result["state"] = DOWNLOADING
        result["note"] = f"내려받지 않은 파일 {len(placeholders)}개"
        return result
    if not in_local and not in_icloud:
        sys.exit(f"양쪽 어디에도 없는 스킬입니다: {name}")
    if not in_local:
        result["state"] = ICLOUD_ONLY
        result["note"] = f"파일 {len(icloud_files)}개"
        return result
    if not in_icloud:
        result["state"] = LOCAL_ONLY
        result["note"] = f"파일 {len(local_files)}개"
        return result
    result["only_local"] = sorted(set(local_files) - set(icloud_files))
    result["only_icloud"] = sorted(set(icloud_files) - set(local_files))
    result["differ"] = sorted(
        rel for rel in set(local_files) & set(icloud_files) if local_files[rel][0] != icloud_files[rel][0]
    )
    changed = len(result["only_local"]) + len(result["only_icloud"]) + len(result["differ"])
    if changed == 0:
        result["state"] = SAME
        result["note"] = ""
        return result
    path_only = [rel for rel in result["differ"] if local_files[rel][3] == icloud_files[rel][3]]
    if len(path_only) == changed:
        result["state"] = PATH_ONLY
        result["note"] = f"홈 경로만 다른 파일 {changed}"
        return result
    result["state"] = ICLOUD_NEWER if result["icloud_time"] > result["local_time"] else LOCAL_NEWER
    parts = []
    if result["differ"]:
        parts.append(f"내용 다름 {len(result['differ'])}")
    if result["only_icloud"]:
        parts.append(f"iCloud 에만 {len(result['only_icloud'])}")
    if result["only_local"]:
        parts.append(f"로컬에만 {len(result['only_local'])}")
    if path_only:
        parts.append(f"그중 홈 경로만 다름 {len(path_only)}")
    result["note"] = ", ".join(parts)
    return result


def read_lines(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read().splitlines()
    except UnicodeDecodeError:
        return None


def print_diff(result):
    print(f"\n## {result['name']} — {result['state']}")
    for rel in result["only_icloud"]:
        print(f"- iCloud 에만 있는 파일: {rel}")
    for rel in result["only_local"]:
        print(f"- 로컬에만 있는 파일: {rel} (바꾸면 사라진다)")
    for rel in result["differ"]:
        local_lines = read_lines(result["local"][rel][2])
        icloud_lines = read_lines(result["icloud"][rel][2])
        print(f"\n### {rel}")
        if local_lines is None or icloud_lines is None:
            print("(글이 아닌 파일이라 줄 차이를 내지 않는다)")
            continue
        print("```diff")
        for line in difflib.unified_diff(local_lines, icloud_lines, "로컬", "iCloud", lineterm="", n=1):
            print(line)
        print("```")


def main():
    parser = argparse.ArgumentParser(description="iCloud 와 로컬 스킬 폴더의 상태를 견준다")
    parser.add_argument("names", nargs="*", help="견줄 스킬 이름. 비우면 전체")
    parser.add_argument("--diff", action="store_true", help="이름을 적은 스킬의 파일별 차이를 낸다")
    parser.add_argument("--local", default=LOCAL)
    parser.add_argument("--icloud", default=ICLOUD)
    args = parser.parse_args()
    if args.diff and not args.names:
        sys.exit("--diff 는 스킬 이름과 함께 씁니다")

    local_skills, local_others = list_skills(args.local)
    icloud_skills, icloud_others = list_skills(args.icloud)
    names = args.names or sorted(local_skills | icloud_skills)
    results = [compare(name, args.local, args.icloud, local_skills, icloud_skills) for name in names]

    print("| 스킬 | 상태 | 로컬 마지막 수정 | iCloud 마지막 수정 | 차이 |")
    print("|---|---|---|---|---|")
    for result in results:
        print(
            f"| {result['name']} | {result['state']} | {fmt(result['local_time'])} "
            f"| {fmt(result['icloud_time'])} | {result['note']} |"
        )
    skipped = sorted(local_others | icloud_others)
    if skipped and not args.names:
        print(f"\n스킬이 아니라 건너뜀(SKILL.md 없음): {', '.join(skipped)}")
    if args.diff:
        for result in results:
            if result["state"] in (ICLOUD_NEWER, LOCAL_NEWER, PATH_ONLY):
                print_diff(result)


if __name__ == "__main__":
    main()

"""polish-blog-draft 가 시작할 때 한 번 부른다. 읽기만 하고 아무것도 쓰지 않는다.

사용: python3 start.py [초안 파일 이름이나 경로] [--vault <볼트 경로>]

한 번의 출력에 오늘 날짜, 화법 노트 두 장의 판(크기와 짧은 해시), 저장 폴더에 이미 있는 파일 이름,
초안(정해지면 본문과 머리에 쓸 source 값, 아니면 후보 목록)을 낸다. 노트 본문은 내지 않는다(Read 로 읽는다).
- 초안 인자가 없으면 초안 폴더에서 아직 다듬지 않은 초안을 찾는다.
  '다듬은 초안' 은 저장 폴더의 어느 파일 머리 source 에 적힌 초안이다.
- 한글 파일 이름은 자모가 풀린 꼴로 저장되기도 해서, 이름을 견줄 때 꼴을 맞춘다.
"""
import argparse
import datetime
import hashlib
import re
import sys
import unicodedata
from pathlib import Path

VAULT = Path.home() / "Library" / "Mobile Documents" / "iCloud~md~obsidian" / "Documents" / "Obsidian"
MAX_DRAFT = 20_000  # bytes. 이보다 큰 초안은 본문을 내지 않고 경로만 낸다


def nfc(s):
    return unicodedata.normalize("NFC", s)


def polished_sources(post_dir):
    """저장 폴더의 파일 머리에서 source 값을 모은다: {source 값: 완성본 파일 이름}"""
    out = {}
    for p in sorted(post_dir.glob("*.md")):
        text = p.read_text(encoding="utf-8", errors="replace")[:6000]
        if not text.startswith("---"):
            continue
        m = re.search(r"(?m)^source:\s*'((?:[^']|'')*)'\s*$", text.split("\n---", 1)[0])
        if m:
            out[nfc(m.group(1).replace("''", "'"))] = nfc(p.name)
    return out


def drafts_in(draft_dir):
    if not draft_dir.is_dir():
        return []
    return [p for p in draft_dir.iterdir() if p.is_file() and not p.name.startswith(".")]


def find(arg, vault, draft_dir):
    """인자를 초안 파일로 푼다. (파일 또는 None, 어떻게 찾았는지)"""
    a = nfc(arg.strip())
    for cand in (Path(a).expanduser(), vault / a):
        if cand.is_file():
            return cand, "경로"
    files = drafts_in(draft_dir)
    exact = [p for p in files if a in (nfc(p.name), nfc(p.stem))]
    if len(exact) == 1:
        return exact[0], "초안 폴더의 파일 이름"
    key = re.sub(r"\s+", "", a)
    part = [p for p in files if key and key in re.sub(r"\s+", "", nfc(p.stem))]
    if len(part) == 1:
        return part[0], "초안 폴더에서 이름 일부로 찾음"
    if len(part) > 1:
        return None, "이름이 맞는 초안이 여럿: " + ", ".join(nfc(p.name) for p in part)
    return None, "그런 이름의 파일이 없다"


def source_value(path, vault):
    r = path.resolve()
    for base, prefix in ((vault.resolve(), ""), (Path.home(), "~/")):
        try:
            return prefix + nfc(str(r.relative_to(base)))
        except ValueError:
            pass
    return nfc(str(r))


def main():
    ap = argparse.ArgumentParser(description="polish-blog-draft 시작 정보")
    ap.add_argument("draft", nargs="*")
    ap.add_argument("--vault", default=str(VAULT))
    a = ap.parse_args()
    vault = Path(a.vault)
    blog = vault / "blog"
    draft_dir, post_dir = blog / "draft", blog / "post"

    print("# polish-blog-draft 시작")
    print("오늘:", datetime.date.today().isoformat())
    notes = [blog / "voice.md", blog / "samples.md"]
    missing = [p.name for p in notes if not p.is_file()]
    if missing:
        print("화법 노트 없음:", ", ".join(missing), "→ 멈추고 알린다")
        sys.exit(1)
    ver = hashlib.md5(b"".join(p.read_bytes() for p in notes)).hexdigest()[:8]
    print(f"노트 판: {ver} (voice.md {notes[0].stat().st_size:,} bytes, samples.md {notes[1].stat().st_size:,} bytes)")

    src = polished_sources(post_dir) if post_dir.is_dir() else {}
    posts = sorted(nfc(p.name) for p in post_dir.glob("*.md")) if post_dir.is_dir() else []
    print(f"저장 폴더: blog/post/ (이미 있는 파일 {len(posts)}개)")
    for n in posts:
        print("  -", n)

    arg = " ".join(a.draft).strip()
    chosen, how = None, ""
    if arg:
        chosen, how = find(arg, vault, draft_dir)
        if chosen is None:
            print(f"초안: 인자 '{arg[:60]}' 를 파일로 찾지 못했다({how}). 붙여 넣은 글이면 그 글이 초안이다")
    else:
        files = sorted(drafts_in(draft_dir), key=lambda p: -p.stat().st_mtime)
        todo = [p for p in files if source_value(p, vault) not in src]
        if len(todo) == 1:
            chosen, how = todo[0], "초안 폴더에 아직 다듬지 않은 초안이 하나"
        elif not todo:
            print(f"초안: 아직 다듬지 않은 초안이 없다(초안 폴더의 파일 {len(files)}개) → 초안을 달라고 한 줄로 묻는다")
        else:
            print(f"초안: 아직 다듬지 않은 초안이 {len(todo)}개 → 어느 것인지 묻는다(최근에 고친 순)")
            for p in todo:
                when = datetime.datetime.fromtimestamp(p.stat().st_mtime)
                print(f"  - {nfc(p.name)} ({p.stat().st_size:,} bytes, {when:%m-%d %H:%M})")
    if chosen is None:
        return
    sv = source_value(chosen, vault)
    size = chosen.stat().st_size
    when = datetime.datetime.fromtimestamp(chosen.stat().st_mtime)
    print(f"초안: {sv} ({how}, {size:,} bytes, 고친 때 {when:%m-%d %H:%M})")
    print("머리의 source 값: '" + sv.replace("'", "''") + "'")
    if sv in src:
        print(f"주의: 이 초안은 이미 다듬었다 → blog/post/{src[sv]}. 다시 다듬을지 그 완성본을 고칠지 묻는다")
    if size > MAX_DRAFT:
        print("초안이 커서 본문을 내지 않는다. Read 로 읽는다:", chosen)
        return
    print("===== 초안 본문 시작 =====")
    print(chosen.read_text(encoding="utf-8", errors="replace").rstrip("\n"))
    print("===== 초안 본문 끝 =====")


if __name__ == "__main__":
    main()

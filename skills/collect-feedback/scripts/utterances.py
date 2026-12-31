#!/usr/bin/env python3
"""한 대화에서 사용자가 한 말을 뽑는다. SKILL.md 끝에 끼워 넣어, 포크가 대화 원본을 뒤지지 않게 한다.

사용
  utterances.py <세션 ID>               발언 목록. 지난 수집 뒤의 발언은 직전 답의 앞뒤와 함께, 그 전 것은 한 줄로
  utterances.py <세션 ID> --show 3 5    그 번호의 발언, 직전 답, 다음 답을 길게
  --until 2026-12-30T06:53              그 시각(UTC)까지만 본다(지난 실행을 다시 재 볼 때)

담는 것: 입력한 글, 작업 중에 보낸 글, 질문 창에서 고른 답, 도구 실행을 거절하며 적은 글, 인자를 준 슬래시 명령, 중단.
끼워 넣는 명령이 실패하면 스킬이 통째로 열리지 않으므로 어떤 경우에도 0 으로 끝난다.
"""
import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.expanduser("~/.claude/projects")
CAP = 18000  # 이보다 길면 발언과 직전 답을 더 짧게 자른다
SAID = re.compile(r"the user said:\s*(.+)", re.S)


def kst(ts):
    return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().strftime("%m-%d %H:%M")


def cut(s, head, tail=0):
    s = re.sub(r"\n{2,}", "\n", s.strip())
    return s if len(s) <= head + tail + 20 else s[:head] + f" …({len(s) - head - tail:,}자 생략)… " + (s[-tail:] if tail else "")


def blocks(content):
    return [{"type": "text", "text": content}] if isinstance(content, str) else [b for b in content or [] if isinstance(b, dict)]


def human_text(s):
    """하니스가 넣은 글이면 None, 슬래시 명령이면 '/이름 인자' 로 바꾼 글."""
    s = re.sub(r"<system-reminder>.*?</system-reminder>", "", s, flags=re.S).strip()
    m = re.search(r"<command-name>(.*?)</command-name>", s, re.S)
    if m:
        a = re.search(r"<command-args>(.*?)</command-args>", s, re.S)
        a = a.group(1).strip() if a else ""
        name = "/" + m.group(1).strip().lstrip("/")
        return f"{name} {a}" if a or name == "/collect-feedback" else None
    if not s or re.match(r"<(local-command|task-notification|bash-|user-memory)|Caveat:|\[Image: |Tool loaded", s):
        return None
    return s


def load(path, until):
    said, runs, last = [], [], ""

    def add(ts, text, kind=""):
        text = human_text(text)
        if text is None:
            return
        if text.startswith("/collect-feedback"):
            runs.append(ts)
            if text == "/collect-feedback":
                return
        if any(x["text"] == text and abs(sec(x["t"]) - sec(ts)) < 600 for x in said[-3:]):
            return  # 작업 중에 보낸 글이 두 모양으로 남은 것
        said.append({"t": ts, "text": text, "kind": kind, "prev": last, "next": ""})

    for line in open(path, errors="ignore"):
        try:
            o = json.loads(line)
        except ValueError:
            continue
        ts = o.get("timestamp") or ""
        if o.get("isSidechain") or (until and ts and ts > until):
            continue
        t, a = o.get("type"), o.get("attachment") or {}
        if t == "assistant":
            for b in blocks((o.get("message") or {}).get("content")):
                if b.get("type") == "text" and b["text"].strip():
                    last = b["text"]
                    if said:
                        said[-1]["next"] = last
                elif b.get("type") == "tool_use" and b.get("name") == "Skill" and (b.get("input") or {}).get("skill") == "collect-feedback":
                    runs.append(ts)
        elif t == "attachment" and a.get("type") == "queued_command":
            if a.get("commandMode", "prompt") == "prompt" and (a.get("origin") or {}).get("kind", "human") == "human":
                p = a.get("prompt")
                add(ts, "\n".join(b.get("text", "") for b in blocks(p)), "작업 중")
        elif t == "user" and not o.get("isMeta") and not o.get("isCompactSummary"):
            if (o.get("origin") or {}).get("kind", "human") != "human":
                continue
            r = o.get("toolUseResult")
            if isinstance(r, dict) and isinstance(r.get("answers"), dict):
                add(ts, "\n".join(f"{q} → {v}" for q, v in r["answers"].items()), "질문 창")
                continue
            bs = blocks((o.get("message") or {}).get("content"))
            txt = "\n".join(b.get("text", "") for b in bs if b.get("type") == "text")
            if txt.strip():
                add(ts, txt + (" [그림]" if any(b.get("type") == "image" for b in bs) else ""))
            for b in bs:
                if b.get("type") == "tool_result" and b.get("is_error"):
                    m = SAID.search("\n".join(x.get("text", "") for x in blocks(b.get("content"))))
                    if m:
                        add(ts, m.group(1), "도구 거절")
    return said, runs


def sec(ts):
    return datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def main():
    argv = sys.argv[1:]
    until = argv.pop(argv.index("--until") + 1) if "--until" in argv else ""
    show = [int(x) for x in argv[argv.index("--show") + 1:] if x.isdigit()] if "--show" in argv else []
    sid = argv[0] if argv and re.fullmatch(r"[0-9a-f-]{8,36}", argv[0]) else ""
    found = glob.glob(f"{ROOT}/*/{sid}*.jsonl") if sid else []
    note = ""
    if not found:
        here = os.path.join(ROOT, re.sub(r"[^A-Za-z0-9]", "-", os.getcwd()))
        found = sorted(glob.glob(here + "/*.jsonl"), key=os.path.getmtime)[-1:]
        note = f" (세션 ID 로 찾지 못해 이 폴더에서 가장 최근에 바뀐 대화를 읽음. 받은 값: {sid or argv[:1]})"
    if not found:
        print("대화 원본을 찾지 못했다. ~/.claude/projects 아래에서 이 대화의 .jsonl 을 직접 찾는다.")
        return
    said, runs = load(found[0], until)
    if show:
        for n in show:
            if 1 <= n <= len(said):
                x = said[n - 1]
                print(f"[{n}] {kst(x['t'])} {x['kind']}\n### 직전 답\n{cut(x['prev'], 3000, 2500)}\n### 사용자\n{cut(x['text'], 6000)}\n### 다음 답\n{cut(x['next'], 1200, 300)}\n")
        return
    # 지난 수집: 그 뒤로 사용자가 말을 한 마지막 수집. 지금 도는 수집은 뒤에 말이 없으므로 걸리지 않는다.
    prev = max((r for r in runs if said and r < said[-1]["t"]), default="")
    old, new = [i for i, x in enumerate(said) if x["t"] <= prev], [i for i, x in enumerate(said) if x["t"] > prev]
    head = f"대화 {os.path.basename(found[0])[:8]} · 발언 {len(said)}개" + (f" · 지난 수집 {kst(prev)}" if prev else " · 지난 수집 없음") + note
    for u, p in ((1200, 360), (800, 240), (500, 160), (300, 80), (160, 0)):
        out = [head]
        if old:
            out.append(f"\n지난 수집 전 발언 {len(old)}개(앞 90자):")
            out += [f"[{i + 1}] {kst(said[i]['t'])} {cut(said[i]['text'], 90)}".replace("\n", " ") for i in old]
        out.append(f"\n이번에 볼 발언 {len(new)}개:")
        for i in new:
            x = said[i]
            if p and x["prev"]:
                out.append("\n  (직전 답) " + cut(x["prev"], p // 3, p - p // 3).replace("\n", " "))
            out.append(f"[{i + 1}] {kst(x['t'])}{' ' + x['kind'] if x['kind'] else ''} | {cut(x['text'], u * 3 // 4, u // 4)}")
        s = "\n".join(out)
        if len(s) <= CAP:
            break
    print(s[:CAP + 2000])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001 - 끼워 넣는 명령은 실패로 끝나면 안 된다
        print(f"발언을 뽑지 못했다({type(e).__name__}: {e}). 대화 원본을 직접 읽는다.")

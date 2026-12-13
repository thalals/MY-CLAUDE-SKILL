---
name: sync-icloud-skills
description: Use when skills kept in the iCloud backup folder (claude/skills) are missing or outdated on this Mac. Compares the iCloud folder with ~/.claude/skills skill by skill, copies iCloud-only skills to this Mac, and replaces older local copies after showing the diff and getting confirmation. Local-only or locally newer skills are left to backup-to-icloud.
when_to_use: |
  아래 중 하나라도 해당하면 호출한다.
  - "iCloud 스킬 싱크 맞춰줘", "iCloud 에 있는 스킬 가져와", "스킬 동기화해줘", "다른 맥에서 만든 스킬이 안 보여"
  - `/reload-skills` 를 해도 iCloud 에 있는 스킬이 목록에 없거나 옛 내용으로 돌 때
  - 새 Mac 이나 오래 쓰지 않은 Mac 에서 스킬을 복원할 때
argument-hint: "[스킬 이름 ...] (비우면 전체)"
---

# iCloud 스킬 → 이 Mac 으로 맞추기

iCloud 백업 폴더의 스킬을 이 Mac 의 `~/.claude/skills/` 와 견줘, 없는 스킬은 가져오고 옛 판은 확인을 받고 바꾼다. Claude Code 는 `~/.claude/skills/` 만 읽으므로 iCloud 에만 있는 스킬은 가져오기 전에는 쓸 수 없다. 반대 방향(이 Mac → iCloud)은 `backup-to-icloud` 가 맡는다.

## 사용법

- `/sync-icloud-skills` — 모든 스킬을 견주고 맞춘다
- `/sync-icloud-skills record-obsidian pr-summary` — 적은 스킬만 맞춘다

| 이름 | 경로 |
|---|---|
| iCloud | `~/Library/Mobile Documents/com~apple~CloudDocs/claude/skills/` |
| 로컬 | `~/.claude/skills/` |
| 바꾸기 전 판을 두는 곳 | `~/.claude/skills-replaced/<스킬>-<날짜시각>/` |

## 실행 절차

### 1단계: 상태 재기

```bash
python3 ~/.claude/skills/sync-icloud-skills/scripts/status.py [스킬 이름 ...]
```

스킬마다 상태, 양쪽의 마지막 수정 시각, 차이 나는 파일 수가 표로 나온다. 스크립트는 읽기만 한다. 이 표를 그대로 사용자에게 보인다.

### 2단계: 상태별로 할 일 정하기

| 상태 | 뜻 | 할 일 | 묻는가 |
|---|---|---|---|
| 같음 | 내용이 같다 | 없음 | — |
| iCloud 에만 | 이 Mac 에 없다 | 가져온다(3단계 가) | 묻지 않는다. 더하기만 하는 일이다 |
| iCloud 가 새것 | 내용이 다르고 iCloud 쪽을 나중에 고쳤다 | 차이를 보이고 바꾼다(3단계 나) | 묻는다. 이 Mac 의 판이 바뀐다 |
| 로컬이 새것 | 내용이 다르고 이 Mac 쪽을 나중에 고쳤다 | 가져오지 않는다. `backup-to-icloud` 로 올릴 대상이라고 알린다 | — |
| 로컬에만 | iCloud 에 없다 | 가져올 것이 없다. `backup-to-icloud` 대상이라고 알린다 | — |
| 경로만 다름 | 내용은 같고 사용자 홈 경로(`/Users/<이름>`)만 다르다. Mac 마다 사용자 이름이 달라서 생긴다 | 없음. 가져오지 않는다. `backup-to-icloud` 로 올리면 다른 Mac 에서 경로가 깨진다고 알린다 | — |
| 내려받는 중 | iCloud 폴더에 아직 내려받지 않은 파일이 있다 | 복사하지 않는다. `brctl download "<iCloud 스킬 폴더>"` 를 실행하고 1단계부터 다시 한다 | — |

'iCloud 가 새것' 과 '로컬이 새것' 은 수정 시각으로 낸 추천이다. 바꾸기 전에 아래 명령으로 차이를 읽는다.

```bash
python3 ~/.claude/skills/sync-icloud-skills/scripts/status.py <스킬 이름> --diff
```

차이를 읽고 가른다.

| 차이의 모양 | 판단 |
|---|---|
| iCloud 쪽에만 새 내용이 있다 | iCloud 판으로 바꾼다 |
| 로컬 쪽에만 새 내용이 있다(시각 추천이 틀렸다) | 바꾸지 않는다. '로컬이 새것' 으로 다룬다 |
| 양쪽에 서로 다른 새 내용이 있다 | 바꾸지 않는다. 어느 쪽에 무엇이 있는지 보이고 사용자가 고르게 한다 |

'iCloud 가 새것' 인 스킬은 스킬마다 '무엇이 달라지는지 한 줄' 을 표로 모아 한 번에 묻는다. 사용자가 고른 것만 바꾼다.

### 3단계: 가져오기

가. iCloud 에만 있는 스킬

```bash
IC="$HOME/Library/Mobile Documents/com~apple~CloudDocs/claude/skills"
rsync -a --exclude .DS_Store --exclude __pycache__ "$IC/<스킬>/" "$HOME/.claude/skills/<스킬>/"
```

나. iCloud 가 새것인 스킬(사용자가 확인한 것만)

```bash
mkdir -p "$HOME/.claude/skills-replaced"
mv "$HOME/.claude/skills/<스킬>" "$HOME/.claude/skills-replaced/<스킬>-$(date +%Y%m%d-%H%M%S)"
rsync -a --exclude .DS_Store --exclude __pycache__ "$IC/<스킬>/" "$HOME/.claude/skills/<스킬>/"
```

이 Mac 의 옛 판은 지우지 않고 `~/.claude/skills-replaced/` 로 옮긴다. 이 폴더는 스킬로 읽히지 않고 iCloud 로도 올라가지 않는다.

### 4단계: 확인

1. 1단계 명령을 다시 돌려 가져온 스킬이 모두 '같음' 인지 본다. 아니면 멈추고 보고한다.
2. 가져온 스킬에 다른 사용자 이름의 홈 경로가 있는지 본다.

   ```bash
   grep -rhoE "/Users/[A-Za-z0-9._-]+" "$HOME/.claude/skills/<스킬>" | sort | uniq -c | grep -v "/Users/$USER\$"
   ```

   `-h` 를 빼면 파일 경로에 든 이 Mac 의 사용자 이름 때문에 결과가 늘 비어 나온다.

   있으면 `grep -rnE "/Users/<다른 이름>/" "$HOME/.claude/skills/<스킬>"` 로 그 줄을 보이고, 사용자가 확인하면 이 Mac 의 홈 경로로 바꾼다. 그 경로를 쓰는 스킬은 바꾸기 전에는 이 Mac 에서 돌지 않는다. 바꾼 스킬은 다음부터 '경로만 다름' 으로 나온다.

   ```bash
   grep -rlE "/Users/<다른 이름>/" "$HOME/.claude/skills/<스킬>" | while read -r f; do sed -i '' "s|/Users/<다른 이름>/|$HOME/|g" "$f"; done
   ```
3. 가져온 스킬이 이 Mac 에 없는 것을 요구하는지 본다. 스킬 폴더의 `.md` 전체에서 아래를 찾아 이 Mac 에 있는지 확인한다. 없는 것은 설치하지 않고 보고에 적는다.

   ```bash
   grep -rnE "훅|hook|settings\.json|LaunchAgents|crontab" "$HOME/.claude/skills/<스킬>" --include='*.md' | cut -c1-200
   grep -rhoE "(~|/Users/$USER)/[A-Za-z0-9/_.~-]+" "$HOME/.claude/skills/<스킬>" --include='*.md' | sort -u
   ```

### 5단계: 보고

- 처음 상태 표(1단계)와 한 일(가져온 스킬, 바꾼 스킬, 옛 판을 옮긴 경로)
- 하지 않은 것과 이유(로컬이 새것, 로컬에만, 내려받는 중, 사용자가 고르지 않은 것)
- 4단계에서 나온 것(다른 사용자 경로와 바꿨는지, 이 Mac 에 없는 훅·예약 작업·저장소)
- '경로만 다름' 인 스킬이 있으면 그 이름과, 사용자 이름을 박지 않고 `$HOME` 으로 쓰면 차이가 없어진다는 것
- 마지막 줄: 사용자가 `/reload-skills` 를 실행해야 가져온 스킬이 목록에 나온다

## 규칙

- 이 Mac 의 스킬을 바꾸는 일은 차이를 보이고 확인을 받은 뒤에만 한다. 더하기만 하는 일(iCloud 에만 있는 스킬 가져오기)은 묻지 않는다.
- 이 Mac 에만 있는 스킬과 스킬이 아닌 폴더(`synced` 같은 계정 연동 폴더)는 건드리지 않는다. 지우지도 않는다.
- iCloud 폴더는 읽기만 한다. iCloud 로 올리는 일은 `backup-to-icloud` 가 한다.
- 내려받지 않은 파일이 있는 스킬은 일부만 복사하지 않는다. 내려받은 뒤 다시 한다.
- 가져온 스킬의 내용은 사용자 홈 경로 말고는 고치지 않는다. 홈 경로도 확인을 받고 바꾼다. 훅 등록이나 예약 작업처럼 이 Mac 에 없는 것은 설치하지 않고 보고에 적는다.
- `CLAUDE.md` 와 `style/` 은 이 스킬의 대상이 아니다. `style/` 은 iCloud 를 직접 읽고, `CLAUDE.md` 는 `backup-to-icloud` 가 다룬다.
- 상태 계산은 `scripts/status.py` 로만 한다. 눈으로 폴더를 견줘 판단하지 않는다.

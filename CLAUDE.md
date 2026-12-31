# Global Instructions

## 사용자 스타일 참조 파일

- 스타일 폴더: `/Users/hyeongminpark/Library/Mobile Documents/com~apple~CloudDocs/claude/style/`
- 세션을 시작하면 **`index.md` 만** 읽는다. 읽는 법, 우선순위 테마, 주제 파일 목록(파일 — 읽는 때)이 있다.
- 주제 파일(`code/*.md`, `work/*.md`)은 `index.md` 의 '작업별 최소 세트' 표에서 지금 작업 행의 '반드시' 파일을 작업 전에 읽고, '해당하면' 은 조건이 맞는 것만 읽는다. 폴더 전체를 미리 읽지 않는다.
- 어느 행인지 애매하거나 표에 없는 작업이면 추측하지 말고, 읽을 후보 파일과 추천을 한 줄로 내어 작업 전에 사용자에게 묻는다.
- 서브에이전트에 코드·문서 작업을 맡길 때는 프롬프트에 읽을 주제 파일 경로를 적는다.
- 압축된 대화는 요약의 '적용 중인 스타일 규칙' 으로 이어 간다. 요약에 그것이 없거나 다른 행의 작업을 시작할 때만 파일을 다시 읽는다.
- 사용자에게 보이는 글(완료 보고·질문·도구 호출 사이의 한 줄 안내)은 모두 한국어로 쓴다. 세부는 스타일 `work/reporting.md` "영어로 보고·안내하지 않기" 항목.

## 피드백 수집 규칙

대화 중 사용자가 피드백에 해당하는 발언을 하면, `/collect-feedback` 스킬을 통해 스타일 폴더의 주제 파일에 반영한다.

**호출 시점(트리거)의 단일 소스는 `collect-feedback` 스킬 frontmatter 의 `when_to_use`** — 스킬 목록으로 매 세션 노출되므로 여기에 중복 기재하지 않는다. 트리거 변경은 스킬 파일에서만 한다.

**주의:** `/exit`, `/clear`, `Ctrl+C` 는 CLI가 즉시 처리하므로 피드백 수집 불가. 종료 전 `/collect-feedback` 을 먼저 실행하거나 종료 의사를 메시지로 전달할 것.

세부 수집 대상, 분류 기준, 업데이트 방식은 `collect-feedback` 스킬 참조.

## iCloud 백업 규칙

`~/.claude/CLAUDE.md` 나 `~/.claude/skills/` 를 고치면 그 자리에서 차례로 한다. iCloud 경로는 `/Users/hyeongminpark/Library/Mobile Documents/com~apple~CloudDocs/claude/` 다.

1. 고친 `CLAUDE.md` 또는 `skills/<이름>/` 만 iCloud 의 같은 자리에 복사한다. 지운 스킬은 거기서도 지운다.
2. 개인 저장소 `~/Desktop/hmin/MY-CLAUDE-SKILL` 의 `README.md`(iCloud 에는 없다)를 본다. 스킬을 더하거나 지웠거나 하는 일·단계·결과물이 달라졌으면 그 스킬 절과 구성 표를 맞춘다.
3. `bash "$HOME/Desktop/hmin/MY-CLAUDE-SKILL/.sync/sync.sh" -m "<무엇을 왜 바꿨는지 한 줄>"` 로 GitHub 에 올린다. `-m` 이 커밋 제목이다(예: `create-jira-ticket: 호출 문구를 when_to_use 로 옮김`).

iCloud `claude/` 아래는 모두 GitHub 로 올라간다. 볼트 노트(사용자가 따로 관리한다), 회사 자료, 그 사본과 묶음(백업 포함)은 두지 않는다. 묶음 파일은 복사에서 빠지고, 그 밖의 바이너리가 섞이면 sync.sh 가 커밋하지 않고 멈춘다(종료 코드 4, 이유는 `.sync/sync.log`).

## 꺼 둔 스킬과 커넥터

30일 동안 쓰지 않은 스킬과 MCP 는 `~/.claude/settings.json` 의 `skillOverrides`, `deniedMcpServers`, `enabledPlugins` 로 껐다(2026-12-31 사용자 결정). 요청에 필요하면 꺼 둔 것과 되살릴 줄을 알린다. 하니스는 이 커넥터를 '조직 정책이 막았다' 고 안내하지만 관리자가 아니라 이 설정이 막은 것이다.

## 시스템 사전 (Obsidian record)

- 볼트: `/Users/hyeongminpark/Library/Mobile Documents/iCloud~md~obsidian/Documents/Obsidian` (경로에 공백이 있어 따옴표로 감싼다)
- OMS(iic-oms)의 동작, 저장소 밖 호출자·구독자, 상태·불변식, 관장 범위, 결정 이유를 답하거나 코드를 바꾸기 전에 record 를 본다. 입구는 `record/IICombined.Co/OMS/index-guide.md` 이고, 질문에 경로·토픽·env 키·클래스·티켓 키가 있으면 `record/` 를 그 문자열로 먼저 검색한다.
- 업무 개념(클레임, 교환, 재고 등)이나 연동 상대(SAP, SSG 등)로 찾을 때는 볼트 루트 `tag-guide.md` 에서 태그를 골라 그 파일의 '찾는 법' 대로 daily 주제와 record 노트를 검색한다. 태그로 못 찾으면 지도로 찾는다.
- 믿는 순서: 지금 코드(origin/develop)·실측 > record > daily history > 저장소 docs·auto memory 의 시스템 사실. 서로 다르면 사용자에게 알린다.
- record 노트를 근거로 쓰기 전에 frontmatter `basis` 이후 변경을 본다: `git log --oneline <basis sha>..origin/develop -- <paths>`. 저장소 위치: iic-oms `/Users/hyeongminpark/Desktop/iic/iic-oms`, oms-adapter `/Users/hyeongminpark/Desktop/iic/oms-adapter`
- 지난 작업의 경위는 `daily history/index-guide.md`(시스템별)·`date-guide.md`(날짜별)에서 찾고, 날짜 노트(`daily history/YYYY/MM/YYYY-MM-DD.md`)는 `## ` 줄로 주제를 찾아 그 범위만 읽는다.
- 대화를 기록하거나 record 를 고칠 때는 `record-obsidian` 스킬로 한다. 규칙 본문은 `daily history/SKILL.md`·`record/SKILL.md` 이다. record 의 설계(시스템 폴더 안의 폴더 구성·노트 종류·배치 규칙·새 노트, 새 시스템 사전)는 에이전트가 관리하고 찾기 효율이 나아지는 쪽으로 바로 고친다(2026-12-07 사용자 위임). 그 밖의 볼트 기록 체계(공통 규칙 파일, `record-obsidian` 스킬, 사용자가 정한 것)를 바꾸자는 제안은 볼트 루트 `proposals.md` 에 올려 사용자 확인을 받은 뒤 반영한다. 다른 스킬·스타일 규칙 변경은 여기에 올리지 않는다(스킬은 style `work/skill.md`).
- 서브에이전트에 시스템 질문을 맡길 때는 볼트 경로와 입구 경로를 프롬프트에 적는다.

# Compact instructions

요약에 아래 둘을 꼭 넣는다. 규칙 파일을 다시 읽지 않고 작업을 잇기 위한 것이다.

- 적용 중인 스타일 규칙: 이 작업에 실제로 걸리는 것만 10줄 안으로, 출처 파일 경로와 함께
- 사용자가 이 대화에서 준 지시·결정·정정: 뒤집힌 것은 마지막 것만

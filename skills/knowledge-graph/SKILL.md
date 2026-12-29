---
name: knowledge-graph
description: "Use when a pile of documents or a code repository has to be connected and asked across: a knowledge graph of contracts, minutes, mails, papers, tickets, reports or source code; who and what is linked, what a change breaks, why, contradictions, a map."
---

# Knowledge Graph

You read the documents once and write down who and what is in them and how they are connected, each fact with its sentence. After that, questions that run across many documents are answered in seconds, with sources, in every later conversation.

`K=<this folder>/scripts/kg.py` (Python only, nothing to install). A graph is one folder, `/workspace/knowledge/<name>/`.

**Start with `python3 $K list`.** If a graph already covers the question, go to [Answer](#answer).

**Is a graph worth it?** Reading a pile into a graph costs about what reading it once costs. For one question about documents a search can find and you can read in one go (about 50,000 tokens), just read them: the answer is as good. Build when they will keep asking, when the links run through documents that do not share words, when the pile keeps growing, or when they want to see the connections.

**Source code** needs no reading: `add 이름 /path/to/repo` connects files, functions, calls, API addresses, screens and DB tables of 20 languages by itself in under a minute, and links the documents that mention them. Then `impact 이름 함수나표나주소` answers "what breaks if I change this". How to work with it, and with decisions, issues and incidents beside the code: [code.md](references/code.md).

## Build

```bash
python3 $K add 계약 /workspace/자료/계약서 /workspace/자료/메일 --about "2023–2025 공급 계약과 관련 메일"
python3 $K read 계약 --sample          # openings from all over the pile, to plan with
python3 $K plan 계약 plan.md
python3 $K read 계약 --batches 8       # eight reading files; facts go beside them
python3 $K learn 계약                  # takes in every .facts file, says what to look at again
python3 $K review 계약                 # doubles, relation words, contradictions
python3 $K fix 계약 fixes.txt
python3 $K themes 계약 && python3 $K map 계약 --title "공급 계약 지식 그래프" --png
```

1. **Add.** Folders, repositories or files: PDF, Word, Excel, PowerPoint, HWP/HWPX, CSV, text, web pages, mail, JSON. Files elsewhere first come here through their skill (`google-workspace`, `notion`, `atlassian`, `synology-smb-storage`). It names what it could not read: scans and photos go through `clawpod-ocr`, then add that text. Text search works from this moment, so answer an urgent question right away.
2. **Plan.** Read the sample, think of the ten questions these people will ask, and write only the kinds of names and relations those answers need ([plan.md](references/plan.md), with ready plans by material). A good plan matters more than anything else here.
3. **Read.** Each reading file holds the rules, your plan, names already known, and about 8,000 tokens of source. One to three files: read them yourself. More: helpers in parallel, four at a time with two or three files each, `sessions_spawn` with
   > Read `<path>/read/0004.md` completely and follow it: write everything its passages say into `<path>/read/0004.facts`. Then the same with 0005.md. Do not run other commands. Answer only: done, and what was unclear.

   Do the first file yourself and `learn` it, so that helpers see your names. `learn` after every round; names it already knows appear in the next files, so later rounds fit better. Settle what helpers report as unclear (is an approved change mail a fact or a plan?), once for all, in the plan and with `fix`.
4. **Look again** at what `learn` prints: lines it could not take, facts whose sentence is not in the source, passages with many names and few facts.
5. **Review.** This decides the quality. Read the list of names, not only the suggested pairs: `Wondermove` and `원더무브` only you can see. Join, split and rename in `fixes.txt` ([forms](references/plan.md#고치기)); keep one word per relation. Never join because it might be so: open the source (`show`). `undo` takes the last `fix` back.
6. **Name the themes**, one line each from what `themes` prints. Then the map; open the PNG and look at it.
7. **Remember it**: save with `memory_remember` that this graph exists, what it covers and until when, so that you use it in later conversations.

**A very large pile** (`add` prints how many reading files are left; one is about 8,000 tokens in and 2,000 to 4,000 out): say the size, then begin with what matters most, by folder or file name `read --docs 계약서/ 변경 --batches 8`, or by subject `read --about "해지 위약금 담당자" --batches 8`. Known names are found in unread passages too, and `find` always searches the full text, so a partly read graph already answers. Read the rest in further rounds, or when a question touches it.

## Answer

**1. Ask the graph where to look:** `find 계약 "질문 그대로" "다른 말로 한 번 더" "영문이나 줄임말"`. It prints names, connected facts, and the list 읽을 문서 with sizes.

**2. Read those documents whole:** `open 계약 문서이름 문서이름`. The answer is written from the documents, not from facts or fragments: conditions, contradictions and who said it stand between the lines. Up to about 50,000 tokens read them all; above that begin with the first ones and use the commands below to choose. Large output: two or three documents to a command.

**3. Use the graph for what reading does not give:**

| The question | Commands |
|---|---|
| All, every, how often, nothing left out | `scan 계약 위약금 "liquidated damages" [--also 한빛] [--docs 메일/]`: every sentence in the whole pile, also in documents nobody has read |
| What does this change or failure affect | `impact 계약 세라테크`: everything that leans on it, step by step (`--relation "만드는 곳" "쓰는 부품"` follows only these) |
| How are these two connected | `path 계약 김민수 "정산 지연 사고"` |
| Who or what appears in several of these stories | `common 계약 "A 소송\|원고 이름" "B 인수\|B사"`: give each story its key words; reads which names have a part in both |
| All about one name, since when | `show 계약 한빛물류`, `timeline 계약 한빛물류` |
| How many, total, ranking, table | `sql 계약 "select w.object, count(*), sum(n.number) from now n join now w on w.subject=n.subject and w.relation='담당' where n.relation='금액' group by 1 order by 3 desc"` (`--csv 표.csv`). `fact` holds every fact, `now` only the latest of each name and relation marked `[하나]` in the plan: use `now` for sums, or changed amounts count twice. Columns of both: `id` (12 is `f12`) `subject subject_kind relation object object_kind value number start until nature sources doc`; `thing`: `name kind note facts passages other_names theme`; `passage`: `id` (12 is `p12`) `doc date place heading text read` |
| Do the documents disagree | `review`, the last sections; then both documents |
| What is all this about | `themes` with their summaries |

**4. Before you send it,** hold the answer against the graph: is every connected fact from `find` in it or left out on purpose, does `scan` with the key words show a place you have not seen?

- **Follow the chain.** Take the names one answer gives into the next command until every link has a source.
- **Time.** Several values for one thing: the latest dated one is the present state; mention the change. A signed document beats a mail or a remark. Undecided: show both. For who is responsible now, also look at the person: `show` tells whether they left or moved. A document's date is not the date of what it tells.
- **Standing in one text is not a connection.** A weekly digest puts strangers side by side: open the place before you call it a link.
- **Not in there** is an answer: say what you searched. Never fill in from general knowledge.
- **Say it** as: the answer in one or two sentences, the chain or table, who said it where it is a claim, then sources as document and place (`계약서/GR-2025-007.pdf 3쪽`), and what is inferred. No `f12`, `p45` or `T3` for the user.

## Keep

- New or changed documents: the same `add` again; only what changed is read again (`read`, `learn`, a short `review`). For a folder that keeps growing, offer a weekly `cron` job that does this and reports what is new or contradicts.
- What you learn from the user ("한빛은 2025년에 대진으로 이름을 바꿨어") goes in as a small text file of its own, then `add`.
- `remove 계약 계약서/GR-1.pdf` takes a document and everything only it said out.

**Deliver** `지식그래프.html` (opens anywhere, offline: search, groups, sources, way between two names) with the PNG in the message, and the three most surprising connections with their sources. On a Workboard card record the HTML and any CSV as files. A colleague agent gets the whole graph as one file, `graph.db`, put into its own `/workspace/knowledge/<name>/`.

For what you remember yourself use memory search. A tidy drawn relationship chart: `diagram`. Research on the web: `verified-research`, its notes can be added here.

_The old `memory-graph` skill is replaced by this one: if its nightly cron job (`memory-graph…`) is still there, delete the job. Memory itself is untouched._

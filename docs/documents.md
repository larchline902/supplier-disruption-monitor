# Documents

Format of the playbooks, contracts and policies in `data/docs/*.md`. Retrieval (`src/sdm/retrieval.py`) parses these files, cuts them into one chunk per clause and cites clauses by ID. All content is invented for the course; no real contract text.

## File layout

```
---
doc_id: CT-S01
type: contract
supplier_id: S01
part_family: mcu
effective_date: 2025-01-01
title: Supply agreement, Renesas Electronics
supersedes: CT-S01-2023
---
Optional preamble.

## C-S01-FM-1 Force majeure: definition
Clause text.

## C-S01-FM-2 Force majeure: notice
Clause text.
```

## Frontmatter
Between two `---` lines, one `key: value` per line. Values may be quoted with `'` or `"`.

| Key | Required | Rule |
|---|---|---|
| `doc_id` | yes | Unique across `data/docs/`. Contracts `CT-<supplier>`, playbooks `PB-<topic>`, policies `PF-<family>-<topic>`; an outdated version adds its year, e.g. `CT-S01-2023`. |
| `type` | yes | `playbook`, `contract` or `policy`. |
| `effective_date` | yes | ISO date. |
| `title` | yes | Plain title. |
| `supplier_id` | no | An `S..` ID from `data/company/suppliers.csv`, for documents about one supplier. |
| `part_family` | no | For documents about a family of parts, e.g. `mcu`, `magnets`, `cells`. |
| `supersedes` | no | The `doc_id` of the version this document replaces. The replaced document stays in the folder, is marked superseded and ranks after current documents. |

## Clauses
- A clause starts at a line that begins with a clause ID in heading, bold, list or bracket form. The canonical form is a level-2 heading: `## C-S01-FM-1 Force majeure: definition`. The text after the ID is the clause heading.
- Also accepted at line start, so documents in other markup still parse: any heading level, bold (`**C-S01-FM-2**` or `**C-S01-FM-2.**`), a list item (`- C-S01-FM-2`, `1. C-S01-FM-2`) and brackets (`[C-S01-FM-2]`). In these forms the rest of the line is clause text.
- A clause ID inside running text (`as set out in C-S01-FM-2`), or bare at the start of a wrapped line, is a reference, not a new clause. Write lists of references as running text, not as `- C-..` list items, because a list item starts a clause.
- Clause ID: `C-<scope>-<topic>-<n>`. Scope is the supplier (`S01`) or the document kind (`PB` playbook, `PF` policy for a part family); topic is a short code (`FM` force majeure, `AL` allocation, `SI` site incident, `MAG` magnets). Examples: `C-S01-FM-2`, `C-PB-SI-3`, `C-PF-MAG-1`.
- Clause IDs are unique across all current documents. A superseded document may repeat its successor's clause IDs; its chunks get the ID `<doc_id>:<clause_id>` so both versions can be indexed.
- Other headings (`## 3. Force majeure`) are section titles: they end the open clause, are not part of any clause's text and become the heading of the clauses under them that have none of their own.
- One rule per clause. Keep clauses under about 200 words; a longer clause is split into overlapping windows when indexed.

## Preamble
Text that is outside every clause, without its headings: before the first clause, or between a section title and the next clause. If not empty it is indexed as its own chunk, `<doc_id>-preamble`.

## Encoding and line endings
UTF-8, LF or CRLF; both line endings parse the same.

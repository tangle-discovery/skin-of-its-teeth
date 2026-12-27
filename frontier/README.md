# What is known, what is argued, what we worked out ourselves
`../frontier.jsonl` holds one row per claim (`merge.py` puts it together from the files here). Keys: `id, kind, claim, who, when, how_found_out, physics, our_model {says, text, file}, source {title, author, year, page, url, words}, also [more sources], where (the part of the machine a visitor meets it at), looked (what we searched), page_line`.

| kind | means |
|---|---|
| craft | what hands know |
| settled | known, and taught today or in print |
| disputed | two people contradict each other about the same thing; the row has `side_a`, `side_b` and a `test` |
| open | we searched, say where, and found no published answer |
| ours | our own calculation; nobody outside has checked it |

`words` are copied from a source we opened. No source, no row. What the source says and what we reasoned ourselves are kept apart. On 24 December 2026 outside readers opened the first fifteen sources again; thirteen rows said more than their source and were corrected.
`edge/` holds our own questions: predictions written first, then the runs, then what came out.

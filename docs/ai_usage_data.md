# AI usage log: data (member #5)

| Tool | What it was used for | Part of the project | Team member | How the output was checked |
|---|---|---|---|---|
| Claude | Step-by-step plan for the data work; setup help (Python, Git, GitHub upload) | Planning / setup (no code) | Dilruba Şeker | Followed the steps myself; every command was run and its output checked. |
| Claude | Checked 23 collected Turkish receipts for suitability and personal data, renamed them TR001–TR023, removed metadata, masked remaining card numbers with black boxes | data/turkish/images/ | Dilruba Şeker | Looked at every photo; removed TR013 (customer data), an exchange slip (no total) and an unreadable receipt. A teammate's review found missed card digits; they were masked and re-checked. |
| Claude | Drafted the labelling rules (v1 → v1.2) | data/etiketleme_kurallari.md | Dilruba Şeker | Discussed with members #4 and #6; v1.2 company rule tested on real examples before any measurement. |
| Claude | Drafted ground-truth labels for the 22 Turkish receipts | data/turkish/labels.jsonl, data/scripts/make_labels.py | Dilruba Şeker | Compared every label with its photo by hand. |
| Claude | Wrote the SROIE conversion and sanity-check scripts | data/scripts/prepare_sroie.py, data/scripts/check_labels.py | Dilruba Şeker | Ran on all 347 receipts; every flagged row was checked against the photo (1 label error fixed: B1750 → 81750; 4 duplicate pairs and false alarms documented). |
| Claude | Drafted the question-answering test set (24 questions) | data/qa/ | Dilruba Şeker | Compared every question and answer with its receipt photo. |
| Claude | Reviewed teammates' code for compatibility with the data (read only) | Review (no code) | Dilruba Şeker | Team tests that use the data pass; findings sent to the owners, who made their own changes. |

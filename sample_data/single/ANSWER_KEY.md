# Answer key: single

Fictional artist "Teodor Quill" on fictional label "Lantern Ward Records". One track. The rules and consistency checks must find **nothing** here; the two issues below are subtle and only the AI pass should catch them (as notes or warnings, never errors).

`tests/test_answer_keys.py` checks these rows with the AI pass on in demo mode (replayed from `demo_cache/`).

| # | Location | Field | Rule | Planted error |
| --- | --- | --- | --- | --- |
| 1 | track 1 | producers | ai.typo | Producer "Nadia Fonatine" is likely a typo of "Nadia Fontaine" |
| 2 | track 1 | title | ai.capitalisation | Title "The lAst Ferry Home" has odd capitalisation ("lAst") |

# Answer key: messy album

Fictional artist "Marlowe Vance" on fictional label "Saltglass Records". Twelve tracks with exactly **15 planted errors**. Track 1 is clean on purpose.

The release has one cover image, so errors 14 and 15 are both on `cover.png` (1000 × 960 px): it is below the 3000 px minimum and it is not square.

`tests/test_answer_keys.py` reads the table below and checks that every row is found (same rule id, same location).

| # | Location | Field | Rule | Planted error |
| --- | --- | --- | --- | --- |
| 1 | track 3 | isrc | isrc.format | ISRC `QZ-XQ7-25-0203` has 11 characters after removing hyphens (needs 12) |
| 2 | track 8 | isrc | consistency.duplicate_isrc | ISRC `QZ-XQ7-25-00207` is also used by track 7 |
| 3 | release | upc | upc.check_digit | UPC `196734028815` has a wrong check digit (should end in 3) |
| 4 | track 4 | writers | splits.total | Writer splits add up to 90% |
| 5 | track 5 | writers | splits.total | Writer splits add up to 110% |
| 6 | track 6 | title | title.no_promo_words | Title contains "(Official Audio)" |
| 7 | track 9 | title | title.no_all_caps | Title "NEON PROMISES" is in ALL CAPS |
| 8 | track 10 | title | title.feat_format | Title uses "ft. Juno Vale" instead of "(feat. Juno Vale)" |
| 9 | track 11 | primary_artists | consistency.name_spelling | Main artist spelled "Marlow Vance" here, "Marlowe Vance" everywhere else |
| 10 | track 2 | featured_artists | consistency.feat_missing_credit | Title names "Mira Solen" as featured, but she is not in featured_artists |
| 11 | release | explicit | explicit.rollup | Release is not marked explicit, but track 12 is |
| 12 | track 12 | writers | writers.required | Track has no writer |
| 13 | release | release_date | release_date.not_past | Release date 2025-11-07 is in the past |
| 14 | release | cover_art_path | artwork.min_size | Cover art is 1000 × 960 px (minimum 3000 × 3000) |
| 15 | release | cover_art_path | artwork.square | Cover art is not square (1000 × 960) |

# The guide's first-hour split

This delivery changes the guide's files and its tooling before rewriting its opening or repairing the wrong-guess audit. The entry page links ten topic pages. Input, menus and sound share one page; compiler refusals, screenshots and inspection share the testing page.

The first commit teaches `docs/guide.py` to discover every Markdown page below `docs/guide/`, without a page list. Program and window names are unique across pages, file blocks still match their source, and guide-to-guide links and anchors are checked. The three source-copy generators and the inspector's yard extraction find their program wherever it lives. API generation reads its examples from source files and needs no path change.

`sack new` copies the topic tree, including nested pictures, beside `docs/guide.md`. Its project instructions name that tree. The unit test follows a relative topic link, its picture and its backlink in the copied files. The real-new-game check also compares every copied topic file with its source. No website files were changed; no `guide.md` links were found in the website source.

The second commit moves existing content. The only new prose is topic titles, navigation, and the final What next links. Existing linked anchors for fonts and frame layers remain at the end of the entry page; the getting-started heading remains in place. Relative Markdown links follow their new page locations.

The [conservation ledger](guide-first-hour-move.json) records all 296 original prose and marker paragraphs and all 50 fenced blocks. Every original paragraph retains its original multiplicity, after normalizing whitespace and Markdown link destinations. Every fenced program and command block is byte-identical. Nothing was removed, so the `removed_because` list is empty. Run `python docs/guide_move.py` on the move commit, or `python docs/guide_move.py --ref COMMIT` after later guide edits.

The six Python checks pass. Ignoring topic discovery deliberately makes five fail. The new offline-copy regression passes, and disabling topic copying deliberately makes it fail. All three source-copy generators are idempotent after the move. Marker, link, API and diff checks pass. The complete tool package passes 188 tests with one Linux-only skip; the requested whole-workspace `blood check` passes. These checks cover the tooling and move-only delivery, not the later first-hour rewrite. Full repository and platform verification remain pending CI.

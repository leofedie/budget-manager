# Two design decisions

**Cleaning.** An ID identifies one transaction across the entire file. In the
invalid sample, T005 appears as EUR 20 in September and EUR 200 in October.
The order of the rows tells us nothing about which value is correct. The
analysis flags both rows before filtering. This can understate spending,
but it makes the uncertainty visible and avoids selecting a value by accident.

**Architecture.** Both the ledger and the pandas reader call
`make_transaction` so they apply the same rules to dates, money and categories.
The ledger stops at an invalid row because a later save could otherwise erase
rejected records. Analysis only reads the source, so it can show the errors and
still report on the valid rows. Reporting functions work on DataFrames and
return new tables. This lets the tests check calculations without parsing a
terminal display.

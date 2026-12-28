# Cleanup of 9cc108d

`browser.xml`, `event.xml`, `full-run.xml` are local pytest junit outputs accidentally committed in the page-unit merge. Deletion-only change; no source file touched. Adds gitignore entries (`*.xml`, `.pytest_cache/`) so they cannot recur.

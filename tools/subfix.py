"""Partial edits -> a fix file for `batches.py fix`, so a review's change to one box doesn't need the whole page retyped.

usage: python -X utf8 tools/subfix.py EDITS.tsv OUT.tsv     then: python -X utf8 tools/batches.py fix OUT.tsv
EDITS rows: id<TAB>old text<TAB>new text (several rows for one id are applied in order; line breaks as \\n). Exit 1 when
an old text is not in the entry's English exactly once.
"""
import sys
from pathlib import Path

import batches


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    entries, new, bad = batches.index(), {}, []
    for row in batches.read_tsv(Path(sys.argv[1])):
        if len(row) != 3 or row[0] not in entries:
            bad.append(f"no such entry, or not three columns: {row}")
            continue
        key, old, text = row
        en = new.get(key, entries[key]["en"])
        if en.count(old) != 1:
            bad.append(f"{key}: found {en.count(old)} times: {old!r}")
            continue
        new[key] = en.replace(old, text)
    if bad:
        sys.exit("\n".join(bad))
    Path(sys.argv[2]).write_text("".join(f"{k}\t{v}\n" for k, v in new.items()), encoding="utf-8", newline="\n")
    print(f"{len(new)} entries to {sys.argv[2]}")


if __name__ == "__main__":
    main()

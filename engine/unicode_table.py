# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
"""Write unicode.om: the letter and number ranges the tokenizer needs, from Python's Unicode data."""
import sys, unicodedata
def ranges(kind):
    out, start = [], None
    for c in range(0x110001):
        hit = c < 0x110000 and unicodedata.category(chr(c))[0] == kind
        if hit and start is None: start = c
        if not hit and start is not None: out.append((start, c - 1)); start = None
    return out
print("note SPDX-License-Identifier: MIT")
print("note Copyright (c) 2026 Drake Stapleton <drake@aienos.com>")
print("note Written by unicode_table.py from Unicode", unicodedata.unidata_version + ". Each range is two six-digit hexadecimal numbers.")
for name, kind in (("ucLet", "L"), ("ucNum", "N")):
    r = "".join("%06x%06x" % x for x in ranges(kind))
    print('text', name, '"' + r + '"')

"""Measures the C# remake's source: how much is comments vs code, and what dominates."""

import glob
import os
import re

total_bytes = code_l = comment_l = blank_l = in_block = 0
by_file = []
for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    b = open(p, 'rb').read()
    total_bytes += len(b)
    c = co = bl = 0
    in_block = 0
    for line in b.decode('utf-8', errors='replace').splitlines():
        s = line.strip()
        if not s:
            bl += 1
            continue
        if in_block:
            co += 1
            if '*/' in s:
                in_block = 0
            continue
        if s.startswith('//') or s.startswith('///'):
            co += 1
            continue
        if s.startswith('/*'):
            co += 1
            if '*/' not in s:
                in_block = 1
            continue
        c += 1
    code_l += c
    comment_l += co
    blank_l += bl
    by_file.append((len(b), p, c, co))

by_file.sort(reverse=True)
n = len(by_file)
print('files: %d, total %.1f MB' % (n, total_bytes / 1048576))
print('lines: code %d (%.0f%%), comment %d (%.0f%%), blank %d'
      % (code_l, 100 * code_l / (code_l + comment_l + blank_l),
         comment_l, 100 * comment_l / (code_l + comment_l + blank_l), blank_l))
# how much of the bulk is comments ON their own lines vs trailing; and the biggest files
print('biggest files:')
for size, p, c, co in by_file[:6]:
    print('  %.2f MB  %s  (code %d / comment %d lines)' %
          (size / 1048576, p.split('wof_cs')[-1], c, co))
longest = max(by_file, key=lambda f: len(f[1].split('\\')[-1]))
# very long lines = data tables?
chunky = 0
for p in glob.glob(r'G:\wof\wt1\wof_cs\src\**\*.cs', recursive=True):
    for line in open(p, encoding='utf-8', errors='replace'):
        if len(line) > 200:
            chunky += 1
print('lines longer than 200 chars (data tables?): %d' % chunky)

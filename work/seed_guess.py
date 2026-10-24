"""Seeds recomp.py's guess cache with a full-program search, for a game with no hand-written
hook addresses to start discovery from (wof/wofj: no port exists in this project).

recomp.py bounds guess.py's search to max(first-pass insns) + 0x100, on the theory that the
first pass (reset + interrupts + the port's hooks) already spans the program. For a game with
no hooks whose reset routine stays in low ROM, that window is a few KB and almost nothing is
found. This script redoes the guess with the window set to the whole program and writes it in
recomp.py's cache format (keyed by sha1 of the limit and the entries, so the next recomp.py
run picks it up instead of guessing again).

  python work/seed_guess.py wofj 100000        (game, code_end in hex)
"""

import hashlib
import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(root, 'tools'))
import guess as guesser  # noqa: E402
import recomp  # noqa: E402

game = sys.argv[1]
limit = int(sys.argv[2], 16)
work = os.path.join(root, 'work', game)

mem = open(os.path.join(work, 'program.bin'), 'rb').read()
data = open(os.path.join(work, 'program.bin.data'), 'rb').read()

# the entries exactly as recomp.py reads them (reset + the entries file + hooks: none here)
reset = int.from_bytes(mem[4:8], 'big')
entries = [reset]
for line in open(os.path.join(work, 'entries.txt')):
    line = line.split('#')[0].strip()
    if line:
        entries.append(int(line, 16))
entries = [e for e in dict.fromkeys(entries) if e < limit and not e & 1]

insns, starts, calls = recomp.discover(mem, entries, limit, True)
print('first pass: %d instructions (%06X-%06X)' % (len(insns), min(insns), max(insns)))

guessed = guesser.guess(mem, data, insns, 0x400, limit)  # the whole program, not max()+0x100
print('guess (full window): %d entries' % len(guessed))

key = hashlib.sha1(('%d ' % limit + ' '.join('%X' % e for e in sorted(entries))).encode()).hexdigest()
with open(os.path.join(work, 'guessed.txt'), 'w') as f:
    f.write(key + '\n' + ''.join('%06X\n' % g for g in guessed))
print('wrote guessed.txt (cache key %s)' % key[:16])

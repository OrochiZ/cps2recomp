"""Where was the attract run stuck? Per-reset coverage vs the playthrough backup, and the
tail of the run's edge/state records."""

import struct

BIN = r'D:\Test\FbaSrc\bin'


def hits(path):
    b = open(path, 'rb').read()
    return set(pc for pc in range(0, min(0x100000, len(b) * 8), 2)
               if (b[pc >> 3] >> (pc & 7)) & 1)


backup = hits(BIN + r'\wofj_pc_hit.bit.bak_playthrough')
reset = hits(BIN + r'\sek_reset_20261025_015127.bit')
print('per-reset PCs: %d; of those new vs playthrough: %d' % (len(reset), len(reset - backup)))
print('per-reset range: %06X-%06X' % (min(reset), max(reset)))

# the last edges of the run: the loop it ended in
edge = open(BIN + r'\sek_reset_20261025_015127.edge', 'rb').read()
records = list(struct.iter_unpack('<IIB3x', edge[8:]))
print('edges this run: %d' % len(records))
targets = [t for _, t, _ in records[-400:]]
import collections
common = collections.Counter(targets).most_common(8)
print('most-common targets among the last 400 edges: %s'
      % ', '.join('%06X x%d' % (t, n) for t, n in common))

state = open(BIN + r'\sek_reset_20261025_015127.state', 'rb').read()
assert state[:4] == b'PCST'
n = (len(state) - 8) // 88
last = state[8 + (n - 1) * 88:8 + n * 88]
src, tgt, typ = struct.unpack_from('<IIB', last)
print('last state record: edge %06X -> %06X type %d' % (src, tgt, typ))

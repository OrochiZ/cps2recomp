#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 Tommy McLeroy. Part of cps2recomp.
"""Ultra Final Fighter's set: Final Fight's own files, unchanged, and behind them the fighters of the player's own copy of
the second game.

  ffight_sf2.py FFIGHT.zip OUT.zip SUPERBAR.pkl SELECT.pkl PACK.pkl...

SUPERBAR.pkl, SELECT.pkl: the second game's super gauge, and its character select's pictures and sound. PACK.pkl: a
fighter, in the order games/ffightsf2/src/ultra.cpp has them: his pictures at his size, the scripts for
Final Fight's own states and his moves. Prints the lists for games/ffightsf2/game.cfg.

Two things are added, and nothing of the game's own is changed: sf2-p.bin, a third part of the program at 100000 (the
fighters' tables, which only ultra.cpp reads; the frames and scripts in it are in the game's own format, with more behind
each), and sf2-1.bin to sf2-4.bin, tiles behind the game's (game.cfg's gfx_map; machine/romset.h, MoreObjectTile).
"""

import pickle
import struct
import sys
import zipfile
import zlib

import numpy as np

PROGRAM = ("ff_36.11f", "ff_42.11h", "ff_37.12f", "ffe_43.12h", "ff-32m.8h")
GRAPHICS = ("ff-5m.7a", "ff-7m.9a", "ff-1m.3a", "ff-3m.5a")
TABLES, ADDED = "sf2-p.bin", ("sf2-1.bin", "sf2-2.bin", "sf2-3.bin", "sf2-4.bin")

SHAPES = 0x0646A2  # 8 bytes a shape: how many tiles, and where their places are
FIRST_TILE, LAST_TILE = 0x4000, 0x1FFFF
BOX_TABLE, DAMAGES = 0x0128CC, 0x012B3C  # Cody's
START = 0x100000
STRUCK, AIRBORNE = 0x120F8, 0x1164A  # Cody's frames whose body box and the rest a move's have

# Final Fight's scripts for its own states: Cody's, and Haggar's that the game starts in its place (each function that
# starts one has a table of three; C392-C7CC). A fighter's pack is by Cody's.
HAGGAR = {
    0x111B6: 0x12CFC, 0x11236: 0x12D90, 0x1126A: 0x12D58, 0x112BA: 0x12DE0, 0x115BE: 0x132B0, 0x115FC: 0x132FC, 0x1163A: 0x13348,
    0x116B4: 0x133D4, 0x116DC: 0x133E8, 0x11828: 0x133FC, 0x11870: 0x143C8, 0x118C0: 0x13BFA, 0x1197A: 0x14938, 0x119CE: 0x14128,
    0x11A06: 0x14172, 0x11EBE: 0x13600, 0x12382: 0x13EBE, 0x1238A: 0x13EC6, 0x12412: 0x13F6C, 0x1245A: 0x13F78, 0x124A2: 0x1400A,
    0x124B2: 0x1401A, 0x125A2: 0x1498C, 0x125B6: 0x149A2, 0x125BE: 0x149AA, 0x125C6: 0x149B2, 0x125CE: 0x149BA,
    0x11A1A: 0x1422E, 0x11A3A: 0x14242,
}
# Two of their string's hits that the game also plays by itself (C5B0, C5CE: he breaks through the wall of the first stage)
STRIKES = {0x120E4: 0x1397C, 0x12188: 0x13A94}
END, HOLD, STAY = "end", "hold", "stay"  # (STAY: as HOLD, but the move is not over)

# A fighter (ultra.cpp, FighterField)
SLOTS = {"P": 0, "K": 8, "qcP": 16, "qcK": 17, "dpP": 18, "dpK": 19, "chP": 20, "chK": 21, "rapidP": 22, "rapidK": 23, "crowd": 24,
         "airPup": 25, "airPfwd": 26, "airKup": 27, "airKfwd": 28, "downPup": 29, "downPfwd": 30, "downKup": 31, "downKfwd": 32,
         "guard": 33, "dizzy": 34, "superP": 35, "superK": 36, "demon": 37, "airK": 38, "airKland": 39, "airP": 40}
WAVE = 50  # (what a throw of Final Fight's takes: 00D972)
WALK_SPEEDS = {1: 0x1F3, 2: 0x1D9}  # Cody's and Haggar's, 1/256 of a pixel a frame (00C11A)
MOVE_SLOTS, MOVE_SIZE, FIGHTER_SIZE = 41, 28, 48
TURNS, WALL, DEMON, AIR = 1, 2, 4, 8
UPSIDE, BEHIND, LYING, FLIGHT = 1, 2, 4, 8


def word(data, at):
    return struct.unpack_from(">H", data, at)[0]


def signed(data, at):
    return struct.unpack_from(">h", data, at)[0]


def long(data, at):
    return struct.unpack_from(">I", data, at)[0]


class Tiles:
    """The added tiles: each picture a block within a row of sixteen, as the board takes them"""

    def __init__(self):
        self.rows, self.row, self.column, self.height, self.known = [], 0, 0, 0, {}
        self.blank = self.add((0, 0, np.full((1, 1), 15, "u1")))

    def add(self, picture):
        """(first tile, tiles across, down)"""
        pens = picture[2]
        key = pens.shape, pens.tobytes()
        if key in self.known:
            return self.known[key]
        across, down = (pens.shape[1] + 15) // 16, (pens.shape[0] + 15) // 16
        if across > 16 or down > 16:
            sys.exit("a picture of more than 16 tiles")
        if self.column + across > 16:
            self.row, self.column, self.height = self.row + self.height, 0, 0
        first = self.row * 16 + self.column
        self.column, self.height = self.column + across, max(self.height, down)
        while len(self.rows) < self.row + self.height:
            self.rows.append(np.full((16, 256), 15, "u1"))
        if FIRST_TILE + len(self.rows) * 16 > LAST_TILE + 1:
            sys.exit("the added tiles are full")
        whole = np.full((down * 16, across * 16), 15, "u1")
        whole[:pens.shape[0], :pens.shape[1]] = pens
        for j in range(down):
            self.rows[first // 16 + j][:, first % 16 * 16:(first % 16 + across) * 16] = whole[j * 16:j * 16 + 16]
        self.known[key] = FIRST_TILE + first, across, down
        return self.known[key]

    def files(self):
        pens = np.stack(self.rows).reshape(-1, 16, 16, 16).transpose(0, 2, 1, 3).reshape(-1, 16, 2, 8)  # tile, line, half, pixel
        planes = np.stack([np.packbits(pens >> b & 1, axis=-1)[..., 0] for b in range(4)], -1)  # tile, line, half, plane
        data = planes.reshape(-1, 8)  # a line of a tile: two halves of four planes
        size = 0x80000
        while size < len(data) * 2:
            size += 0x80000
        out = {}
        for n, name in enumerate(ADDED):  # (four files side by side, two bytes of each eight from each)
            part = np.full(size, 0xFF, "u1")
            part[:len(data) * 2] = data[:, n * 2:n * 2 + 2].reshape(-1)
            out[name] = part.tobytes()
        return out


class Set:
    def __init__(self, path):
        stock = zipfile.ZipFile(path)
        self.stock = {n: stock.read(n) for n in PROGRAM + GRAPHICS}
        p = [self.stock[n] for n in PROGRAM]
        self.game = bytearray(0x100000)
        for n in (0, 2):
            self.game[n * 0x20000:(n + 2) * 0x20000:2], self.game[n * 0x20000 + 1:(n + 2) * 0x20000:2] = p[n], p[n + 1]
        self.game[0x80000::2], self.game[0x80001::2] = p[4][1::2], p[4][0::2]  # (low byte first)
        if word(self.game, SHAPES) != 1:
            sys.exit("the first shape is not one tile")
        corner = long(self.game, SHAPES + 4)
        self.corner = signed(self.game, corner), signed(self.game, corner + 2)
        self.tiles, self.data, self.shared, self.bars = Tiles(), bytearray(), {}, {}

    # --- the added program ---
    def take(self, data, shared=False):
        if shared and data in self.shared:
            return self.shared[data]
        at = START + len(self.data)
        self.data += data + bytes(len(data) % 2)
        if shared:
            self.shared[data] = at
        return at

    def sprite(self, picture, row):
        """x, y, attributes, tile, its 17th bit: 10 bytes, as a frame of the game's has them (format 4, the first shape)"""
        if picture is None:
            return struct.pack(">hhHHH", 0, 0, row, self.tiles.blank[0] & 0xFFFF, self.tiles.blank[0] >> 16)
        tile, across, down = self.tiles.add(picture)
        return struct.pack(">hhHHH", picture[0] - self.corner[0], self.corner[1] - picture[1], (down - 1) << 12 | (across - 1) << 8 | row,
                           tile & 0xFFFF, tile >> 16)

    def frame(self, pack, near, picture, head, body=None, attack=None, row=1, arts=0, held=0):
        """A frame where a script at `near` reaches it (its offset is a word)"""
        g, s = self.game, self.sprite(None if picture is None else pack["pictures"][picture], row)
        data = struct.pack(">BBBBBB", 4, g[head + 1], 0, g[head + 3], g[head + 4] if body is None else body, g[head + 5] if attack is None else attack)
        data += s + struct.pack(">II", arts, held)
        at = self.frames.get(data)
        if at is None or abs(at - near) > 0x7000:
            at = self.frames[data] = self.take(data)
        return at

    def script(self, entries, loop):
        """entries: (what makes the frame, given where the script is; time; flag); after the last, on from the one numbered `loop`"""
        for _ in range(2):  # (the frames first, then the script behind them)
            at = START + len(self.data)
            frames = [make(at) for make, _, _ in entries]
        at = START + len(self.data)
        data = b"".join(struct.pack(">hBB", f - (at + 4 * n), t, flag) for n, (f, (_, t, flag)) in enumerate(zip(frames, entries)))
        return self.take(data + struct.pack(">hH", 4 * (loop - len(entries)), 0xFFFF))

    @staticmethod
    def ended(entries, after):
        """END: a frame that ends the move; HOLD: the last one stays; a number: on from that one"""
        if after == END:
            entries = entries + [(entries[-1][0], 10, 0xFF)]
        elif after == HOLD:
            entries = entries[:-1] + [entries[-1][:2] + (0xFF,)]
        elif after == STAY:
            entries = entries[:-1] + [entries[-1][:2] + (0,)]
        return entries, after if isinstance(after, int) else len(entries) - 1

    def held(self, held, flags=0):
        if held is None:
            return 0
        pose, x, y, flip = held
        if pose > 6:
            pose, flags = 4, flags | LYING
        elif pose < 0:
            pose, flags = -pose, flags | UPSIDE
        return self.take(struct.pack(">hhBBBB", x, y, bool(flip), pose, flags, 0), True)

    def arts(self, pack, arts):
        """The weapon in the hand, a long a kind: his hand over it, the weapon, and where its middle is and how it is turned"""
        if not arts:
            return 0
        out = []
        for kind in range(3):
            art = arts.get(kind)
            if not art:
                out.append(0)
                continue
            _, hand, weapon, (x, y, angle) = art
            hand = self.sprite(pack["pictures"][hand], 1) if hand else struct.pack(">hhHHH", 0, 0, 0, 0xFFFF, 0)
            out.append(self.take(hand + self.sprite(pack["pictures"][weapon], 3) + struct.pack(">hhH", x, y, int(angle) & 15), True))
        return self.take(struct.pack(">III", *out), True) if any(out) else 0

    # --- a fighter ---
    def state(self, pack, script):
        """One of the game's own states"""
        entries = []
        for s in script["steps"]:
            arts = s.get("arts") or ({s["art"][0]: s["art"]} if s.get("art") else None)
            held = self.held(s.get("held"), (UPSIDE if s.get("upside") else 0) | (BEHIND if s.get("behind") else 0))
            if s.get("free"):
                _, x, y, angle = s["free"]
                held = self.take(struct.pack(">hhBBBB", x, y, 0, int(angle), FLIGHT, 0), True)
            arts = self.arts(pack, arts)
            entries.append((lambda near, s=s, arts=arts, held=held: self.frame(pack, near, s["pic"], s["head"], attack=s.get("box") or None,
                                                                              arts=arts, held=held), s["time"], s["flag"]))
        entries, loop = self.ended(entries, script["loop"])
        return self.script(entries, loop)

    def run(self, pack, steps, after, ahead, untouched=False, row=1, held=None):
        """A move's script; ahead: a next punch may follow once its last box has gone (None: in the air)"""
        runs = []
        for n, (picture, time, box, _, _) in enumerate(steps):
            h = held[n] if held else None
            if runs and runs[-1][0] == picture and runs[-1][2] == box and runs[-1][3] == h and runs[-1][1] + time < 255:
                runs[-1][1] += time
            else:
                runs.append([picture, time, box, h])
        last = max((n for n, r in enumerate(runs) if r[2]), default=len(runs))
        head = AIRBORNE if ahead is None else STRUCK
        entries = []
        for n, (picture, time, box, h) in enumerate(runs):
            entries.append((lambda near, picture=picture, box=box, h=h: self.frame(
                pack, near, picture, head, 0 if untouched else None, self.first_box + box - 1 if box else 0, row, 0, self.held(h)),
                time, 1 if ahead and n > last else 0))
        entries, loop = self.ended(entries, after)
        return self.script(entries, loop)

    def path(self, steps):
        """Across and up for each frame, 8.8 pixels; more than a word holds (a teleport) goes on in the next ones"""
        at, data = [0, 0], b""
        for _, _, _, *to in steps:
            for n in range(2):
                by = max(-0x7F00, min(0x7F00, round(256 * to[n]) - at[n]))
                at[n] += by
                data += struct.pack(">h", by)
        return self.take(data, True)

    def grab(self, pack, grab):
        steps, held, before = [], [], None
        for n, s in enumerate(grab["steps"]):
            h = s["held"]
            if h and before and h != before and h[0] == before[0] and h[3] == before[3] and abs(h[1] - before[1]) < 2 and abs(h[2] - before[2]) < 2:
                h = before  # (the second game's own rounding)
            before = h
            steps.append((s["pic"], 1, 0, s["x"], s["y"]))
            held.append(h)
        script = self.run(pack, steps, END, False, True, held=held)
        first, last = grab["window"]
        data = struct.pack(">HHIIHHHH", first, last, script, self.path(steps), len(steps), grab["release"], TURNS if grab["turns"] else 0, len(grab["events"]))
        return self.take(data + b"".join(struct.pack(">HH", *e) for e in grab["events"]))

    def ball(self, pack, ball):
        steps = [(picture, time, box, 0, 0) for picture, time, box in ball["seq"]]
        script = self.run(pack, steps, HOLD if ball["loop"] == "end" else ball["loop"], None, True, 2)
        colours = self.take(struct.pack(">16H", *ball["colours"]), True)
        return self.take(struct.pack(">HhhhBBHIIHh", ball["at"], round(ball["x"]), round(ball["y"]), round(256 * ball["speed"]), ball["hits"],
                                     ball["hold"], ball["life"], script, colours, ball.get("everywhere", 0), round(256 * ball.get("fall", 0))))

    def move(self, pack, name, move, more):
        air, still = name.startswith(("air", "down")) and name != "airKland", name in ("guard", "dizzy")
        steps = move["steps"]
        script = self.run(pack, steps, STAY if name == "airK" else HOLD if air else 0 if still else END, None if air else more, move.get("untouched", False))
        path = self.path(steps) if move["path"] else 0
        gain, anyway = move.get("gain", (0, 0))
        flags = (TURNS if move.get("turns") else 0) | (WALL if move.get("wall") else 0) | (DEMON if move.get("demon") else 0) | (AIR if name == "airK" else 0)
        return struct.pack(">IIHBBIIBBHI", script, path, len(steps) if path else 0, max(gain, 0), anyway,
                           self.ball(pack, move["ball"]) if "ball" in move else 0, self.grab(pack, move["grab"]) if "grab" in move else 0,
                           flags, move.get("burn", 0), move.get("wall", 0), self.screen(move["screen"]) if "screen" in move else 0)

    def screen(self, screen):
        """The Raging Demon's: a picture a frame from its first hit on, about whom it has"""
        sprites = [self.take(self.sprite(p, 2), True) if p else 0 for p in screen["frames"]]
        return self.take(struct.pack(">H16H", len(sprites), *screen["colours"][:16]) + struct.pack(">%dI" % len(sprites), *sprites))

    def boxes(self, extra):
        """Cody's boxes and damages, and the fighter's after them"""
        g = self.game
        first = word(g, BOX_TABLE)
        count = (DAMAGES - BOX_TABLE - first) // 16
        rows = max(word(g, BOX_TABLE + first + 16 * n + 8) // 32 for n in range(count)) + 1
        base = 32 * rows  # (a row is counted from 0x60 on, and the difficulty is a place in it: 00A294)
        damages, entries, known = bytearray(g[DAMAGES:DAMAGES + 0x60 + base]), bytearray(g[BOX_TABLE:BOX_TABLE + first + 16 * count]), {}
        for x, y, w, h, kind, damage, *_ in extra:
            row = known.setdefault(damage, base + 32 * len(known))
            sound = word(g, BOX_TABLE + first + 16 * (3 if kind == 3 else 1) + 12)
            entries += struct.pack(">hhHHHBBHH", x, y, w, h, row, 0, kind, sound, 0)
        for damage in known:
            damages += bytes([damage]) * 32
        if count + len(extra) > 255:
            sys.exit("too many boxes")
        self.first_box = count
        return self.take(bytes(entries)), self.take(bytes(damages)), base

    def fighter(self, pack, haggar):
        self.frames = {}
        if "demon" in pack["moves"]:
            pack["boxes"].append((0, 60, 480, 200, 3, WAVE, "wave"))
        boxes, damages, self.base = self.boxes(pack["boxes"][1:])
        moves = [bytes(MOVE_SIZE)] * MOVE_SLOTS
        listed = dict(pack["moves"])
        if "airK" in listed:  # (a dive: what is left of it once he is down is a move of its own)
            whole = listed["airK"]
            land = whole["land"]
            x, y = whole["steps"][land - 1][3:]
            listed["airK"] = dict(whole, steps=whole["steps"][:land])
            listed["airKland"] = dict(steps=[(p, t, 0, nx - x, 0) for p, t, _, nx, ny in whole["steps"][land:]], path=True)
        if "demon" in listed:  # (once it is over it strikes everyone else on the screen, wherever they stand)
            listed["demon"] = dict(listed["demon"], ball=dict(at=0xFFFF, x=0, y=0, speed=0, hits=1, hold=0, life=3, loop=0, everywhere=1,
                                                              seq=[(None, 3, len(pack["boxes"]) - 1)], colours=[0xF000] * 16))
        for name, move in listed.items():
            string = name[0] in "PK" and name[1:].isdigit()
            slot = SLOTS[name[0]] + int(name[1:]) if string else SLOTS[name]
            moves[slot] = self.move(pack, name, move, string and name[0] + str(int(name[1:]) + 1) in listed)
        spans, big = [], pack["base"] in ("zangief", "t-hawk")
        for at, script in pack["scripts"].items():
            if big and at == 0x11870:  # (Haggar's catch says when it is over, 00D006: only then can he strike, throw and walk)
                script = dict(script, steps=script["steps"][:-1] + [dict(script["steps"][-1], flag=0xFF)])
            new = self.state(pack, script)
            for old in {at, haggar.get(at, at)}:
                end = old
                while word(self.game, end + 2) != 0xFFFF:
                    end += 4
                spans.append((old, end + 4, new))
        strike = self.strike(pack)
        for old in [at for pair in STRIKES.items() for at in pair]:
            end = old
            while word(self.game, end + 2) != 0xFFFF:
                end += 4
            spans.append((old, end + 4, strike))
        if big:
            spans += self.carrying(pack)
        spans = self.take(b"".join(struct.pack(">III", *s) for s in sorted(spans)) + bytes(12))
        colours = self.take(b"".join(struct.pack(">16H", *c) for c in pack["colours"]))
        count = [sum(n[0] == b and n[1:].isdigit() for n in pack["moves"]) for b in "PK"]
        kind = 2 if big else 1
        step = (WALK_SPEEDS[kind] << 8) * pack["walk"] // 12  # (a walk's step is a length: as far as he goes in his own frames' time)
        data = struct.pack(">BBBBhHIIIIHBBI", *count, kind, (1 if pack["forward"] else 0) | (2 if pack["base"] == "t-hawk" else 0), pack["stay"][0], 0, boxes, damages, colours,
                           spans, self.base, pack["charge"], 0, step) + struct.pack(">I", self.bars[pack["name"]])
        return self.take(data + bytes(FIGHTER_SIZE - len(data)) + b"".join(moves))

    def strike(self, pack):
        """The last plain punch of his string, for the game to play: it goes on once the blow is out (the flag from there on)"""
        names = [n for n in pack["moves"] if n[0] == "P" and n[1:].isdigit() and not pack["moves"][n]["path"]]
        steps = pack["moves"][max(names)]["steps"]
        first = next(n for n, s in enumerate(steps) if s[2])
        entries = [(lambda near, picture=picture, box=box: self.frame(pack, near, picture, STRUCK, None, self.first_box + box - 1 if box else 0, 1, 0, 0),
                    time, 1 if n >= first else 0) for n, (picture, time, box, _, _) in enumerate(steps)]
        entries, loop = self.ended(entries, END)
        return self.script(entries, loop)

    def bar(self, pack):
        """His face and name on the health bar, as 001D78 draws them (attributes, the face's four 8x8 tiles, attributes, the
        name's four; once for each player), then the face's colours"""
        face, colours, name = pack["hud"]
        parts = [face[y:y + 8, x:x + 8] for x in (0, 8) for y in (0, 8)] + [name[:, x:x + 8] for x in range(0, 32, 8)]
        # (an 8x8 tile is half of one of sixteen, and there twice: for even and for odd columns)
        block = np.concatenate([np.tile(np.concatenate(parts[n:n + 2]), (1, 2)) for n in range(0, 8, 2)], axis=1)
        first = self.tiles.add((0, 0, block))[0] * 2
        if first + 8 > 0x10000:
            sys.exit("a health bar's tiles out of the scroll screen's reach")
        self.bars[pack["name"]] = self.take(b"".join(struct.pack(">10H", face_row, *range(first, first + 4), 0x18E, *range(first + 4, first + 8))
                                                     for face_row in (0x190, 0x194)) + struct.pack(">16H", *colours))

    def bar_tiles(self):
        """The health bar's 8x8 tiles, as SF2 draws it, a little lower: 5 of its outer end, 9 of its middle and 5 of its inner end,
        by how much of each is health lost (pens: 0 grey, 1 white, 2 and 3 health, 4 and 5 health lost, seen through)"""
        end = ["....0000", "...01111", "..01xxxx", ".010xxxx", ".010xxxx", "..01xxxx", "...01111", "....0000"]
        shapes = [(end, 4)] * 5 + [(["0" * 8, "1" * 8] + ["x" * 8] * 4 + ["1" * 8, "0" * 8], 0)] * 9 + [([r[::-1] for r in end], 0)] * 5
        lost = [*range(5), *range(9), *range(5)]
        tiles = np.full((20, 8, 8), 15, "u1")
        for tile, (shape, first), gone in zip(tiles, shapes, lost):
            for (y, x), _ in np.ndenumerate(tile):
                if shape[y][x] == "x":
                    top = y == 2
                    tile[y, x] = (2 if top else 3) if x - first >= gone else (4 if top else 5) if (x + y) % 2 == 0 else 15
                elif shape[y][x] != ".":
                    tile[y, x] = int(shape[y][x])
        block = np.concatenate([np.tile(np.concatenate(tiles[n:n + 2]), (1, 2)) for n in range(0, 20, 2)], axis=1)
        return self.tiles.add((0, 0, block))[0] * 2

    def characters(self, tiles):
        """8x8 tiles, as scroll 1 numbers them (two to a tile of sixteen)"""
        known = list(dict.fromkeys(t.tobytes() for t in tiles))
        codes = {}
        for n in range(0, len(known), 2):
            two = [np.frombuffer(t, "u1").reshape(8, 8) for t in (known + known[-1:])[n:n + 2]]
            first = self.tiles.add((0, 0, np.tile(np.concatenate(two), (1, 2))))[0] * 2
            for m, t in enumerate(known[n:n + 2]):
                codes[t] = first + m
        if max(codes.values()) > 0xFFFF:
            sys.exit("8x8 tiles out of the scroll screen's reach")
        return [codes[t.tobytes()] for t in tiles]

    def gauge(self, pack):
        """SF2's super gauge: its 49 pictures (ten by four cells, column by column, pens 0, 1 and 6 to 9 of the health bars'
        first colours); and what its routine for a full one reads (ultra.cpp, SuperLetters)"""
        same = {0xF999: 0, 0xFFFF: 1, 0xFF70: 6, 0xFFA0: 7, 0xF055: 8, 0xF099: 9}
        tiles = []
        for picture in pack["gauge"]:
            missing = {int(c) for c in np.unique(picture)} - set(same) - {0}
            if missing:
                sys.exit("the gauge has other colours: %s" % [hex(c) for c in missing])
            drawn = np.vectorize(lambda c: same.get(int(c), 15), otypes=["u1"])(picture)
            tiles += [drawn[y:y + 8, x:x + 8] for x in range(0, 80, 8) for y in range(0, 32, 8)]
        codes = self.characters(tiles)
        words = lambda values: struct.pack(">%dH" % len(values), *(v & 0xFFFF for v in values))
        parts = [words(codes), b"".join(np.asarray(t, "u1").tobytes() for t in pack["tiles"]), words([c for row in pack["colours"] for c in row]),
                 words(pack["row"]), words(pack["way"]), words(pack["shake"]), words(pack["shine"])]
        return self.take(struct.pack(">7I", *[self.take(p) for p in parts]))

    def select(self, art, packs):
        """The character select's (ultra.cpp, SelectPart): the fighters in the squares; each one's portrait (six by seven tiles and
        the row of each, how many rows, the rows), how he stands (pictures and frames), his name, feet and pounds; the squares'
        faces (their parts; then as 8x8 tiles, for choosing in the health bars); the cursors, "1P" and "2P"; the sound"""
        words = lambda values: struct.pack(">%dH" % len(values), *(int(v) & 0xFFFF for v in values))
        pointers = lambda items: self.take(struct.pack(">%dI" % len(items), *items))
        names = [p["name"] for p in packs]
        def block(pens):
            tile, across, down = self.tiles.add((0, 0, np.asarray(pens, "u1")))
            return [(down - 1) << 12 | (across - 1) << 8, tile & 0xFFFF, tile >> 16]
        def portrait(name):
            tiles, rows = art["portraits"][name]
            whole = np.concatenate([np.concatenate([t for t, _ in tiles[r * 6:r * 6 + 6]], 1) for r in range(7)])
            first = self.tiles.add((0, 0, whole))[0]
            if first + 6 * 16 > 0xFFFF:
                sys.exit("a portrait out of the scroll screen's reach")
            return self.take(words([v for n, (_, row) in enumerate(tiles) for v in (first + n // 6 * 16 + n % 6, row)] + [len(rows)] + sum(rows, [])))
        def stand(pack):
            steps = pack["scripts"][0x111B6]["steps"]
            return self.take(words([len(steps)]) + b"".join(words([s["time"]]) + self.sprite(pack["pictures"][s["pic"]], 0) for s in steps))
        def info(name):
            return self.take(b"".join(t.encode().ljust(size, b"\0") for t, size in zip(art["info"][name], (10, 6, 4))))
        def face(parts):
            whole = np.concatenate([pens for _, _, pens, _ in parts])
            cells = self.characters([whole[y:y + 8, x:x + 8] for x in range(0, 32, 8) for y in range(0, 32, 8)])
            return self.take(words([len(parts)] + cells) + b"".join(words([y] + block(pens) + colours) for _, y, pens, colours in parts))
        shown = [n if n in art["portraits"] else n.replace("-bare", "") for n in names]
        grid = self.take(words([names.index(n) + 1 if n else 0 for row in art["grid"] for n in row]))
        parts = [grid, pointers([portrait(n) for n in shown]), pointers([stand(p) for p in packs]), pointers([info(n) for n in shown]),
                 pointers([face(f) for row in art["faces"] for f in row]),
                 self.take(b"".join(words([y & 0xFFFF] + block(pens)) for _, y, pens in art["cursors"]) + words(sum(art["cursor_rows"], []))),
                 self.take(b"".join(words(block(pens)) for pens in art["marks"]) + words(art["mark_row"])),
                 self.take(np.frombuffer(art["sound"], "<i2").astype(">i2").tobytes()), len(art["sound"]) // 2]
        return self.take(struct.pack(">9I", *parts))

    def claw(self, pack, labels, worn, off):
        """Vega's claw off his hand: which fighters he is with it and without, its nine pictures (eight turning over, one on the
        ground), and whose it is, "1P" and "2P" (28 by 16 pens and their colours each)"""
        data = struct.pack(">HH", worn, off) + b"".join(self.sprite(pack["pictures"][p], 1) for p in pack["claw"])
        return self.take(data + b"".join(np.asarray(pens, "u1").tobytes() + struct.pack(">16H", *colours) for pens, colours in labels))

    def carrying(self, pack):
        """Haggar's own with an enemy in his hands: walking (14418, by the way he goes), a jump (13E56, 13450) and what it can
        end in (13D0E: Zangief's Piledriver; with nothing pressed he lands, still holding)"""
        out, scripts = [], pack["scripts"]
        hold, walk = scripts[0x11870]["steps"][-1], scripts[0x11236]["steps"]
        held = {k: hold.get(k) for k in ("held", "behind", "upside")}
        def one(at, steps, loop):
            new, end = self.state(pack, dict(steps=steps, loop=loop)), at
            while word(self.game, end + 2) != 0xFFFF:
                end += 4
            out.append((at, end + 4, new))
        one(0x14418 + signed(self.game, 0x14418), [dict(s, head=hold["head"], **held) for s in walk], 0)
        for at in (0x13450, 0x13E56):
            one(at, [dict(hold, time=8)], END if at == 0x13450 else 0)
        if pack["base"] == "zangief":  # (the special's spin, until the ground)
            spin = []
            for s in pack["moves"]["qcP"]["grab"]["steps"]:
                if s["held"] and s["held"][0] == 6 and all(s["pic"] != q["pic"] for q in spin) and len(spin) < 4:
                    spin.append(dict(pic=s["pic"], time=4, head=0x13D26, flag=0xFF, held=s["held"]))
            one(0x13D0E, spin, 0)
        return out


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    made = Set(sys.argv[1])
    art, choice, *packs = [pickle.load(open(p, "rb")) for p in sys.argv[3:]]  # (the super gauge, the character select, then the fighters)
    haggar = dict(HAGGAR)
    for n, at in enumerate((0x11A1A, 0x11A2A, 0x11A3A)):
        haggar[at] = long(made.game, 0x00C7DC + 16 + 4 * n)
    made.take(b"UFF2" + struct.pack(">I", len(packs)) + bytes(4 * len(packs) + 16))
    struct.pack_into(">I", made.data, 8 + 4 * len(packs), made.bar_tiles())
    struct.pack_into(">I", made.data, 12 + 4 * len(packs), made.gauge(art))
    names = [pack["name"] for pack in packs]
    if "vega-bare" in names:
        claw = made.claw(packs[names.index("vega")], art["labels"], names.index("vega") + 1, names.index("vega-bare") + 1)
        struct.pack_into(">I", made.data, 16 + 4 * len(packs), claw)
    for pack in packs:  # (first: the scroll screens reach only the first of the added tiles)
        made.bar(pack)
    struct.pack_into(">I", made.data, 20 + 4 * len(packs), made.select(choice, packs))
    for n, pack in enumerate(packs):
        at = made.fighter(pack, haggar)
        struct.pack_into(">I", made.data, 8 + 4 * n, at)
        print("%-12s %06X, %3d pictures, %d tiles in all" % (pack["name"], at, len(pack["pictures"]), len(made.tiles.rows) * 16), file=sys.stderr)
    size = 0x80000
    while size < len(made.data):
        size += 0x80000
    data = bytes(made.data) + b"\xFF" * (size - len(made.data))
    swapped = bytearray(size)
    swapped[0::2], swapped[1::2] = data[1::2], data[0::2]
    files = {**made.stock, TABLES: bytes(swapped), **made.tiles.files()}
    with zipfile.ZipFile(sys.argv[2], "w", zipfile.ZIP_DEFLATED, compresslevel=1) as out:
        for name, one in files.items():
            out.writestr(zipfile.ZipInfo(name), one, zipfile.ZIP_DEFLATED)
    for key, names in (("program", PROGRAM + (TABLES,)), ("graphics", GRAPHICS + ADDED)):
        print("%s = %s" % (key, " ".join("%s:%08x" % (n, zlib.crc32(files[n])) for n in names)))
    print("tables: %d bytes; tiles: %d of %d" % (len(made.data), len(made.tiles.rows) * 16, LAST_TILE + 1 - FIRST_TILE), file=sys.stderr)


if __name__ == "__main__":
    main()

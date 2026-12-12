// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate: widescreen, 64 columns more on each side while a round is played. The players, the enemies and the
// camera keep the board's bounds; what changes is what is shown:
// - Objects: the game keeps an actor while it is from 40 columns left of the screen to 40 right of it (001178), but its
//   object writer (05D896 on) drops each 16-pixel piece whose column is past the board's last, 1C0, or left of the
//   raster's first (an unsigned compare): the pieces that fall in the added columns are let through.
// - Scenery: the camera's routine (0186AC) paints the scroll screens' maps 200 columns ahead of the camera on the right
//   and 20 behind it on the left, and the maps keep what was painted as the camera went by, so in a stage's middle the
//   added columns are right when the camera goes right. Going left it paints only 20 columns behind, so the outer
//   columns of the left side hold what the map had from long before (round 6, which is played from right to left):
//   the 16-pixel screen's tiles in the added columns are taken from the stage's layout as the painter takes them
//   (018CB2: a table of blocks 256 pixels square, each 8 by 8 cells of 32, each four tiles), not from the map.
// - Ends: left of a stage part's start (its camera begins at 0, 00B308) there is no layout, and past a stage's right
//   end the screens are blank. There the picture is moved over by the columns missing, as Captain Commando's is.
#include "beat.h"
#include "game.h"
#include "machine.h"
#include "wof.h"

#include <algorithm>

namespace cps2recomp {

namespace {
    using namespace wof;
    constexpr int kSide = Video::kWideSide;
    // The two scenery screens' blank tiles (from dumps past round 1's right end, where nothing is drawn)
    constexpr uint16_t kBlank16 = 0x4800, kBlank32 = 0x1C00;
    int g_shift = 0; // worked out from the board before every frame, frames run again among them

    bool StageShown() {
        return Ram16(kStep) == kStepPlay;
    }

    // The 16-pixel screen's painter's record (A5-578: its camera at +4, kCameraX): the layout's table of blocks (+80),
    // the blocks (+A4), the tiles' set (+84) and whether the set goes by the block (+6C, 018DAC); and the game's own
    // change of every tile painted (A5-1C6D bit 5, 018E4A). Taken before every frame, for the picture's tiles.
    constexpr uint32_t kPainter = kCameraX - 4;
    constexpr uint32_t kPaintChange = kVars - 0x1C6D;
    struct Layout {
        uint32_t table = 0, blocks = 0, set = 0;
        bool setByBlock = false, changed = false;
        int scroll = 0; // the screen's place across (cpsA[8]) and the shift, for which lap of the map a column is on
    } g_layout;

    uint16_t Word(uint32_t address) {
        const uint8_t *at = Program(address);
        return at ? static_cast<uint16_t>(at[0] << 8 | at[1]) : 0;
    }

    // The 16-pixel screen's tile at a column across the stage (x) and a row of its map, from the layout: as 018D48,
    // 018D64 and 018E40 paint it
    bool Layout(int x, int row, uint16_t &code, uint16_t &attributes) {
        if (!g_layout.table || x < 0 || x >= 0x2000) {
            return false;
        }
        const int up = row << 4; // (~y: the map's rows go down as the stage's y goes up)
        const uint16_t block = Word(g_layout.table + ((x & 0x1F00) >> 5) + ((up & 0x300) >> 7));
        uint32_t set = g_layout.set;
        if (g_layout.setByBlock) {
            set = block < 0x40 ? 0x0BCEEA : block < 0x80 ? 0x0C31CA : block < 0xC0 ? 0x0CAB1A : 0x0CE5DA;
        }
        const uint16_t cell = Word(g_layout.blocks + block * 0x80 + ((x & 0xE0) >> 1) + ((up & 0xE0) >> 4));
        const uint32_t tile = set + cell * 16 + 4 * (((x >> 4) & 1) * 2 + (row & 1));
        code = Word(tile);
        attributes = Word(tile + 2);
        if (g_layout.changed) {
            const uint16_t high = attributes & 0xFC00;
            code = static_cast<uint16_t>(0x5FE0 + (high >> 10));
            attributes = static_cast<uint16_t>(high | 0x1F);
        }
        return true;
    }

    // The picture's tile of the 16-pixel screen in the added columns: from the layout
    bool LayoutTile(int which, int column, int row, int at, uint16_t &code, uint16_t &attributes) {
        if (which != 1) {
            return false;
        }
        // (the column across the stage: the map's column on the lap nearest where the picture puts it)
        const int guess = g_layout.scroll + at;
        return Layout(column * 16 + 1024 * ((guess - column * 16 + 512) >> 10), row, code, attributes);
    }

    // The tile of a scroll screen (1: 16-pixel tiles, 2: 32-pixel) under a column of the raster and a line of the picture
    uint16_t TileAt(const Machine &m, int plane, int x, int y) {
        const int size = 8 << plane;
        const unsigned base = (m.cpsA[1 + plane] << 8) & 0x3C000;
        const int column = (static_cast<uint16_t>(x + m.cpsA[6 + 2 * plane]) / size) & 63;
        const int row = (static_cast<uint16_t>(Video::kFirstLine + y + m.cpsA[7 + 2 * plane]) / size) & 63;
        const int group = 32 >> plane;
        const unsigned at = base + 4 * ((row % group) + column * group + (row / group) * 64 * group);
        return at + 1 < m.videoRam.size() ? static_cast<uint16_t>(m.videoRam[at] << 8 | m.videoRam[at + 1]) : 0;
    }

    // Nothing of the scenery here: both screens blank
    bool Hole(const Machine &m, int x, int y) {
        return TileAt(m, 1, x, y) == kBlank16 && TileAt(m, 2, x, y) == kBlank32;
    }

    // Outside where the game is played the layout has a filler: two tiles, one above the other, all the way down (left
    // of round 7's ship's first room, 1152-1279, and past rounds 1's and 6's ends). A column of the raster that the
    // layout fills so is not to be shown.
    bool Filler(const Machine &m, int x) {
        uint16_t first[2] = {}, code = 0, attributes = 0;
        const int across = static_cast<int16_t>(m.cpsA[8]) + x;
        for (int y = 0, n = 0; y < Video::kHeight; y += 16, n++) {
            const int row = (static_cast<uint16_t>(Video::kFirstLine + y + m.cpsA[9]) / 16) & 63;
            if (!Layout(across, row, code, attributes)) {
                return false;
            }
            if (n < 2) {
                first[row & 1] = code;
            } else if (code != first[row & 1]) {
                return false;
            }
        }
        return first[0] != first[1];
    }

    // A column with a hole on a band of 16 lines where the screen's middle has scenery, or the layout's filler
    bool HoleColumn(const Machine &m, int x) {
        if (Filler(m, x)) {
            return true;
        }
        constexpr int middle = Video::kFirstColumn + Video::kWidth / 2;
        for (int y = 0; y < Video::kHeight; y += 16) {
            if (Hole(m, x, y) && !Hole(m, middle, y)) {
                return true;
            }
        }
        return false;
    }

    // How many of the added columns on that side, from the picture's edge in, are holes
    int HoleSide(const Machine &m, bool right) {
        int n = 0;
        while (n < kSide) {
            const int x = right ? Video::kFirstColumn + Video::kWidth + kSide - 1 - n : Video::kFirstColumn - kSide + n;
            if (!HoleColumn(m, x)) {
                break;
            }
            // (on to the nearest edge of a tile of either screen)
            const int x16 = (x + m.cpsA[8]) & 15, x32 = (x + m.cpsA[10]) & 31;
            n += right ? std::min(x16, x32) + 1 : std::min(16 - x16, 32 - x32);
        }
        return std::min(n, kSide);
    }

    // Columns to move the picture's contents left, showing more of the stage's right (right if less than 0): the scroll
    // screens' wide.scroll and the objects' wide.object say it so
    int Shift(const Machine &m) {
        const int camera = static_cast<int16_t>(Ram16(kCameraX));
        const int left = std::max(HoleSide(m, false), std::clamp(kSide - camera, 0, kSide));
        return left - HoleSide(m, true);
    }

    // At each bhi after the object writer's cmpi.w #$1C0,d3 (d3: the piece's column in the raster): a piece that would
    // be dropped is written when, moved by the shift, it is in the picture
    bool Admit(M68K &cpu) {
        if (!FeatureOn("widescreen") || !StageShown()) {
            return false;
        }
        const int x = static_cast<int16_t>(cpu.d[3]);
        if (x >= 0 && x <= 0x1C0) {
            return false; // (written as it is)
        }
        const int at = x - g_shift; // (the picture moves the objects left by the shift: Video::DrawObjectsCps1)
        if (at + 15 < 0 || at > Video::kFirstColumn + Video::kWidth + kSide - 1) {
            return false;
        }
        cpu.pc += 2; // (past the short bhi)
        return true;
    }

    // The characters' writer (05D950 on) draws them in blocks of pieces, each block's column in d0 and its right end
    // (its column and its width) in d5, and has its own tests: a block from 1C0 on is left out (05D976, the character
    // facing right; 05D9FE, left), and one whose right end is left of 30 (05D998; 05DA06). At each test's branch, a
    // block that, moved by the shift, is in the picture is written (on to where it would be: `to`).
    bool Shown(int left, int right) {
        return FeatureOn("widescreen") && StageShown() && right - g_shift > 0 &&
               left - g_shift <= Video::kFirstColumn + Video::kWidth + kSide - 1;
    }
    template <uint32_t kTo> bool BlockRight(M68K &cpu) {
        const int x = static_cast<int16_t>(cpu.d[0]);
        if (x < 0x1C0 || !Shown(x, x + 16)) {
            return false;
        }
        cpu.pc = kTo;
        return true;
    }
    template <uint32_t kTo> bool BlockLeft(M68K &cpu) {
        const int right = static_cast<int16_t>(cpu.d[5]), x = static_cast<int16_t>(cpu.d[0]);
        if (right >= 0x30 || !Shown(x, right)) {
            return false;
        }
        cpu.pc = kTo;
        return true;
    }
} // namespace

void WideFrame(Machine &machine) {
    auto &wide = machine.video.wide;
    wide.side = FeatureOn("widescreen") && StageShown() ? kSide : 0;
    // (the 16-pixel screen's own place on every line, a mode the stages here do not use, would put the columns elsewhere)
    const bool rowScroll = machine.cpsA[0x22 / 2] & 1;
    g_layout = {};
    if (wide.side && !rowScroll) {
        g_layout.table = Ram32(kPainter + 0x80);
        g_layout.blocks = Ram32(kPainter + 0xA4);
        g_layout.set = Ram32(kPainter + 0x84);
        g_layout.setByBlock = Ram8(kPainter + 0x6C) != 0;
        g_layout.changed = Ram8(kPaintChange) & 0x20;
    }
    g_shift = wide.side ? Shift(machine) : 0;
    g_layout.scroll = static_cast<int16_t>(machine.cpsA[8]) + g_shift;
    wide.scroll[1] = wide.scroll[2] = -g_shift;
    wide.tile = g_layout.table ? LayoutTile : nullptr;
    wide.object = wide.side ? +[](uint32_t, uint16_t, int) { return g_shift; } : nullptr; // (+: a pointer, which GCC wants here)
    wide.signedCps1X = wide.side != 0;
}

void RegisterWide() {
    Game &g = TheGame();
    g.features.push_back({"widescreen", "Display", "Widescreen", "Rounds are shown in 16:9, with more of the scenery on each side.",
                          kFeatureFirstPage});
    g.widestPicture = [] { return Video::kWidth + (FeatureOn("widescreen") ? 2 * kSide : 0); };
    for (const uint32_t at : {HookAt(0x05D89A), HookAt(0x05D8B0), HookAt(0x05D8D8), HookAt(0x05D8EE), HookAt(0x05DAA6),
                              HookAt(0x05DABE), HookAt(0x05DAF0), HookAt(0x05DB08)}) {
        AddHook(at, "WideObjectEdge", Admit);
    }
    // (at each branch: blt to 05D988 taken draws; bge to 05DA0C taken skips, so on at 05DA04; bpl to 05D9AA and 05DA18
    // taken draw)
    AddHook(HookAt(0x05D97A), "WideBlockRight", BlockRight<0x05D988>);
    AddHook(HookAt(0x05DA02), "WideBlockRightFlipped", BlockRight<0x05DA04>);
    AddHook(HookAt(0x05D99C), "WideBlockLeft", BlockLeft<0x05D9AA>);
    AddHook(HookAt(0x05DA0A), "WideBlockLeftFlipped", BlockLeft<0x05DA18>);
}

} // namespace cps2recomp

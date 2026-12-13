// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate: widescreen, 64 columns more on each side while a round is played. The players, the enemies and the
// camera keep the board's bounds; what changes is what is shown:
// - Objects: the game keeps an actor while it is from 40 columns left of the screen to 40 right of it (001178), but its
//   object writer (05D896 on) drops each 16-pixel piece whose column is past the board's last, 1C0, or left of the
//   raster's first (an unsigned compare). The game still drops them (what it does, and its time, are the board's, so
//   online play and its records are the same with widescreen or without); the pieces that fall in the added columns
//   are kept on the side, with the place in the list they would have had, and put in the list the picture is made
//   from (Video's objectsTaken) when the board takes it.
// - Scenery: the camera's routine (0186AC) paints the scroll screens' maps 200 columns ahead of the camera on the right
//   and 20 behind it on the left, and the maps keep what was painted as the camera went by, so in a stage's middle the
//   added columns are right when the camera goes right. Going left it paints only 20 columns behind, so the outer
//   columns of the left side hold what the map had from long before (round 6, which is played from right to left):
//   the 16-pixel screen's tiles in the added columns are taken from the stage's layout as the painter takes them
//   (018CB2: a table of blocks 256 pixels square, each 8 by 8 cells of 32, each four tiles), not from the map.
// - Ends: left of a stage part's start (its camera begins at 0, 00B308) there is no layout, and past a stage's right
//   end the screens are blank. There the picture is moved over by the columns missing, as Captain Commando's is.
#include "beat.h"
#include "hook_calls.h"
#include "game.h"
#include "machine.h"
#include "state.h"
#include "wof.h"

#include <algorithm>
#include <vector>

namespace cps2recomp {

namespace {
    using namespace wof;
    constexpr int kSide = Video::kWideSide;
    constexpr const char *kWideFeature = "widescreen_rounds"; // (the switch: RegisterWide)
    // The two scenery screens' blank tiles (from dumps past round 1's right end, where nothing is drawn)
    constexpr uint16_t kBlank16 = 0x4800, kBlank32 = 0x1C00;
    int g_shift = 0; // worked out from the board before every frame, frames run again among them
    Machine *g_machine = nullptr;

    // The pieces kept on the side, for each of the game's two lists (900000 and 904000, 05D102: the one not shown is
    // made, from its start, each frame): each with the place in the list it would have had
    struct Piece {
        uint16_t at;
        uint16_t words[4];
    };
    std::vector<Piece> g_pieces[2];
    constexpr uint32_t kListBase = kVars - 0x1C2E; // (the list shown: 9000 or 9040)

    void Keep(uint32_t a4, uint16_t x, uint16_t y, uint16_t code, uint16_t attributes) {
        const uint32_t at = a4 & 0xFFFFFF;
        if (at < 0x900000 || at >= 0x908000) {
            return;
        }
        auto &pieces = g_pieces[at >= 0x904000 ? 1 : 0];
        if (pieces.size() < 0x300) {
            pieces.push_back({static_cast<uint16_t>((at & 0x3FFF) / 8), {x, y, code, attributes}});
        }
    }

    // A round shown: played (step 8) or begun (14: the stage under the round's banner and map, so the picture is wide
    // from the stage's first frame), but not the continue scene played over it (00BB60: the game's layer flags,
    // A5-1C68, 18xx while it is on, kept at A5-7F7A and put back at 00BCD6)
    bool StageShown() {
        const uint16_t step = Ram16(kStep);
        return (step == kStepPlay || step == 0x14) && (Ram16(kVars - 0x1C68) & 0xFF00) != 0x1800;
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


    // Actors past the added columns: the game keeps an actor in its lists to draw while its place is from 40 left of
    // the board's picture to 1C0 right of the camera (001178: its +1, 1 or 0), so a big one whose place is further but
    // whose pieces reach the added columns (round 1's horse statue, its place right of its pieces) is not drawn. Each
    // one that 001178 leaves out not far past either side is noted, and after the game's own lists are drawn
    // (05D268: A4 where the list ends) it is drawn by the game's own routine for it (05D276), for the picture only:
    // its pieces past the board's columns kept on the side (Admit, BlockRight...), and the work RAM, the lists, the
    // registers and the time put back as they were, so the game goes on as if nothing had been drawn.
    constexpr int kFurther = 0x140; // (how far past the side an actor's place may be, its pieces reaching back)
    std::vector<uint32_t> g_leftOut;
    constexpr uint32_t kCameraLeft = kVars - 0x574;
    bool LeftOut(M68K &cpu) { // 001194 (move.b #$0,0x1(a0): left out)
        if (!FeatureOn(kWideFeature) || !StageShown()) {
            return false;
        }
        const int place = static_cast<int16_t>(Ram16(cpu.a[0] + 4) - Ram16(kCameraLeft));
        const bool near = (place > 0x1C0 && place <= 0x1C0 + kFurther) || (place < -0x40 && place >= -0x40 - kFurther);
        const uint32_t actor = cpu.a[0] & 0xFFFFFF;
        if (near && g_leftOut.size() < 32 && std::find(g_leftOut.begin(), g_leftOut.end(), actor) == g_leftOut.end()) {
            g_leftOut.push_back(actor);
        }
        return false;
    }
    bool ListEnds(M68K &cpu) { // 05D268 (A4: where the list's end mark goes)
        if (g_leftOut.empty() || !g_machine || !FeatureOn(kWideFeature) || !StageShown()) {
            g_leftOut.clear();
            return false;
        }
        Machine &m = *g_machine;
        const std::vector<uint8_t> ram = m.ram;
        const std::vector<uint8_t> lists(m.videoRam.begin(), m.videoRam.begin() + std::min<size_t>(m.videoRam.size(), 0x8000));
        for (const uint32_t actor : g_leftOut) {
            // (one in use, its animation set, and of a kind the drawing routine has: 05D280's table)
            if (Ram8(actor) == 0 || Ram32(actor + 0x12) == 0 || Ram16(actor + 2) > 0x20 || (Ram16(actor + 2) & 3)) {
                continue;
            }
            CallKeeping(cpu, 0x05D276, [&] {
                cpu.a[0] = 0xFF000000u | actor;
                SetRam8(actor + 1, 1);
                SetRam16(kVars - 0x1C38, 0x100); // (room in the list)
            });
            std::copy(ram.begin(), ram.end(), m.ram.begin());
            std::copy(lists.begin(), lists.end(), m.videoRam.begin());
        }
        g_leftOut.clear();
        return false;
    }

    // 05D102: a list begun (A4 the one not shown): its pieces on the side from none
    bool ListBegun(M68K &) {
        g_pieces[Ram16(kListBase) == 0x9000 ? 1 : 0].clear();
        return false;
    }

    // At each bhi after the object writer's cmpi.w #$1C0,d3 (d3: the piece's column in the raster; the piece d3, d4,
    // d5, d6, as movem.w writes it at A4): a piece that is dropped is kept when, moved by the shift, it is in the picture
    bool Admit(M68K &cpu) {
        if (!FeatureOn(kWideFeature) || !StageShown()) {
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
        Keep(cpu.a[4], static_cast<uint16_t>(cpu.d[3]), static_cast<uint16_t>(cpu.d[4]), static_cast<uint16_t>(cpu.d[5]),
             static_cast<uint16_t>(cpu.d[6]));
        return false;
    }

    // The characters' writer (05D950 on) draws them in blocks of pieces, each block's column in d0 and its right end
    // (its column and its width) in d5, and has its own tests: a block from 1C0 on is left out (05D976, the character
    // facing right; 05D9FE, left), and one whose right end is left of 30 (05D998; 05DA06). At each test's branch, a
    // block that, moved by the shift, is in the picture is kept as the writer would have written it (05D988-05D9D4;
    // 05DA18-05DA46): its y the block's below d4, its attributes the block's with the character's colour, its tile.
    bool Shown(int left, int right) {
        return FeatureOn(kWideFeature) && StageShown() && right + 16 - g_shift > 0 && // (right: its last tile's column)
               left - g_shift <= Video::kFirstColumn + Video::kWidth + kSide - 1;
    }
    // (05D9AA, 05DA1C: the colour the character's +17 has if its top bit is set, or its +1E while it flashes)
    uint16_t Coloured(const M68K &cpu, uint16_t attributes) {
        const uint32_t a0 = cpu.a[0];
        int colour = -1;
        if ((Ram8(kVars + 0x190) & 0x80) && static_cast<int16_t>(Ram16(a0 + 0xC)) <= 8 && (cpu.d[7] & 0x80)) {
            colour = Ram8(a0 + 0x1E);
        } else if (Ram8(a0 + 0x17) & 0x80) {
            colour = Ram8(a0 + 0x17);
        }
        return colour < 0 ? attributes : static_cast<uint16_t>((attributes & 0xFFE0) | (colour & 0x1F));
    }
    // 05D97A (facing right, d0 from 1C0 on): A2 at the block's y, attributes and tile
    bool BlockRight(M68K &cpu) {
        const int x = static_cast<int16_t>(cpu.d[0]);
        if (x < 0x1C0 || !Shown(x, x + 16)) {
            return false;
        }
        const uint32_t a2 = cpu.a[2];
        const auto y = static_cast<uint16_t>(cpu.d[4] - Ram16(a2));
        Keep(cpu.a[4], static_cast<uint16_t>(x), y, Ram16(a2 + 4), Coloured(cpu, Ram16(a2 + 2)));
        return false;
    }
    // 05D99C (facing right, the right end in d5 left of 30): d1 its y, d6 its attributes, A2 at its tile
    bool BlockLeft(M68K &cpu) {
        const int right = static_cast<int16_t>(cpu.d[5]), x = static_cast<int16_t>(cpu.d[0]);
        if (right >= 0x30 || !Shown(x, right)) {
            return false;
        }
        Keep(cpu.a[4], static_cast<uint16_t>(x), static_cast<uint16_t>(cpu.d[1]), Ram16(cpu.a[2]),
             Coloured(cpu, static_cast<uint16_t>(cpu.d[6])));
        return false;
    }
    // 05DA02 and 05DA0A (facing left: from 1C0 on, or the right end left of 30): d1 its y, d6 its attributes (flipped
    // when written), A2 at its tile
    bool BlockFlipped(M68K &cpu, bool past) {
        const int x = static_cast<int16_t>(cpu.d[0]), right = static_cast<int16_t>(cpu.d[5]);
        if (past ? x < 0x1C0 || !Shown(x, x + 16) : right >= 0x30 || !Shown(x, right)) {
            return false;
        }
        Keep(cpu.a[4], static_cast<uint16_t>(x), static_cast<uint16_t>(cpu.d[1]), Ram16(cpu.a[2]),
             Coloured(cpu, static_cast<uint16_t>(cpu.d[6] ^ 0x20)));
        return false;
    }
    bool BlockRightFlipped(M68K &cpu) {
        return BlockFlipped(cpu, true);
    }
    bool BlockLeftFlipped(M68K &cpu) {
        return BlockFlipped(cpu, false);
    }

    // The list the picture is made from, as the board has taken it: the pieces of the game's list it is (900000 or
    // 904000, by the object base register) put in at their places
    void Taken(uint16_t *list, int &last) {
        if (!g_machine || !g_machine->video.wide.side) {
            return; // (a list kept while wide, shown the frame it is not: its pieces' x would wrap into the picture)
        }
        // (the list the board shows: its object base register, as Video::LatchObjectsCps1 reads it; 9000 or 9040)
        const uint32_t base = (static_cast<uint32_t>(g_machine->cpsA[0]) * 256) & 0x3F800;
        if (base != 0x00000 && base != 0x04000) {
            return;
        }
        const std::vector<Piece> *pieces = &g_pieces[base == 0x04000 ? 1 : 0];
        if (pieces->empty()) {
            return;
        }
        constexpr int kMost = 0x1000; // (Video's list: 1024 entries of four words)
        static uint16_t made[kMost];
        int n = 0;
        size_t next = 0;
        for (int entry = 0; entry <= last / 4 + 1 && n < kMost; entry++) {
            for (; next < pieces->size() && (*pieces)[next].at <= entry && n < kMost; next++) {
                std::copy(std::begin((*pieces)[next].words), std::end((*pieces)[next].words), made + n);
                n += 4;
            }
            if (entry <= last / 4 && n < kMost) {
                std::copy(list + entry * 4, list + entry * 4 + 4, made + n);
                n += 4;
            }
        }
        std::copy(made, made + n, list);
        last = n - 4;
    }
} // namespace

// The pieces kept on the side, in the save state: a frame put back shows a list made before it as it was (not part of
// the game's state the hashes compare; a state saved before them has none)
void WideState(Archive &ar) {
    for (auto &pieces : g_pieces) {
        if (!ar.Saving() && ar.AtEnd()) {
            pieces.clear();
            continue;
        }
        ar.Vec(pieces);
    }
}

// The list the picture is made from, with the pieces kept on the side (four_label.cpp's change of the list calls it)
void WideObjectsTaken(uint16_t *list, int &last) {
    Taken(list, last);
}

void WideFrame(Machine &machine) {
    g_machine = &machine;
    if (!machine.video.objectsTaken) {
        machine.video.objectsTaken = WideObjectsTaken;
    }
    auto &wide = machine.video.wide;
    wide.side = FeatureOn(kWideFeature) && StageShown() ? kSide : 0;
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
    // (its own switch, off unless turned on: not the launcher's Widescreen, which the collection keeps for every game
    // at once, as wof's is still being made; a name from "widescreen" on, so online play and the replays treat it as
    // one: port/netplay.cpp, Shared)
    g.features.push_back({kWideFeature, "Display", "Widescreen",
                          "Rounds are shown in 16:9, with more of the scenery on each side. Its own switch, off unless "
                          "turned on: the launcher's Widescreen does not set it."});
    g.widestPicture = [] { return Video::kWidth + (FeatureOn(kWideFeature) ? 2 * kSide : 0); };
    for (const uint32_t at : {HookAt(0x05D89A), HookAt(0x05D8B0), HookAt(0x05D8D8), HookAt(0x05D8EE), HookAt(0x05DAA6),
                              HookAt(0x05DABE), HookAt(0x05DAF0), HookAt(0x05DB08)}) {
        AddHook(at, "WideObjectEdge", Admit);
    }
    AddHook(HookAt(0x05D97A), "WideBlockRight", BlockRight);
    AddHook(HookAt(0x05DA02), "WideBlockRightFlipped", BlockRightFlipped);
    AddHook(HookAt(0x05D99C), "WideBlockLeft", BlockLeft);
    AddHook(HookAt(0x05DA0A), "WideBlockLeftFlipped", BlockLeftFlipped);
    AddHook(HookAt(0x05D102), "WideListBegun", ListBegun);
    AddHook(HookAt(0x001194), "WideLeftOut", LeftOut);
    AddHook(HookAt(0x05D268), "WideListEnds", ListEnds);
}

} // namespace cps2recomp

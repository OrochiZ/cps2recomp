// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate's fourth player (four.cpp): its "4P".
//
// A player's cursor at the select and its mark as it comes in are objects of the same tiles: the digit (0573 "1",
// 03C6 "2", 030F "3"), the "P" (0583) and an arrow (0592, 0593), in the player's colour; the fourth's are the first's
// in palette 12 (four_select.cpp, four_panel.cpp), which no other object of either has. There is no "4": one is drawn
// in the digits' own hand (outline and fill pens 1-8 as they have them, the fill lighter at the top), put after the
// graphics (the board's 0x8000 tiles: from 8000, as an object's tile number takes; nothing of the game's is there),
// and the "1" of an object in palette 12 made it in the object list the board takes.
//
// Palette 12 is the game's own to fill: at the select a copy of the first's green, in a round whatever the stage puts
// there, so the 4P's colour went with the stage. It has its own instead, a purple (the first's green ramp with red
// and blue for green), put in the palette the board takes (Video::paletteTaken), the game's left as it is; and where
// another object in the list has palette 12 too, the 4P's are moved to one no object in the list has.
#include "four.h"
#include "machine.h"

#include <algorithm>
#include <iterator>
#include <vector>

namespace cps2recomp {

void WideObjectsTaken(uint16_t *list, int &last); // widescreen.cpp

namespace {
    using namespace wof;
    using namespace four;

    constexpr size_t kTileBytes = 128;
    constexpr uint32_t kBoardTiles = 0x8000, kOne = 0x0573;
    constexpr uint16_t kFourPalette = 0x12;
    uint32_t g_new = 0; // (the "4", after the board's graphics; 0 when not made)

    // (the "4": pens as hex digits, '.' clear)
    const char *const kFour[16] = {
        "................", "..222228222228..", "..277728277728..", "..277728277728..",
        "..266628266628..", "..266628266628..", "..255552555518..", "..255555555518..",
        "..144444444418..", "..111111444418..", "..888888133318..", "........133318..",
        "........122218..", "........111118..", "........888888..", "................",
    };

    // A tile's pixels: 16 rows of 8 bytes, the left half's four planes then the right's
    void Put(std::vector<uint8_t> &graphics, size_t tile, int x, int y, char ch) {
        const int value = ch == '.' ? 15 : (ch <= '9' ? ch - '0' : ch - 'A' + 10);
        uint8_t *row = &graphics[tile * kTileBytes + static_cast<size_t>(y) * 8 + static_cast<size_t>(x / 8) * 4];
        const uint8_t mask = static_cast<uint8_t>(1 << (7 - (x & 7)));
        for (int plane = 0; plane < 4; plane++) {
            row[plane] = static_cast<uint8_t>(((value >> plane) & 1) ? (row[plane] | mask) : (row[plane] & ~mask));
        }
    }

    void AddFour(std::vector<uint8_t> &graphics) {
        if (graphics.size() != kBoardTiles * kTileBytes) {
            return;
        }
        g_new = kBoardTiles;
        graphics.resize((g_new + 16) * kTileBytes, 0xFF); // (a row of 16, as a block of objects finds its tiles)
        for (int y = 0; y < 16; y++) {
            for (int x = 0; x < 16; x++) {
                Put(graphics, g_new, x, y, kFour[y][x]);
            }
        }
    }
    const bool kFourAdded = SetGraphicsAdjust(AddFour);

    // (the 4P's tiles: the "4", the "P", the arrow)
    bool OfTheMark(uint16_t tile) {
        return tile == g_new || tile == 0x0583 || tile == 0x0592 || tile == 0x0593;
    }
    void FourObjects(uint16_t *list, int &last) {
        WideObjectsTaken(list, last);
        bool used[32] = {}, mark = false;
        for (int i = 0; i <= last; i += 4) {
            const int palette = list[i + 3] & 0x1F;
            if (list[i + 2] == kOne && palette == kFourPalette) {
                list[i + 2] = static_cast<uint16_t>(g_new);
            }
            if (palette == kFourPalette && OfTheMark(list[i + 2])) {
                mark = true;
            } else {
                used[palette] = true;
            }
        }
        if (!mark || !used[kFourPalette]) {
            return;
        }
        int free = -1;
        for (int p = 31; p >= 0 && free < 0; p--) {
            free = used[p] ? -1 : p;
        }
        if (free < 0) {
            return; // (every palette in use: the 4P keeps 12's, as the board would show it)
        }
        for (int i = 0; i <= last; i += 4) {
            if ((list[i + 3] & 0x1F) == kFourPalette && OfTheMark(list[i + 2])) {
                list[i + 3] = static_cast<uint16_t>((list[i + 3] & ~0x1F) | free);
            }
        }
    }

    // The 4P's colours, in the palette its "4" has in the list the board has taken (the list is part of a save state,
    // so they follow from the game's state alone): outline 1, fill 2-8 from dark to light, as the first's green
    constexpr uint16_t kPurple[16] = {0xF111, 0xF606, 0xF828, 0xFA3A, 0xFC5C, 0xFD8D, 0xFEBE, 0xFFCF,
                                      0xFFFF, 0xF000, 0xF000, 0xF000, 0xF000, 0xF000, 0xF000, 0xF000};
    const Machine *g_machine = nullptr;
    void MarkColours(native_video::PaletteUpload &upload) {
        if (!wof::four::g_four || !g_machine || g_new == 0 || !(upload.pages & 1)) {
            return;
        }
        const uint16_t *list = g_machine->video.LatchedObjects();
        for (int i = 0; i < 0x1000; i += 4) {
            if (list[i + 2] == g_new) {
                const int palette = list[i + 3] & 0x1F;
                std::copy(std::begin(kPurple), std::end(kPurple), &upload.colours[0][palette * 16]);
                return;
            }
        }
    }
} // namespace

// Each frame: the object list's "4" while four play is on, and its colours
void LabelFrame(Machine &machine) {
    g_machine = &machine;
    machine.video.paletteTaken = machine.nativeVideo.paletteTaken = MarkColours;
    if (wof::four::g_four && g_new != 0) {
        machine.video.objectsTaken = FourObjects;
    } else if (machine.video.objectsTaken == FourObjects) {
        machine.video.objectsTaken = WideObjectsTaken;
    }
}

} // namespace cps2recomp

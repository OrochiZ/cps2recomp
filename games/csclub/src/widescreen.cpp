// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Chanh Allaux
//
// Capcom Sports Club: widescreen, 64 columns more on each side (16:9 where the board's picture is 4:3), everywhere:
// the menus, the attract mode and the matches. Only what is shown changes: the game, its camera and its players keep
// the board's bounds, so its memory is the same with widescreen or without (only a marker at the screen's edge goes in
// the object list at another place). Online, both machines have it or neither (port/netplay.cpp).
// - The menus' backgrounds are patterns that go on past the board's edges, and their objects are drawn where the game
//   puts them (the board's picture in the middle). A picture painted only as wide as the board's (the galaxy behind the
//   titles) is black on each side.
// - A soccer match: the game draws its characters, the stands and the crowd as far as the added columns, and the
//   pitch (scroll 3) and the stands at its ends (scroll 2) are painted there too. But the stage is only as wide as the
//   camera goes plus the board's picture: the 16-pixel screen's map is 1024 pixels across, and past either end of the
//   stage it wraps round to the other end's stand. So near an end (the camera within 64 of where it stops: its record's
//   ends, C0 and 340) the picture is moved over by the columns missing: the scroll screens and the objects of the
//   pitch, not the score's line (its flags, scores, clock and texts: palettes 10-17).
// - Basketball's courts are the same (their cameras' ends -40 and 240, or -20 and 220: nothing is painted past them);
//   tennis's court is shown whole, its trees on each side.
// - The markers (markers.cpp) are kept at the wide picture's edges, not the board's.
#include "parts.h"
#include "game.h"
#include "machine.h"
#include "state.h"

#include <algorithm>

namespace cps2recomp::csclub {

namespace {
    constexpr int kSide = Video::kWideSide;
    // A match's camera, soccer's or basketball's (tennis's court is shown whole): its routine each frame (A6 its
    // record), and where it stops, as its record says (csclub.h). The routine is not run every frame (not while a goal
    // is celebrated, nor on a frame the game is late): a match is on for this many frames after it last ran
    constexpr int kPitchFrames = 120;
    // (the score's line: its objects' palettes)
    constexpr uint16_t kPanelFirst = 0x10, kPanelLast = 0x17;

    // Kept in a save state, whether widescreen is on or not (the same on every machine)
    struct Memory {
        int sinceCamera = kPitchFrames; // frames since a match's camera ran
        uint32_t record = 0;            // its record
    } g_mem;

    int g_shift = 0; // the picture moved over this frame: negative to the left (near the stage's left end)

    bool PitchShown() {
        return g_mem.sinceCamera < kPitchFrames;
    }

    // How far the picture is moved over for a camera at x (0 within 64 of neither end)
    int ShiftFor(int x) {
        const int left = static_cast<int16_t>(Ram16(g_mem.record + kCameraLeftEnd));
        const int right = static_cast<int16_t>(Ram16(g_mem.record + kCameraRightEnd));
        if (x < left || x > right || right - left < 2 * kSide) {
            return 0;
        }
        return x - std::clamp(x, left + kSide, right - kSide);
    }

    int MoveObject(uint32_t, uint16_t attributes, int) {
        const uint16_t palette = attributes & 0x1F;
        return palette >= kPanelFirst && palette <= kPanelLast ? 0 : g_shift;
    }
} // namespace

bool WideOn() {
    return FeatureOn("widescreen");
}

int WideSide() {
    return WideOn() ? kSide : 0;
}

int WidePitchShift() {
    return WideOn() && PitchShown() ? ShiftFor(static_cast<int16_t>(Ram16(g_mem.record + kCameraPlace))) : 0;
}

void WidescreenBeforeFrame(Machine &machine) {
    const bool pitch = PitchShown();
    g_mem.sinceCamera = std::min(g_mem.sinceCamera + 1, kPitchFrames);
    Video::Wide &wide = machine.video.wide;
    wide = {};
    g_shift = 0;
    if (!WideOn()) {
        return;
    }
    wide.side = kSide;
    // (the scroll screens' places as the frame begins are what its picture is drawn with; a match's two are the same,
    // and the stage's place within the camera's ends: elsewhere the camera's record is another's)
    const int x = static_cast<int16_t>(Ram16(kScroll2XValue));
    if (pitch && x == static_cast<int16_t>(Ram16(kScroll3XValue))) {
        g_shift = ShiftFor(x);
    }
    wide.scroll[0] = wide.scroll[1] = wide.scroll[2] = g_shift;
    wide.object = g_shift ? MoveObject : nullptr;
}

void WidescreenState(Archive &ar) {
    ar.Mark(0x43535753); // CSWS
    ar.Pod(g_mem);
}

void RegisterWidescreen() {
    Game &g = TheGame();
    g.features.push_back({"widescreen", "Display", "Widescreen",
                          "The game is shown in 16:9, with more of the pitch on each side: the menus, the attract mode and "
                          "the matches. Only the picture is wider: the game is played as on the board.",
                          kFeatureFirstPage});
    g.widestPicture = [] { return Video::kWidth + (FeatureOn("widescreen") ? 2 * kSide : 0); };
    AddHook(HookAt(kSoccerCamera), "SoccerCamera", [](M68K &c) {
        g_mem = {0, c.a[6] & 0xFFFFFF};
        return false;
    });
    AddHook(HookAt(kBasketballCamera), "BasketballCamera", [](M68K &c) {
        g_mem = {0, c.a[6] & 0xFFFFFF};
        return false;
    });
}

} // namespace cps2recomp::csclub

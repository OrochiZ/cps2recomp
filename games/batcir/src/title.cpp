// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Battle Circuit: "Straight to the title" (the Game page), as in the other games. When the board starts (switched on,
// or reset from the menu), everything before the title is run unseen and unheard, as fast as it goes: the board's start,
// the ranking, Capcom's and QSound's notices and the story. Nothing of the game is changed, only not shown.
//
// The show's part (batcir.h, kShowPart) is 0 through the board's start (to about frame 460), then 4 the ranking, 8 and
// 0C the notices, 10 to 18 the story and 1C the title (from about frame 4575). A credit, a game begun or a part past
// the title ends the skipping too.
#include "batcir.h"
#include "beat.h"

namespace cps2recomp {

namespace {
    using namespace batcir;

    constexpr int kSkipMost = 6000; // frames after which the skipping is given up
    bool g_skipping = false, g_fast = false;
    int g_frames = 0;

    void Fast(bool on) {
        if (on != g_fast) {
            g_fast = on;
            SetFastForward(on);
        }
    }
} // namespace

void TitleFrame(Machine &machine) {
    // (a mode of the menu started: its start is its own, and so is running unseen)
    if (beat::AttractMode() || beat::ScoreAttack() || beat::Viewing()) {
        g_skipping = g_fast = false;
        return;
    }
    if (machine.frame <= 1 && !g_skipping) {
        g_skipping = FeatureOn("skip_intro");
        g_frames = 0;
    }
    if (g_skipping) {
        if (Ram16(kShowPart) >= kShowTitle || Ram16(kCredits) != 0 || Ram8(kPhase) != 0 || ++g_frames > kSkipMost) {
            g_skipping = false;
        }
    }
    Fast(g_skipping);
}

void RegisterTitle() {
    TheGame().features.push_back({"skip_intro", "Game", "Straight to the title", "Goes straight to the title when the game starts or resets.", 0});
}

} // namespace cps2recomp

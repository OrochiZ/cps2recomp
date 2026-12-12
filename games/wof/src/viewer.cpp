// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate: the stage viewer (beat/beat.h). A game is begun unseen at the part chosen (the stage byte, as
// "Start at stage" puts it: game.cpp), and once it is played the camera is the viewer's, the players kept out of harm.
//
// Each scroll screen has a record of 0x200 bytes from A5-578 (wof.h's kCamera: the near screen's, the playfield; the
// far screen's after it): its place across at +04 and up and down at +08. Every frame 0186AC keeps where it was (+70,
// +72), moves it after the players, three pixels at most (01882C across, between the least and most at +9C and +9A;
// 018728 up and down), and then draws what it has crossed: a column at 01890E (moved right) or 018974 (left), a row at
// 0189D2 (down) or 018A30 (up), each as the place passes a 32-pixel step. While viewing, the near screen's routine
// takes the viewer's place instead of the players' (CameraMoves): across first, then up and down, a step a frame, and
// on to the drawing of what it crossed, so that the game draws the stage as it would. The far screen's is the game's,
// which moves it after the near one (each part's script).
//
// Each part's way is where the camera went in made-up play from that part's start (camera and stage every 100 frames,
// 30,000 frames with the cheats on): the furthest it got, in order. The game takes the camera on by itself as the players
// clear each fight, and back and forth within it, so the way goes from its start to its end. Where a part goes on in
// another place of the map (round 8 and round 9 after their first fights: the camera from y 528 to 0, and 512 to 208),
// the way is the first place's: the viewer moves the camera a few pixels a frame, and between the two it would show
// what lies between them in the map. Round 7's ship is the first ship's deck (to 560): further on, the map is another
// ship's, which the game changes to as it goes on, and the viewer would show the first's map past its end. Not here: the
// two bonus rounds (not played at step 8), and the last fight (one screen, whose own clock, which the viewer does not
// hold, ends the game).
#include "beat.h"
#include "lift.h"
#include "machine.h"
#include "state.h"
#include "wof.h"

#include <algorithm>
#include <cstdint>
#include <vector>

namespace cps2recomp {

namespace {
    using namespace wof;

    struct Viewed {
        const char *name;
        uint8_t stage;
        std::vector<beat::Description::Place> way;
    };
    const Viewed kViewed[] = {
        {"Round 1", 0x00, {{32, 0}, {2324, 0}}},
        {"Round 2", 0x01, {{1815, 0}, {3837, 0}}},
        {"Round 3", 0x03, {{0, 0}, {2616, 0}}},
        {"Round 3, second half", 0x04, {{0, 256}, {384, 256}}},
        {"Round 4", 0x05, {{528, 0}, {640, 144}, {1072, 144}, {1190, 240}, {2176, 240}}},
        {"Round 5", 0x06, {{0, 0}}},
        {"Round 5, second half", 0x07, {{0, 0}, {1536, 0}}},
        {"Round 6", 0x08, {{4630, 0}, {2400, 0}}},
        {"Round 7", 0x0A, {{400, 0}, {560, 0}}},
        {"Round 8", 0x0B, {{0, 528}, {384, 528}}},
        {"Round 9", 0x0C, {{0, 512}, {384, 512}}},
    };

    // How long a part has been played on the way to it, and the place the viewer asks for (-1: none); the save
    // state's
    struct Kept {
        int32_t playing = 0;
        int32_t x = -1, y = -1;
    };
    Kept g_kept;

    constexpr uint32_t kNear = kCameraX - 4; // (the near screen's record)

    // 0186AC: a screen's camera is about to move after the players
    bool CameraMoves(M68K &c) {
        if (!beat::StageViewer() || beat::Starting() || g_kept.x < 0 || (c.a[0] & 0xFFFFFF) != kNear) {
            return false;
        }
        const int16_t x = static_cast<int16_t>(Ram16(kNear + 4)), y = static_cast<int16_t>(Ram16(kNear + 8));
        SetRam16(kNear + 0x70, static_cast<uint16_t>(x));
        SetRam16(kNear + 0x72, static_cast<uint16_t>(y));
        if (g_kept.x != x) {
            const int step = g_kept.x > x ? std::min(g_kept.x - x, kMostStep) : -std::min(x - g_kept.x, kMostStep);
            SetRam16(kNear + 4, static_cast<uint16_t>(x + step));
            c.pc = step > 0 ? kDrawRight : kDrawLeft;
            return true;
        }
        if (g_kept.y >= 0 && g_kept.y != y) {
            const int step = g_kept.y > y ? std::min(g_kept.y - y, kMostStep) : -std::min(y - g_kept.y, kMostStep);
            SetRam16(kNear + 8, static_cast<uint16_t>(y + step));
            c.pc = step > 0 ? kDrawDown : kDrawUp;
            return true;
        }
        Return(c); // (where the viewer has it: nothing to draw)
        return true;
    }

    bool ToStage(Machine &machine, int stage, int32_t &frames) {
        const Viewed &want = kViewed[stage];
        if (!Ram8(kGameOn)) {
            // (a credit once the show has begun, then Start and Attack, by turns: Start begins the game, Attack takes
            // the character the cursor is on)
            g_kept.playing = 0;
            if (machine.frame > kShowFrames && Ram8(kChute + kChuteCredits) == 0 && !(frames & 0x100)) {
                SetRam8(kChute + kChuteCredits, 1);
            }
            machine.players[0] = (frames & 4) ? ((frames & 8) ? kStart : kPunch1) : 0;
            return false;
        }
        if (Ram16(kStep) != kStepPlay || Ram8(kStage) != want.stage) {
            // (the game's opening and the character select: Attack takes them on)
            g_kept.playing = 0;
            machine.players[0] = (frames & 4) ? kPunch1 : 0;
            return false;
        }
        return ++g_kept.playing > 60;
    }

    void View(Machine &, int, int x, int y) {
        // (the players out of harm, and the clock still)
        for (int n = 0; n < kPlayers; n++) {
            const uint32_t p = Player(n);
            if (Ram8(p + kInPlay) == 1) {
                SetRam16(p + kHealth, static_cast<uint16_t>(kHealthFull));
            }
            SetRam8(kLives + static_cast<uint32_t>(n), 2);
        }
        SetRam8(kClockFraction, 0xFC);
        g_kept.x = beat::StageViewer() ? x : -1;
        g_kept.y = beat::StageViewer() ? y : -1;
    }
} // namespace

// The stage a game the viewer begins is to start at (game.cpp's GameBegins)
int ViewerStage() {
    return kViewed[beat::ViewedStage()].stage;
}

void ViewerState(Archive &ar) {
    ar.Pod(g_kept);
}

void DescribeViewer(beat::Description &d) {
    AddHook(HookAt(kCameraMoves), "CameraMoves", CameraMoves);
    for (const Viewed &v : kViewed) {
        d.stages.push_back(v.name);
    }
    d.toStage = ToStage;
    d.stagePath = [](int stage, std::vector<beat::Description::Place> &way) { way = kViewed[stage].way; };
    d.stageCamera = [](int &x, int &y) {
        x = static_cast<int16_t>(Ram16(kCameraX));
        y = static_cast<int16_t>(Ram16(kCameraY));
    };
    d.view = View;
    d.viewLayers = 0xD; // (the panel's screen left out, as in the other CPS-1 games)
}

} // namespace cps2recomp

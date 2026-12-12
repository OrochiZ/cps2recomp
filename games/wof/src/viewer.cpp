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
// 30,000 frames with the cheats on; 80,000 for rounds 7 to 9): the furthest it got, in order. The game takes the camera
// on by itself as the players clear each fight, and back and forth within it, so the way goes from its start to its end.
//
// Some parts go on in another place: the game puts the camera there at once and gives the screens' records another
// set of tiles (+84, +A4 the blocks, +6C the set by the block) and the far screen another layout (+80), the board
// another layer control and priority masks (A5-1C68 on) and the scroll screens other palettes (A5-57), as the players
// clear a place (round 7's ships and their hold, rounds 8 and 9 after their first fights). Each such place is a stage
// of the viewer's own: the part is begun as for its first place, and then the viewer does what the game does there (Jump):
// the records' tiles, both cameras and the layers as the game had them on arriving (from the same made-up play), the
// far screen told the near one has not moved (+9E and +A0: it follows the near one by how far it went, 018F96), the near
// screen drawn again by the game's own routine for a part's start (018BD2), on the next frame the far screen by its own
// (01937E), and on the next the palettes loaded at their full brightness (0078B8, as a place's are once faded in).
//
// The two bonus rounds are one screen each, played at steps 18 and 20 (24 for the training of a game of one), not 8,
// each with a clock of its own (the eating contest's in its record, 05B240). While one is viewed the game's tasks are
// held: each that wakes from its wait for a frame (0866) goes back to sleep, so nothing goes on and nothing ends, and
// the interrupts draw the screen and play the music as ever. The last fight is played at step 8, with its own clock at
// A5+1DE, which the viewer holds.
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

    // Another place of a part: the screens' records as the game has them there (the near screen's set of tiles, its
    // blocks and whether the set goes by the block; the far screen's layout and set, and its camera), and the game's
    // layer control and its three priority masks (A5-1C68 on, which the board's registers are given every frame)
    struct Place {
        uint32_t nearSet, nearBlocks;
        uint8_t nearByBlock;
        uint32_t farLayout, farSet;
        int16_t farX, farY;
        uint16_t layers[4];
        uint8_t palettes; // (A5-57: the scroll screens' palettes, 0078B8 loads them)
    };
    constexpr uint16_t kShips[4] = {0x139C, 0x003F, 0x01FF, 0x7FFF};
    constexpr Place kShip2 = {0x0BCEEA, 0x0B2EEA, 0, 0x0D85F2, 0x0DA99A, 1280, 0, {kShips[0], kShips[1], kShips[2], kShips[3]}, 0x0A};
    constexpr Place kShip3 = {0x0CE5DA, 0x0B2EEA, 0, 0x0D85F2, 0x0DA99A, 2720, 0, {kShips[0], kShips[1], kShips[2], kShips[3]}, 0x0A};
    constexpr Place kHold = {0x0CAB1A, 0x0B2EEA, 0xFF, 0x0D8662, 0x0DA99A, 256, 256, {kShips[0], kShips[1], kShips[2], kShips[3]}, 0x0A};
    constexpr Place kHoldUp = {0x0BCEEA, 0x0B2EEA, 0xFF, 0x0D8662, 0x0DA99A, 606, 57, {0x1C9C, 0x003F, 0x01FF, 0x7FFF}, 0x0A};
    constexpr Place kRound8 = {0x0C31CA, 0x0B2EEA, 0, 0x0D8762, 0x0DC27A, 0, 0, {0x12DC, 0x07FF, 0x40FF, 0x7FFF}, 0x11};
    constexpr Place kRound8End = {0x0C31CA, 0x0B2EEA, 0, 0x0D8762, 0x0DC27A, 1280, 0, {0x12DC, 0x07FF, 0x40FF, 0x7FFF}, 0x12};
    constexpr Place kRound9 = {0x0D39AA, 0x0BAEEA, 0, 0x0D87E2, 0x0DD4BA, 0, 208, {0x139C, 0x0000, 0x0000, 0x7FFF}, 0x13};
    constexpr uint32_t kLayers = kVars - 0x1C68, kPalettes = kVars - 0x57;

    // A step of the game's at which a part is played (kStepPlay, but the bonus rounds')
    constexpr uint16_t kStepEating = 0x18, kStepTraining = 0x20, kStepTrainingToo = 0x24;

    struct Viewed {
        const char *name;
        uint8_t stage;
        std::vector<beat::Description::Place> way;
        const Place *place = nullptr; // (another place of the part: the viewer jumps there)
        uint16_t step = kStepPlay;
    };
    const Viewed kViewed[] = {
        {"Round 1", 0x00, {{32, 0}, {2324, 0}}},
        {"Round 2", 0x01, {{1815, 0}, {3837, 0}}},
        {"Bonus: the eating contest", 0x02, {{0, 0}}, nullptr, kStepEating},
        {"Round 3", 0x03, {{0, 0}, {2616, 0}}},
        {"Round 3, second half", 0x04, {{0, 256}, {384, 256}}},
        {"Round 4", 0x05, {{528, 0}, {640, 144}, {1072, 144}, {1190, 240}, {2176, 240}}},
        {"Round 5", 0x06, {{0, 0}}},
        {"Round 5, second half", 0x07, {{0, 0}, {1536, 0}}},
        {"Round 6", 0x08, {{4630, 0}, {2400, 0}}},
        {"Bonus: the training dummies", 0x09, {{0, 0}}, nullptr, kStepTraining},
        {"Round 7", 0x0A, {{400, 0}, {560, 0}}},
        {"Round 7, second ship", 0x0A, {{1280, 0}, {1877, 0}}, &kShip2},
        {"Round 7, third ship", 0x0A, {{2512, 0}, {3186, 0}}, &kShip3},
        {"Round 7, the hold", 0x0A, {{3840, 256}, {4160, 256}, {4160, 67}}, &kHold},
        {"Round 7, out of the hold", 0x0A, {{4160, 57}, {4160, 0}, {4402, 0}}, &kHoldUp},
        {"Round 8", 0x0B, {{0, 528}, {384, 528}}},
        {"Round 8, second place", 0x0B, {{0, 0}, {848, 0}}, &kRound8},
        {"Round 8, third place", 0x0B, {{1280, 0}, {1378, 17}, {1427, 71}, {1485, 103}}, &kRound8End},
        {"Round 9", 0x0C, {{0, 512}, {384, 512}}},
        // (the camera goes up and down here: the way at the height it kept along each stretch)
        {"Round 9, second place",
         0x0C,
         {{0, 220},
          {256, 220},
          {384, 215},
          {512, 248},
          {640, 235},
          {768, 221},
          {896, 208},
          {1024, 214},
          {1152, 244},
          {1280, 249},
          {1536, 243},
          {1664, 210},
          {1792, 208},
          {2176, 208},
          {2304, 228},
          {2432, 209},
          {2560, 208},
          {3584, 208},
          {3712, 249},
          {3968, 252}},
         &kRound9},
        {"The last fight", 0x0D, {{128, 208}, {369, 208}}},
    };

    // How long a part has been played on the way to it, the place the viewer asks for (-1: none), and how far the jump
    // to another place has gone (0 not begun, 1 the near screen drawn, 2 both); the save state's
    struct Kept {
        int32_t playing = 0;
        int32_t x = -1, y = -1;
        int32_t jumped = 0;
    };
    Kept g_kept;
    constexpr int32_t kArrived = 60; // (frames the part is played before the viewer has it)

    constexpr uint32_t kNear = kCameraX - 4; // (the near screen's record)
    constexpr uint32_t kFar = kNear + 0x100; // (the far screen's, A5-478)
    constexpr uint32_t kDrawNear = 0x018BD2, kDrawFar = 0x01937E; // (each draws its screen whole, as a part starts)
    constexpr uint32_t kLoadPalettes = 0x0078B8;                    // (every palette, by A5-57, A5-47 and A5-52)
    constexpr uint32_t kTaskWakes = 0x00086C;                      // (a task wakes from its wait)
    constexpr uint32_t kTaskSleeps = 0x00086A;                     // (trap 3: asleep, d0 frames)
    constexpr uint32_t kOwnClock = kVars + 0x1DE;                  // (the last fight's seconds)

    const Viewed &Viewing() {
        return kViewed[beat::ViewedStage()];
    }

    // To another place of the part, as the game goes there (on the near screen's camera's frame: true, the CPU sent on)
    bool Jump(M68K &c) {
        const Viewed &v = Viewing();
        if (!v.place || g_kept.jumped >= 3) {
            return false;
        }
        if (g_kept.jumped == 0) {
            const Place &p = *v.place;
            SetRam32(kNear + 0x84, p.nearSet);
            SetRam32(kNear + 0xA4, p.nearBlocks);
            SetRam8(kNear + 0x6C, p.nearByBlock);
            SetRam32(kFar + 0x80, p.farLayout);
            SetRam32(kFar + 0x84, p.farSet);
            SetRam16(kNear + 4, static_cast<uint16_t>(v.way[0].x));
            SetRam16(kNear + 8, static_cast<uint16_t>(v.way[0].y));
            SetRam16(kFar + 4, static_cast<uint16_t>(p.farX));
            SetRam16(kFar + 8, static_cast<uint16_t>(p.farY));
            // (the far screen follows the near one by how far it went since it last looked, 018F96: not the jump)
            SetRam16(kFar + 0x9E, static_cast<uint16_t>(v.way[0].x));
            SetRam16(kFar + 0xA0, static_cast<uint16_t>(v.way[0].y));
            for (int n = 0; n < 4; n++) {
                SetRam16(kLayers + 2 * static_cast<uint32_t>(n), p.layers[n]);
            }
            g_kept.jumped = 1;
            c.pc = kDrawNear;
            return true;
        }
        if (g_kept.jumped == 1) {
            g_kept.jumped = 2;
            c.pc = kDrawFar;
            return true;
        }
        // (and the place's palettes, at their full brightness, as the game has them once it has faded them in)
        SetRam8(kPalettes, v.place->palettes);
        g_kept.jumped = 3;
        c.pc = kLoadPalettes;
        return true;
    }

    // 0186AC: a screen's camera is about to move after the players
    bool CameraMoves(M68K &c) {
        if (!beat::StageViewer() || beat::Starting() || g_kept.x < 0 || (c.a[0] & 0xFFFFFF) != kNear) {
            return false;
        }
        if (Jump(c)) {
            return true;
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

    // 00086C: a task of the game's wakes from its wait (0866: the registers kept, trap 3 asleep for d0's frames). While
    // a bonus round is viewed it goes back to sleep for a frame (trap 3 again, the registers still kept): every task
    // stays where it is, and the screen is drawn and the music played as ever by the interrupts.
    bool TaskWakes(M68K &c) {
        // (arrived: a bonus round's one place is the game's own camera's, so the viewer asks for none, x -1)
        if (!beat::StageViewer() || beat::Starting() || g_kept.playing <= kArrived || Viewing().step == kStepPlay) {
            return false;
        }
        c.d[0] = (c.d[0] & ~0xFFFFu) | 1;
        c.pc = kTaskSleeps;
        return true;
    }

    // The game's step is the part's: a bonus round's is 20 or 24 for the training, by the players
    bool AtStep(const Viewed &want) {
        const uint16_t step = Ram16(kStep);
        return step == want.step || (want.step == kStepTraining && step == kStepTrainingToo);
    }

    bool ToStage(Machine &machine, int stage, int32_t &frames) {
        const Viewed &want = kViewed[stage];
        if (!Ram8(kGameOn)) {
            // (a credit once the show has begun, then Start and Attack, by turns: Start begins the game, Attack takes
            // the character the cursor is on)
            g_kept.playing = 0;
            g_kept.jumped = 0;
            if (machine.frame > kShowFrames && Ram8(kChute + kChuteCredits) == 0 && !(frames & 0x100)) {
                SetRam8(kChute + kChuteCredits, 1);
            }
            machine.players[0] = (frames & 4) ? ((frames & 8) ? kStart : kPunch1) : 0;
            return false;
        }
        if (!AtStep(want) || Ram8(kStage) != want.stage) {
            // (the game's opening and the character select: Attack takes them on)
            g_kept.playing = 0;
            g_kept.jumped = 0;
            machine.players[0] = (frames & 4) ? kPunch1 : 0;
            return false;
        }
        return ++g_kept.playing > kArrived;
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
        if (Ram8(kStage) == 0x0D) {
            SetRam8(kOwnClock, 60); // (the last fight's)
        }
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
    AddHook(HookAt(kTaskWakes), "ViewerTaskWakes", TaskWakes);
    for (const Viewed &v : kViewed) {
        d.stages.push_back(v.name);
    }
    d.toStage = ToStage;
    d.stagePath = [](int stage, std::vector<beat::Description::Place> &way) { way = kViewed[stage].way; };
    d.stageCamera = [](int &x, int &y) {
        // (before the jump to another place, where it will be)
        const Viewed &v = Viewing();
        if (v.place && g_kept.jumped == 0) {
            x = v.way[0].x;
            y = v.way[0].y;
            return;
        }
        x = static_cast<int16_t>(Ram16(kCameraX));
        y = static_cast<int16_t>(Ram16(kCameraY));
    };
    d.view = View;
    d.viewLayers = 0xD; // (the panel's screen left out, as in the other CPS-1 games)
}

} // namespace cps2recomp

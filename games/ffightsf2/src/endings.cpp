// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Tommy McLeroy. Part of cps2recomp.
//
// Ultra Final Fighter's endings: the fighter's own from Ultra Street Fighter II, in place of Final Fight's story. After
// the last boss Final Fight's ending is held at its first scene, the other game's board (runtime/guest.h) shows the
// ending of whoever is still in play, one player after the other, and Final Fight goes on with its staff and its game over.
//
// The other board plays no match: it is started, a player put in, and its game sent to its ending with the fighter's
// number (as its own ladder leaves them once the last fight is won). That start is made once, on a thread of its own, from
// the board's reset: the same every time, whenever it is made (an ending waits for it if it must).
#include "ffight.h"
#include "ultra.h"

#include "../../../machine/machine.h"
#include "../../../runtime/game.h"
#include "../../../runtime/guest.h"
#include "../../../runtime/lift.h"
#include "../../../runtime/spare.h"
#include "../../../runtime/state.h"

#include <algorithm>
#include <condition_variable>
#include <cstring>
#include <mutex>
#include <thread>
#include <vector>

namespace cps2recomp {
using namespace ffight;

namespace {
    constexpr const char *kGuest = "usf2u";
    // Ultra Street Fighter II's (USA, rc9): its mode words (in a game: 2; the ending: 6; within it the staff roll: 6), the
    // credits, and whose ending it shows (0172CE)
    constexpr uint32_t kTheirStep = 0xFF8000, kTheirMode = 0xFF8004, kTheirScene = 0xFF8008, kTheirCredits = 0xFF82E9, kTheirWinner = 0xFF8C6C,
                       kTheirPlayer = 0xFF844E;
    // Final Fight's: its ending's scenes (018272's table), where the first after the fade is, and the staff with their faces
    constexpr uint32_t kFirstScene = 0x018310, kNoObjects = 0x009634, kNoObjects2 = 0x009842, kDrawList = 0x0165BC, kPlayTune = 0x0009E4;
    constexpr uint16_t kStaffScene = 0x0E, kStaffTune = 0x54;

    struct State {
        uint8_t on = 0;        // 0 not begun, 1 an ending shown, 2 all shown
        uint8_t left = 0;      // the players whose endings are still to come (bits)
        uint8_t player = 0;    // whose is shown
        uint8_t shown = 0;     // frames of it so far, up to kClears
        uint8_t wait = 0;      // his controls are not read until he has let go of what he held
    } g;
    constexpr uint8_t kClears = 3; // (the other board's frames until its picture and sound from before the ending are gone)
    size_t g_soundBefore = 0;

    uint16_t Read(const Machine &m, uint32_t at) {
        return static_cast<uint16_t>(m.ram[at & 0xFFFF] << 8 | m.ram[(at + 1) & 0xFFFF]);
    }
    void Write(Machine &m, uint32_t at, uint16_t value) {
        m.ram[at & 0xFFFF] = static_cast<uint8_t>(value >> 8);
        m.ram[(at + 1) & 0xFFFF] = static_cast<uint8_t>(value);
    }
    void Load(Machine &m, std::vector<uint8_t> data) {
        Archive ar(data, false);
        m.Serialize(ar);
    }

    struct Started {
        std::mutex lock;
        std::condition_variable made;
        bool begun = false, done = false;
        std::vector<uint8_t> state;
    };
    Started &TheStart() {
        static auto &start = *new Started; // (its thread may outlast the game)
        return start;
    }
    void Make() {
        Machine &m = *GuestSpare(kGuest);
        m.drawing = false;
        m.Reset();
        constexpr int kMostFrames = 3000, kSettle = 100;
        int in = 0;
        for (int n = 0; n < kMostFrames && in < kSettle; n++) {
            memset(m.players, 0, sizeof(m.players));
            in = Read(m, kTheirStep) == 2 ? in + 1 : 0;
            if (!in && n > 300) {
                m.ram[kTheirCredits & 0xFFFF] = 2;
                m.players[0] = n / 8 % 2 ? kStart : 0;
            }
            m.RunFrame();
            m.audio.clear();
        }
        std::vector<uint8_t> state;
        Archive ar(state, true);
        m.Serialize(ar);
        Started &start = TheStart();
        std::lock_guard<std::mutex> hold(start.lock);
        start.state = std::move(state);
        start.done = true;
        start.made.notify_all();
    }
    void Begin() {
        Started &start = TheStart();
        if (!start.begun) {
            start.begun = true;
            std::thread(Make).detach();
        }
    }

    // The next player's ending put on the other board; false: none left
    bool NextEnding() {
        while (g.left) {
            g.player = g.left & 1 ? 0 : 1;
            g.left &= static_cast<uint8_t>(~(1u << g.player));
            const int ending = UltraEnding(g.player);
            if (ending < 0) {
                continue;
            }
            if (g.left && UltraEnding(1) == ending) { // (both players' the same: once)
                g.left = 0;
            }
            Begin();
            Started &start = TheStart();
            {
                std::unique_lock<std::mutex> hold(start.lock);
                start.made.wait(hold, [&] { return start.done; });
            }
            Machine &board = *Guest(kGuest);
            Load(board, start.state);
            Write(board, kTheirMode, 6);
            for (uint32_t at = kTheirScene; at < kTheirScene + 0xC; at += 2) {
                Write(board, at, 0);
            }
            Write(board, kTheirPlayer, 0x0101);
            board.ram[kTheirWinner & 0xFFFF] = static_cast<uint8_t>(ending);
            g.wait = 1;
            g.shown = 0;
            return true;
        }
        return false;
    }

    // Final Fight's ending's first scene, every frame of it
    bool FirstScene(M68K &c) {
        if (!UltraMade() || !Guest(kGuest)) {
            return false;
        }
        if (g.on == 0) {
            g.left = static_cast<uint8_t>((Ram8(Player(0) + kInPlay) ? 1 : 0) | (Ram8(Player(1) + kInPlay) ? 2 : 0));
            g.on = NextEnding() ? 1 : 2;
        }
        if (g.on == 2) {
            g = State();
            Call(c, kNoObjects);
            Call(c, kNoObjects2);
            Call(c, kDrawList);
            c.d[0] = kStaffTune;
            Call(c, kPlayTune);
            SetRam16(kShow, kStaffScene);
            SetRam16(kShowSub, 0);
        }
        Return(c);
        return true;
    }
} // namespace

void EndingsBeforeFrame(Machine &machine) {
    g_soundBefore = machine.audio.size();
}

// After the game's frame: the other board's, seen and heard in its place
void EndingsFrame(Machine &machine) {
    if (!UltraMade() || !Guest(kGuest)) {
        return;
    }
    if (Ram16(kStep) == 6) {
        Begin(); // (made ready long before it is wanted)
    }
    if (Ram16(kStep) != 0xC) {
        g = State(); // (the board started again, or another state loaded)
        return;
    }
    if (g.on != 1) {
        return;
    }
    Machine &board = *Guest(kGuest);
    // (his controls, for an ending that asks something: Chun-Li's. Not Start: it would begin a game)
    const uint16_t held = machine.players[g.player] & static_cast<uint16_t>(~kStart);
    memset(board.players, 0, sizeof(board.players));
    if (!held) {
        g.wait = 0;
    }
    if (!g.wait) {
        board.players[0] = held;
    }
    board.drawing = machine.drawing;
    // (its picture the board's own: the set moves some of its game's instructions that native video follows)
    board.ownPicture = true;
    board.nativeVideo.recording = board.nativeVideo.drawsPicture = false;
    board.RunFrame();
    if (Read(board, kTheirStep) != 2 || Read(board, kTheirMode) != 6 || Read(board, kTheirScene) >= 6) {
        board.audio.clear();
        g.on = NextEnding() ? 1 : 2;
        return;
    }
    const bool seen = g.shown >= kClears;
    g.shown += seen ? 0 : 1;
    if (machine.drawing) {
        const int mine = machine.PictureWidth(), theirs = board.PictureWidth(), across = std::min(mine, theirs);
        uint32_t *to = machine.Picture();
        const uint32_t *from = board.Picture();
        std::fill(to, to + static_cast<size_t>(mine) * Video::kHeight, 0u);
        for (int line = 0; line < Video::kHeight && seen; line++) {
            const uint32_t *row = from + static_cast<size_t>(line) * theirs + (theirs - across) / 2;
            std::copy(row, row + across, to + static_cast<size_t>(line) * mine + (mine - across) / 2);
        }
        MarkPictureMade(); // (the GPU has only the game's own)
    }
    const size_t at = std::min(g_soundBefore, machine.audio.size()), made = std::min(machine.audio.size() - at, board.audio.size());
    for (size_t n = 0; n < made && seen; n++) {
        machine.audio[at + n] = static_cast<int16_t>(std::clamp(machine.audio[at + n] + board.audio[n], -32768, 32767));
    }
    board.audio.clear();
}

void EndingsState(Archive &ar) {
    if (!UltraMade()) {
        return;
    }
    ar.Pod(g);
    std::vector<uint8_t> state;
    Machine *board = g.on == 1 ? Guest(kGuest) : nullptr;
    if (ar.Saving() && board) {
        Archive inner(state, true);
        board->Serialize(inner);
    }
    ar.Vec(state);
    if (!ar.Saving() && board && !state.empty()) {
        Load(*board, std::move(state));
    }
}

void RegisterEndings() {
    AddHook(kFirstScene, "UltraEndings", FirstScene);
}

} // namespace cps2recomp

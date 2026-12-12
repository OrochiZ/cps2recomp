// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate's fourth player (four.cpp): the enemies' looking at it and their blows reaching it.
//
// The enemies name the three records by address: they go after one in turn (their +CC or +C7: 0, 1, 2), the nearest
// (003898: by who is in the game, the three's x) or one at random (003D16: a table by who is in the game), and the
// one that last hit them (0040DC: a table of the three by its place times 4); a target's place is kept (+C3) and its
// record (+3A, by a table of the three's offsets, 003D7A). Whether a player is in front of or behind them is asked of
// the three by name (005590, 005606). Their blows, grabs and the like go through the three records one after another
// (from A5+3E1C, 0xE0 each, D7 the count: 00841C and five more), two from a player that turns each frame (A5-5E) and
// back to the first after the third (008DCE, 00908E). Here the fourth is a fourth in each.
#include "four.h"

#include <bit>
#include <cstdlib>

namespace cps2recomp {

namespace {
    using namespace wof;
    using namespace four;

    constexpr uint32_t kPastThird = kVars + 0x40BC; // (the third record's end: FFC0BC)

    bool Is(uint32_t a, uint32_t b) {
        return (a & 0xFFFFFF) == (b & 0xFFFFFF);
    }

    // --- In turn: its count (moveq #2,dN: one more) and the third's place (lea 0x3FDC(a5),a1 and the field cleared:
    // the third's then the fourth's)
    template <int kCountReg> bool TurnCountFour(M68K &c) {
        if (!g_four) {
            return false;
        }
        SetLow16(c.d[kCountReg], 3);
        c.pc += 2;
        c.cycles += 4;
        return true;
    }
    template <uint32_t kField, uint32_t kNext> bool TurnThirdFour(M68K &c) {
        if (!g_four) {
            return false;
        }
        const uint8_t turn = static_cast<uint8_t>(c.d[6]);
        if (turn == 2) {
            c.a[1] = Player(2);
            SetRam8(c.a[0] + kField, 3);
        } else {
            c.a[1] = kFourth;
            SetRam8(c.a[0] + kField, 0);
            SetLow8(c.d[6], 3);
        }
        c.pc = kNext;
        c.cycles += 20;
        return true;
    }

    // --- The nearest of those in the game (003898: D6 its place, or -1), then the target taken (003D32)
    bool NearestFour(M68K &c) { // 003D00 (bpl $3D32, after bsr $3898)
        if (!FourthIn()) {
            return false;
        }
        const auto x = static_cast<int16_t>(Ram16(c.a[0] + 4));
        const int dist4 = std::abs(static_cast<int16_t>(Ram16(kFourth + 4)) - x);
        auto place = static_cast<int8_t>(c.d[6]);
        if (place < 0 || dist4 < std::abs(static_cast<int16_t>(Ram16(Player(place) + 4)) - x)) {
            place = 3;
            SetLow8(c.d[6], 3);
        }
        c.pc = 0x003D32;
        c.cycles += 10;
        return true;
    }
    // ... one at random (003D16: a table by who is in the game; none, no target): the fourth one time in as many as
    // are in the game
    bool RandomFour(M68K &c) { // 003D16
        if (!FourthIn()) {
            return false;
        }
        const int three = std::popcount(static_cast<unsigned>(Ram8(kMaskIn) & 7));
        CallKeeping(c, 0x000F98); // (the game's random numbers, A5-1C42)
        if (three == 0 || Ram8(kVars - 0x1C42) % (three + 1) == 0) {
            SetLow8(c.d[6], 3);
            c.pc = 0x003D32;
            c.cycles += 60;
            return true;
        }
        return false;
    }
    bool TargetFour(M68K &c) { // 003D3C (adda.w $3D7A(pc,d6.w),a1: D6 the place times 2)
        if (!g_four || (c.d[6] & 0xFFFF) != 6) {
            return false;
        }
        c.a[1] = kFourth;
        c.pc = 0x003D40;
        c.cycles += 14;
        return true;
    }
    // ... the one that hit it (0040DC: +7E its place times 4)
    bool HitByFour(M68K &c) { // 0040E0 (move.w $40F0(pc,d1.w),0x3A(a0))
        if (!g_four || (c.d[1] & 0xFFFF) != 0x0C) {
            return false;
        }
        SetRam16(c.a[0] + 0x3A, static_cast<uint16_t>(kFourth));
        c.pc = 0x0040E6;
        c.cycles += 18;
        return true;
    }

    // --- A player in front (005590: D0 the way it faces, D1 its x, D3 its y; -1 when one is near in that way) or one
    // ahead (005606: -1 when every one is behind)
    bool InFrontFour(M68K &c) { // 00559A (move.b -0x3E(a5),d6)
        if (!FourthIn()) {
            return false;
        }
        const auto way = static_cast<int16_t>(c.d[0]);
        const auto dx = static_cast<int16_t>(Ram16(kFourth + 4) - static_cast<uint16_t>(c.d[1]));
        const auto dy = static_cast<uint16_t>(Ram16(kFourth + 8) - static_cast<uint16_t>(c.d[3]) + 8);
        if ((dx ^ way) >= 0 && dy <= 0x10) {
            c.d[0] = 0xFFFFFFFF;
            Return(c);
            return true;
        }
        return false;
    }
    bool AheadFour(M68K &c) { // 005610 (move.b -0x3E(a5),d6)
        if (!FourthIn()) {
            return false;
        }
        const auto way = static_cast<int16_t>(c.d[0]);
        const auto dx = static_cast<int16_t>(Ram16(kFourth + 4) - static_cast<uint16_t>(c.d[1]));
        if ((dx ^ way) >= 0) {
            Return(c); // (D0 as it is: one is ahead)
            return true;
        }
        return false;
    }

    // --- The three records one after another (A: the record, D: the count, at its dbra): the fourth's after the third's
    template <int kA, int kD, uint32_t kLoop> bool RecordsFour(M68K &c) {
        if (!g_four || !Is(c.a[kA], kPastThird) || (c.d[kD] & 0xFFFF) != 0) {
            return false;
        }
        c.a[kA] = kFourth;
        c.pc = kLoop;
        c.cycles += 10;
        return true;
    }
    // ... from the one whose turn it is, back to the first after the last: four of them, the fourth's after the third's
    template <int kD, uint32_t kSize> bool TurnRecordsCountFour(M68K &c) { // (moveq #2,dN or move.w #2,dN)
        if (!g_four) {
            return false;
        }
        SetLow16(c.d[kD], 3);
        c.pc += kSize;
        c.cycles += 4 + 2 * kSize;
        return true;
    }
    template <int kA, uint32_t kNext> bool TurnRecordsFour(M68K &c) { // (the test for the third's end)
        if (!g_four) {
            return false;
        }
        if (Is(c.a[kA], kPastThird)) {
            c.a[kA] = kFourth;
        } else if (Is(c.a[kA], kFourth + kPlayerSize)) {
            c.a[kA] = Player(0);
        } else {
            return false;
        }
        c.pc = kNext;
        c.cycles += 16;
        return true;
    }
} // namespace

void RegisterFourEnemies() {
    AddHook(HookAt(0x003AE0), "TurnCountFour", TurnCountFour<5>);
    AddHook(HookAt(0x003B06), "TurnThirdFour", TurnThirdFour<0xCC, 0x003B0E>);
    AddHook(HookAt(0x00404A), "TurnCountFour", TurnCountFour<5>);
    AddHook(HookAt(0x004070), "TurnThirdFour", TurnThirdFour<0xCC, 0x004078>);
    AddHook(HookAt(0x0044BA), "TurnCountFour", TurnCountFour<5>);
    AddHook(HookAt(0x0044E4), "TurnThirdFour", TurnThirdFour<0xC7, 0x0044EC>);
    AddHook(HookAt(0x00453A), "TurnCountFour", TurnCountFour<5>);
    AddHook(HookAt(0x004560), "TurnThirdFour", TurnThirdFour<0xC7, 0x004568>);
    AddHook(HookAt(0x00460C), "TurnCountFour", TurnCountFour<5>);
    AddHook(HookAt(0x004636), "TurnThirdFour", TurnThirdFour<0xC7, 0x00463E>);
    AddHook(HookAt(0x003D00), "NearestFour", NearestFour);
    AddHook(HookAt(0x003D16), "RandomFour", RandomFour);
    AddHook(HookAt(0x003D3C), "TargetFour", TargetFour);
    AddHook(HookAt(0x0040E0), "HitByFour", HitByFour);
    AddHook(HookAt(0x00559A), "InFrontFour", InFrontFour);
    AddHook(HookAt(0x005610), "AheadFour", AheadFour);
    AddHook(HookAt(0x00843A), "RecordsFour", RecordsFour<1, 7, 0x00841C>);
    AddHook(HookAt(0x00876E), "RecordsFour", RecordsFour<1, 7, 0x008740>);
    AddHook(HookAt(0x008B8C), "RecordsFour", RecordsFour<1, 7, 0x008B68>);
    AddHook(HookAt(0x0094BE), "RecordsFour", RecordsFour<1, 7, 0x009492>);
    AddHook(HookAt(0x009A2C), "RecordsFour", RecordsFour<1, 7, 0x009A0A>);
    AddHook(HookAt(0x009E40), "RecordsFour", RecordsFour<1, 7, 0x009E2C>);
    AddHook(HookAt(0x008DC4), "TurnRecordsCountFour", TurnRecordsCountFour<7, 2>);
    AddHook(HookAt(0x008DF6), "TurnRecordsFour", TurnRecordsFour<1, 0x008E02>);
    AddHook(HookAt(0x009082), "TurnRecordsCountFour", TurnRecordsCountFour<7, 4>);
    AddHook(HookAt(0x0090A6), "TurnRecordsFour", TurnRecordsFour<0, 0x0090B2>);
}

} // namespace cps2recomp

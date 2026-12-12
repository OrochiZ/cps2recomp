// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate's fourth player (four.cpp): its panel, and the mark over it as it comes in.
//
// Each player's panel is on the text screen (scroll 1, 8-pixel tiles, from 908000: a column of 32 rows is 0x80 bytes,
// rows 32-63 0x2000 on), the three side by side along its top: rows 34-36 (the screen's first three), 16 columns each.
// Its entry (A5+288, +2A8, +2C8: 0x20 each) has its base, where its health bar is, and what it shows (+4 on: the
// health shown, the enemy it is hitting, its ring of what to show next, A5-B28 by the place); the routines that run it
// (0029C4: 002E10, the health; 002A1E, the ring) draw from the base. The rest is drawn at places from tables by the
// place: the name and "1P" (2F98), the top score's mark (2FB0), the score (0EEA), the lives (309E).
//
// There is no room for a fourth along the top: its panel is the third's, 23 rows down (rows 57-59, the screen's
// bottom right, with the enemy it is hitting under it, as each one's is), and it is run after the three's.
#include "four.h"

namespace cps2recomp {

namespace {
    using namespace wof;
    using namespace four;

    constexpr uint32_t kDown = 23 * 4; // (23 rows down, all within rows 32-63)
    constexpr uint32_t kBase4 = 0x90B11C + kDown, kName4 = 0x90B008 + kDown, kTopMark4 = 0x90B308 + kDown,
                       kScoreAt4 = 0x90B408 + kDown, kLivesAt4 = 0x90B50C + kDown;
    constexpr uint8_t kMarkPalette4 = 0x92; // (as its cursor at the select: the players' are 9E, 89, 88)

    void Based() {
        SetRam32(kPanel4, kBase4);
    }

    // --- Run each frame (0029C4: for each place, its health, 002E10, A4 the entry, A1 the record's health, D1 the
    // place; then its ring, 002A1E, A1 the record's +29, A0 the ring) and made empty (002988)
    bool PanelRunFour(M68K &c) { // 0029D2 (the first's begun)
        if (!g_four) {
            return false;
        }
        Based();
        CallKeeping(c, 0x002E10, [&] {
            c.a[4] = kPanel4;
            c.a[1] = kFourth + 0x82;
            c.d[1] = 3;
        });
        CallKeeping(c, 0x002A1E, [&] {
            c.a[4] = kPanel4;
            c.a[1] = kFourth + 0x29;
            c.a[0] = kEvents4;
            c.d[1] = 3;
        });
        return false;
    }
    bool PanelEmptyFour(M68K &c) { // 002988 (the three's made empty after it)
        if (!g_four) {
            return false;
        }
        Based();
        if (Ram8(kMaskPart) & 8) {
            CallKeeping(c, 0x002DE0, [&] {
                c.a[4] = kPanel4;
                c.d[0] = 0;
            });
            SetRam8(kPanel4 + 4, 0);
            SetRam16(kPanel4 + 6, 0);
            SetRam16(kPanel4 + 8, 0);
        }
        return false;
    }

    // --- Its name, "4P" (the place's digit, 00300A) and health bar (00301E, from 002FBC: A0 the record), its lives
    bool PanelEntryFour(M68K &c) { // 002FC2 (lea 0x288(a5),a4)
        if (!g_four || !IsFourth(c.a[0])) {
            return false;
        }
        Based();
        c.a[4] = kPanel4;
        c.pc = 0x002FCA;
        c.cycles += 18;
        return true;
    }
    bool PanelScoreFour(M68K &c) { // 002FDA (lea -0x74(a5),a3: indexed by D0 after)
        if (!g_four || !IsFourth(c.a[0])) {
            return false;
        }
        c.a[3] = kScore4 - 0x0C;
        c.pc = 0x002FDE;
        c.cycles += 8;
        return true;
    }
    bool PanelTopMarkFour(M68K &c) { // 002FE8 (movea.l $2FB0(pc,d2.w),a3)
        if (!g_four || !IsFourth(c.a[0])) {
            return false;
        }
        c.a[3] = kTopMark4;
        c.pc = 0x002FEC;
        c.cycles += 18;
        return true;
    }
    bool PanelNameFour(M68K &c) { // 002FFC (movea.l $2F98(pc,d1.w),a3)
        if (!g_four || !IsFourth(c.a[0])) {
            return false;
        }
        c.a[3] = kName4;
        c.pc = 0x003000;
        c.cycles += 18;
        return true;
    }
    bool PanelLivesFour(M68K &c) { // 00303C (adda.w 0x22(a0),a1: A5-65 by the place)
        if (!g_four || !IsFourth(c.a[0])) {
            return false;
        }
        c.a[1] = kLives4;
        c.pc = 0x003040;
        c.cycles += 12;
        return true;
    }
    // 003066 draws a place's lives (D0 the place times 4): at 309E's place for it, moved by its character's (30B2)
    bool LivesDrawFour(M68K &c) { // 003066
        if (!g_four || (c.d[0] & 0xFFFF) != 0x0C) {
            return false;
        }
        const uint32_t ch = Ram16(kFourth + 0x20);
        const auto by = static_cast<int16_t>(c.Read(0x0030B2 + 2 * ch, 1));
        c.a[2] = static_cast<uint32_t>(static_cast<int32_t>(kLivesAt4) + by);
        SetLow16(c.d[0], static_cast<uint16_t>(0xD000 | Ram8(kLives4)));
        SetLow16(c.d[3], 1);
        c.pc = 0x003046;
        c.cycles += 80;
        return true;
    }
    // 000E7E and 000E8E take a place's score (A5-74 by D0, the place times 4), 000EA4 draws it at 0EEA's place for it
    template <uint32_t kNext> bool ScoreTakenFour(M68K &c) { // 000E7E, 000E8E (lea -0x74(a5),a1)
        if (!g_four || (c.d[0] & 0xFFFF) != 0x0C) {
            return false;
        }
        c.a[1] = kScore4;
        c.pc = kNext;
        c.cycles += 16;
        return true;
    }
    bool ScoreDrawFour(M68K &c) { // 000EA4 (moveq #0,d4)
        if (!g_four || (c.d[0] & 0xFFFF) != 0x0C) {
            return false;
        }
        c.d[4] = 0;
        c.a[2] = kScoreAt4;
        c.pc = 0x000EAA;
        c.cycles += 22;
        return true;
    }

    // 013272 draws the panel of each player in the game (00301E), 00DACC the name and score of each taking part (002FBC)
    bool PanelsDrawnFour(M68K &c) { // 013272
        if (FourthIn()) {
            CallKeeping(c, 0x00301E, [&] { c.a[0] = kFourth; });
        }
        return false;
    }
    bool NamesDrawnFour(M68K &c) { // 00DACC (moveq #2,d7: the three's after it)
        if (g_four && (Ram8(kMaskPart) & 8)) {
            CallKeeping(c, 0x002FBC, [&] { c.a[0] = kFourth; });
        }
        return false;
    }

    // --- Its words (where to press Start, put in a coin, play on: its task's, 00BF4A and 00BF5C, by a number and the
    // place, 000A58's or 00096E's): the third's, 23 rows down (000D22 makes each line's place on the text screen)
    bool g_wordsDown = false; // (while the fourth's are drawn: within one call)
    template <uint32_t kWords> bool WordsFour(M68K &c) { // 00BF56, 00BF68 (add.b d0,d1)
        if (!g_four || !IsTask4(c.a[6])) {
            return false;
        }
        const uint8_t third = Ram8(kThreePlayers) != 0 ? 2 : 4;
        SetLow8(c.d[1], static_cast<uint8_t>(c.d[1] + third));
        g_wordsDown = true;
        Bsr(c, kWords);
        g_wordsDown = false;
        Return(c);
        return true;
    }
    bool WordsPlaceFour(M68K &c) { // 000D32 (rts: 000D22's place made)
        if (g_wordsDown) {
            c.d[0] += kDown;
        }
        return false;
    }

    // --- The mark over a player as it comes in (019D26: an object, its animation by the place times 4 from A56E2's
    // three, its colour by the place from 020C36's): the first's, in the fourth's colour
    bool MarkFour(M68K &c) { // 019D42 (move.l 0x0(a4,d0.w),0x12(a1))
        if (!g_four || !IsFourth(c.a[0])) {
            return false;
        }
        SetRam32(c.a[1] + 0x12, static_cast<uint32_t>(c.Read(0x0A56E2, 2)));
        c.pc = 0x019D48;
        c.cycles += 26;
        return true;
    }
    bool MarkColourFour(M68K &c) { // 020BFE (move.b $20C36(pc,d0.w),0x17(a0): A1 its player)
        if (!g_four || !IsFourth(c.a[1])) {
            return false;
        }
        SetRam8(c.a[0] + 0x17, kMarkPalette4);
        c.pc = 0x020C04;
        c.cycles += 18;
        return true;
    }
} // namespace

void RegisterFourPanel() {
    AddHook(HookAt(0x0029D2), "PanelRunFour", PanelRunFour);
    AddHook(HookAt(0x002988), "PanelEmptyFour", PanelEmptyFour);
    AddHook(HookAt(0x002FC2), "PanelEntryFour", PanelEntryFour);
    AddHook(HookAt(0x002FDA), "PanelScoreFour", PanelScoreFour);
    AddHook(HookAt(0x002FE8), "PanelTopMarkFour", PanelTopMarkFour);
    AddHook(HookAt(0x002FFC), "PanelNameFour", PanelNameFour);
    AddHook(HookAt(0x00303C), "PanelLivesFour", PanelLivesFour);
    AddHook(HookAt(0x003066), "LivesDrawFour", LivesDrawFour);
    AddHook(HookAt(0x000E7E), "ScoreTakenFour", ScoreTakenFour<0x000E84>);
    AddHook(HookAt(0x000E8E), "ScoreTakenFour", ScoreTakenFour<0x000E94>);
    AddHook(HookAt(0x000EA4), "ScoreDrawFour", ScoreDrawFour);
    AddHook(HookAt(0x013272), "PanelsDrawnFour", PanelsDrawnFour);
    AddHook(HookAt(0x00DACC), "NamesDrawnFour", NamesDrawnFour);
    AddHook(HookAt(0x00BF56), "WordsFour", WordsFour<0x000A58>);
    AddHook(HookAt(0x00BF68), "WordsFour", WordsFour<0x00096E>);
    AddHook(HookAt(0x000D32), "WordsPlaceFour", WordsPlaceFour);
    AddHook(HookAt(0x019D42), "MarkFour", MarkFour);
    AddHook(HookAt(0x020BFE), "MarkColourFour", MarkColourFour);
}

} // namespace cps2recomp

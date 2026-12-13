// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 cps2recomp contributors. Part of cps2recomp.
//
// Warriors of Fate's fourth player (four.cpp): the title's coin chutes, four along the bottom.
//
// Under the title each chute has its words (PUSH START BUTTON, INSERT COIN, or INSERT ADDITIONAL COIN: 00096E's numbers
// 0x2B-0x2D, 0x28-0x2A, 2-4, the place added; rows 0x17-0x19) and its credits (CREDIT and the count, or COIN with two
// coins to start: 0x25-0x27 or 0x2E-0x30, row 0x1B, the count after it from 007460), three columns of 16 from columns 3,
// 18 and 33. 006FC2 puts the words in the queue of what is drawn (0012AE: a word of what, 0 for 00096E's, and its
// number), a chute at a time and the third's twice; with two coins to start (A5-1C4B) 00704E does, by the credits
// alone. 0074BA draws the credits at once.
//
// With four they are four columns of 12, as the panels are along the top: each chute's words from its column 1, the
// fourth's the third's (its own chute's, kChute4) put in the queue after the third's with kFourth's mark in the word's
// high byte (00096E takes the low byte alone), and the credits drawn here, CREDIT and the count; with coins counted
// towards a credit, "CREDIT 1(1/2)", from the column's first.
#include "four.h"

namespace cps2recomp {

namespace {
    using namespace wof;
    using namespace four;

    constexpr uint32_t kText = 0x90A008, kColumn = 0x80; // (000D22: a column 0x80, a row 4)
    constexpr int kColumns = 12, kWordsRow = 0x17, kCreditsRow = 0x1B;
    constexpr uint16_t kFourthMark = 0x5A00;
    constexpr uint32_t kTwoCoins = kVars - 0x1C4B;

    uint32_t At(int column, int row) {
        return kText + static_cast<uint32_t>(column) * kColumn + static_cast<uint32_t>(row) * 4;
    }
    uint32_t ChuteOf(int place) {
        return place < 3 ? kChute + kChuteSize * static_cast<uint32_t>(place) : kChute4;
    }

    // --- The words. 00096E drawing one marked as the fourth's (until its rts); each of its lines' places (000D22, from
    // 00099C) moved to its column of 12 when it is a chute's under the title.
    bool g_fourthWords = false;
    bool WordsMarked(M68K &c) { // 00096E
        g_fourthWords = g_four && (c.d[1] & 0xFF00) == kFourthMark;
        return false;
    }
    bool WordsDone(M68K &) { // 0009D2 (rts)
        g_fourthWords = false;
        return false;
    }
    // (the queue's words for the fourth after the third's: the number for its chute, as the third's is chosen)
    void Queue(M68K &c, int number) {
        CallKeeping(c, 0x0012AE, [&] {
            c.d[0] = 0;
            c.d[1] = kFourthMark | static_cast<uint32_t>(number);
        });
    }
    bool ChuteWordsFour(M68K &c) { // 00703C (jmp $12AE.w: the third's again)
        if (!g_four) {
            return false;
        }
        const uint32_t chute = kChute4;
        Queue(c, Ram16(chute + 8) != 0 ? 0x2D : Ram16(chute + 0xA) != 0 ? 4 : 0x2A);
        return false;
    }
    bool TwoCoinsWordsFour(M68K &c) { // 0070A4 (jmp $12AE.w: the third's)
        if (!g_four) {
            return false;
        }
        const int credits = Ram16(kChute4 + 8);
        Queue(c, credits == 0 ? 0x2A : credits == 1 ? 4 : 0x2D);
        return false;
    }

    // --- The credits (0074BA): four columns' on their row, it cleared first
    void Put(M68K &c, int &column, uint16_t code) {
        if (column >= 0 && column < 4 * kColumns) {
            c.Write(At(column, kCreditsRow), 1, code);
            c.Write(At(column, kCreditsRow) + 2, 1, 1);
        }
        column++;
    }
    bool CreditsFour(M68K &c) { // 0074BA
        if (!g_four) {
            return false;
        }
        for (int column = 0; column < 4 * kColumns; column++) {
            c.Write(At(column, kCreditsRow), 2, 0xD0200000);
        }
        const char *const label = Ram8(kTwoCoins) != 0 ? "COIN" : "CREDIT";
        for (int place = 0; place < 4; place++) {
            const uint32_t chute = ChuteOf(place);
            const bool part = Ram8(chute + 4) != 1; // (coins counted towards a credit, 007460)
            int column = kColumns * place + (part ? 0 : 1);
            for (const char *p = label; *p; p++) {
                Put(c, column, static_cast<uint16_t>(0xD000 | static_cast<uint8_t>(*p)));
            }
            if (!part) {
                column++;
            }
            Put(c, column, static_cast<uint16_t>(0xD000 + Ram16(chute + 8)));
            if (part) {
                Put(c, column, 0xD028);
                Put(c, column, static_cast<uint16_t>(0xD000 + Ram16(chute + 0xA)));
                Put(c, column, 0xD02F);
                Put(c, column, static_cast<uint16_t>(0xD000 + Ram8(chute + 4)));
                Put(c, column, 0xD029);
            }
        }
        Return(c);
        return true;
    }

    // --- 006EF0 waits for a credit in any of the three chutes (their +8 summed) before the title's chutes are drawn
    // (70A8, 70DA, 6FC2), and 006F1E draws them again (74BA, 6FC2) when one's credits are not those shown (+C, kept
    // as they are drawn). The fourth's counts too, its +C as theirs.
    bool WaitCreditFour(M68K &c) { // 006EF0
        if (!g_four || Ram8(kFreePlay) != 0 || Ram32(kChute4 + 8) == 0) {
            return false;
        }
        Bsr(c, 0x0070A8);
        Bsr(c, 0x0070DA);
        Bsr(c, 0x006FC2);
        c.pc = 0x006F16;
        return true;
    }
    bool ShownFour(M68K &c) { // 006F54 (jsr $12CA.w: after the three's looked at)
        if (!g_four || Ram32(kChute4 + 8) == Ram32(kChute4 + 0xC)) {
            return false;
        }
        SetRam32(kChute4 + 0xC, Ram32(kChute4 + 8));
        CallKeeping(c, 0x0074BA);
        CallKeeping(c, 0x006FC2);
        return false;
    }
} // namespace

// A small line's place (000D32, from 00099C: D0) when it is a chute's words under the title, from its column of 16 (3,
// 18, 33) to its column of 12; false when it is not
bool TitleWordsPlace(M68K &c) {
    if (!g_four || (Ram32(c.a[7]) & 0xFFFFFF) != 0x00099C) {
        return false;
    }
    const uint32_t off = c.d[0] - kText;
    const int column = static_cast<int>(off / kColumn), row = static_cast<int>(off % kColumn) / 4;
    if (row < kWordsRow || row > kCreditsRow || (column - 3) % 15 != 0 || column < 3 || column > 33) {
        return false;
    }
    const int place = g_fourthWords ? 3 : (column - 3) / 15;
    c.d[0] = At(kColumns * place + 1, row);
    return true;
}

void RegisterFourTitle() {
    AddHook(HookAt(0x00096E), "WordsMarked", WordsMarked);
    AddHook(HookAt(0x0009D2), "WordsDone", WordsDone);
    AddHook(HookAt(0x00703C), "ChuteWordsFour", ChuteWordsFour);
    AddHook(HookAt(0x0070A4), "TwoCoinsWordsFour", TwoCoinsWordsFour);
    AddHook(HookAt(0x0074BA), "CreditsFour", CreditsFour);
    AddHook(HookAt(0x006EF0), "WaitCreditFour", WaitCreditFour);
    AddHook(HookAt(0x006F54), "ShownFour", ShownFour);
}

} // namespace cps2recomp

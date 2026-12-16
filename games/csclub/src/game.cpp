// SPDX-License-Identifier: GPL-3.0-only
// Copyright (C) 2026 Chanh Allaux
//
// Capcom Sports Club: what the game's own sources add to the port (the map of the game: csclub.h, PROGRESS.md; the
// parts: parts.h).
//
// Soccer only: Kick Stars alone, as a game of its own (title.cpp, attract.cpp, select.cpp), with a third way to play,
// two players on one team against the CPU (coop.cpp).
#include "parts.h"
#include "machine.h"
#include "state.h"

namespace cps2recomp {

namespace csclub {

bool SoccerOnly() {
    return FeatureOn("soccer_only");
}

uint16_t ProgramWord(uint32_t address) {
    const uint8_t *p = Program(address);
    return static_cast<uint16_t>((p[0] << 8) | p[1]);
}

void PutPiece(M68K &c, int x, int y, uint16_t tile, uint16_t attributes, bool budget, uint16_t bank) {
    if (budget) {
        const uint16_t left = Ram16(kObjBudget);
        if (left == 0) {
            return;
        }
        SetRam16(kObjBudget, static_cast<uint16_t>(left - 1));
    }
    // (the object list is the object memory, 700000-70FFFF: through the bus, as the game's writers do)
    const uint32_t to = c.a[4] & 0xFFFFFF;
    c.Write(to, 1, static_cast<uint16_t>((x & 0x3FF) | Ram16(kObjListBank)));
    c.Write(to + 2, 1, static_cast<uint16_t>((y & 0x3FF) | bank));
    c.Write(to + 4, 1, tile);
    c.Write(to + 6, 1, attributes);
    c.a[4] += 8;
}

void ReadTile(const uint8_t *graphics, uint32_t tile, uint8_t pixels[16][16]) {
    for (int row = 0; row < 16; row++) {
        for (int half = 0; half < 2; half++) {
            const uint8_t *at = graphics + tile * 128u + static_cast<uint32_t>(row) * 8 + static_cast<uint32_t>(half) * 4;
            for (int k = 0; k < 8; k++) {
                const int s = 7 - k;
                pixels[row][half * 8 + k] = static_cast<uint8_t>(((at[0] >> s) & 1) | (((at[1] >> s) & 1) << 1) |
                                                                 (((at[2] >> s) & 1) << 2) | (((at[3] >> s) & 1) << 3));
            }
        }
    }
}

void WriteTile(uint8_t *graphics, uint32_t tile, const uint8_t pixels[16][16]) {
    for (int row = 0; row < 16; row++) {
        for (int half = 0; half < 2; half++) {
            uint8_t *at = graphics + tile * 128u + static_cast<uint32_t>(row) * 8 + static_cast<uint32_t>(half) * 4;
            at[0] = at[1] = at[2] = at[3] = 0;
            for (int k = 0; k < 8; k++) {
                const uint8_t v = pixels[row][half * 8 + k];
                for (int bit = 0; bit < 4; bit++) {
                    at[bit] = static_cast<uint8_t>(at[bit] | (((v >> bit) & 1) << (7 - k)));
                }
            }
        }
    }
}

namespace {
    // The graphics as loaded: the port's own tiles (where the board has none)
    void MakeGraphics(uint8_t *graphics, size_t size) {
        MakeCoopLabel(graphics, size);
        MakeCountryTiles(graphics, size);
        MakePlateTiles(graphics, size);
        MakeGiants(graphics, size);
        MakeLetterTiles(graphics, size);
        MakeGoldenGoal(graphics, size);
    }

    // 03C552, an object about to be drawn: each part says what it makes of it. One not drawn leaves by the routine's
    // own way out for an object not shown (03C5A2, an rts).
    bool DrawObject(M68K &c) {
        const uint32_t obj = c.a[6] & 0xFFFFFF;
        // (golden goal's announcement)
        if (GoldenObject(c, obj) == Drawn::Hidden) {
            Return(c);
            return true;
        }
        if (!SoccerOnly()) {
            return false;
        }
        for (Drawn (*part)(M68K &, uint32_t) : {TitleObject, SelectObject, CoopObject, TeamsObject, FlagsObject}) {
            if (part(c, obj) == Drawn::Hidden) {
                Return(c);
                return true;
            }
        }
        return false;
    }

    // 03C59A, an object's pieces written: the cheats' big pictures and a marker kept below the score's line after them
    // (in front: the list's later entries are)
    bool ObjectDrawn(M68K &c) {
        GiantsObject(c, c.a[6] & 0xFFFFFF);
        MarkersObject(c, c.a[6] & 0xFFFFFF);
        return false;
    }

    // 02639E, palettes into the objects' page: a part may load them itself
    bool LoadObjectPalettes(M68K &c) {
        return TitlePalettes(c) || SelectPalettes(c);
    }

    void BeforeFrame(Machine &machine) {
        MarkersBeforeFrame();
        GoldenBeforeFrame();
        CoopBeforeFrame(machine.players);
        CheatsBeforeFrame(machine);
        TitleBeforeFrame();
        CountriesBeforeFrame();
        TeamsBeforeFrame();
        WidescreenBeforeFrame(machine);
    }

    void Frame(Machine &) {
        TitleFrame();
        SelectFrame();
        CoopFrame();
    }

    void State(Archive &ar) {
        ar.Mark(0x43534342); // CSCB
        TitleState(ar);
        SelectState(ar);
        CoopState(ar);
        TeamsState(ar);
        CheatsState(ar);
        WidescreenState(ar);
    }
} // namespace

} // namespace csclub

void RegisterGame() {
    using namespace csclub;
    Game &game = TheGame();
    game.features.push_back({"soccer_only", "Game", "Soccer only",
                             "Kick Stars alone: the title is Kick Stars' (its logo, on the green background), the attract "
                             "mode shows soccer only, Start goes straight to the mode select, which adds 2P VS CPU (two "
                             "players on one team), and 15 teams to choose (the UK, the USA, "
                             "China, Korea, Taiwan, Singapore, Australia added), STAR's too once beaten in the tournament's "
                             "bonus match. Level at the end of injury time, golden goal: "
                             "the match goes on till the next goal, which wins it. Off: all three sports, as the board has "
                             "them.",
                             kFeatureEnhanced});
    AddHook(HookAt(kDrawObject), "DrawObject", DrawObject);
    AddHook(HookAt(kObjectDrawn), "ObjectDrawn", ObjectDrawn);
    AddHook(HookAt(kLoadObjectPalettes), "LoadObjectPalettes", LoadObjectPalettes);
    RegisterTitle();
    RegisterAttract();
    RegisterSelect();
    RegisterCoop();
    RegisterCheats();
    RegisterGiants();
    RegisterGolden();
    RegisterMarkers();
    RegisterTeams();
    RegisterCountries();
    RegisterFlags();
    RegisterWidescreen();
    game.beforeFrame = BeforeFrame;
    game.frame = Frame;
    game.state = State;
    game.graphics = MakeGraphics;
}

} // namespace cps2recomp

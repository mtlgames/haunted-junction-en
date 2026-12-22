-- The warp targets of tools/debug/warp.lua. Scene numbers, steps and flags: docs/re/scenes.md.
-- After a change here run `python -X utf8 tools/debug/mktsv.py`, which writes tools/debug/scenes.tsv from this list.
-- S.name = { scene, step = what to enter, poke = bytes written before, press = pad script (stops at the goal),
--   when = jumps on the way (warp.lua), goal = {scene, step[, address of the {page, script} pair on screen]},
--   settle = frames from the goal to the final shot, flag = {address, value} when the scene number can't prove it }
local LEADS = { "haruto", "mutsuki", "kazumi" }
-- opponents in stage order, three stages each (group 0-10)
-- (rival1 and rival2 are the other two leads; easy skips treasury and yamiko, normal skips yamiko)
local FOES = { "nino", "kagamiko", "giant", "hanako", "redmantle", "bluehanten", "rival1", "rival2", "treasury", "yamiko",
  "chairman" }

local CHAR, RIVAL, STAGE, LEVEL = 0x80136940, 0x80136941, 0x801367D8, 0x801367DC
local MODE, PLAYERS, COMPUTER = 0x80136A04, 0x80136AC8, 0x801367E6
local WINS1, DEMO, CARD_STATUS, CARD_FULL = 0x80136AD4, 0x80136A24, 0x800137E8, 0x80013DDC
local CARD_WRITE, HIDDEN = 0x80013A80, 0x801367EE -- HIDDEN: a bit for each hidden opponent of versus mode

-- What picking the story mode writes (F_8003CD14), plus the lead and the stage counter
local function story(c, stage, more)
  local p = {
    [MODE] = 2, [PLAYERS] = { 1, 0 }, [0x80136988] = { 0, 0, 0, 0 }, [0x801369CC] = { 0, 0, 0, 0 },
    [0x80136AA0] = 6, [0x80136AE0] = 3, [0x80136990] = 2, [0x80136A70] = { 12, 0 },
    [CHAR] = c, [STAGE] = { stage or 0, 0 }, [LEVEL] = { 0, 0 },
  }
  for a, v in pairs(more or {}) do p[a] = v end
  return p
end
local function versus(computer) return story(0, 0, { [MODE] = computer, [PLAYERS] = { 2, 0 }, [COMPUTER] = 1 }) end
-- a MIPS function that only returns n: jr ra / addiu v0, zero, n
local function returns(n) return { 0x08, 0x00, 0xE0, 0x03, n, 0x00, 0x02, 0x24 } end
-- one that returns the byte at ANSWER: lui v0, 0x801F / lbu v0, -0x8000(v0) / jr ra / nop. Code the emulator has
-- already translated ignores new pokes, so an answer that changes during a scene has to come from data. (Not lbu in
-- jr's delay slot: the caller tests v0 at once, before a load there arrives.)
local ANSWER = 0x801E8000 -- free RAM
local ASKS = { 0x1F, 0x80, 0x02, 0x3C, 0x00, 0x80, 0x42, 0x90, 0x08, 0x00, 0xE0, 0x03, 0, 0, 0, 0 }

local S = {}
local function add(name, def) S[name] = def end

-- Boot, title, menus
add("loading", { scene = 0x1C, step = 0, poke = {}, goal = { 0x1C, 5 }, settle = 60 })
add("opening_1", { scene = 0x1D, step = 0, poke = {}, goal = { 0x1D, 6 }, settle = 500, page = 0x80079798 })
add("opening_2", { scene = 0x22, step = 0, poke = {}, goal = { 0x22, 1 }, settle = 1500, page = 0x80079928 })
add("title", { scene = 0x1E, step = 0, poke = {}, goal = { 0x1E, 3 }, settle = 120 })
add("menu_main", { scene = 0x1E, step = 0, poke = {}, press = "500:start", goal = { 0x1E, 6 }, settle = 60 })
add("menu_versus", { scene = 0x1E, step = 0, poke = {}, press = "500:start 800:down 830:down 860:circle",
  goal = { 0x1E, 0xB }, settle = 60 })
add("menu_versus_mode", { scene = 0x1E, step = 0, poke = {}, press = "500:start 800:down 830:down 860:circle 1200:down 1250:circle",
  goal = { 0x1E, 0x10 }, settle = 60 })
-- (scene 1E's title and menus start at 500 frames whatever is pressed, so these runs cannot be shorter)
-- (the options show part of their text with the letters the main menu loaded, so they are entered from there)
local OPTIONS = "500:start 800:up 860:circle"
add("option_type_a", { scene = 0x1E, step = 0, poke = {}, press = OPTIONS, goal = { 0x0C, 2 }, settle = 60 })
add("option_player2", { scene = 0x1E, step = 0, poke = {}, press = OPTIONS .. " 1300:select", goal = { 0x0C, 3 }, settle = 60 })
add("option_next", { scene = 0x1E, step = 0, poke = {}, press = OPTIONS .. " 1300:select 1600:select", goal = { 0x0C, 4 }, settle = 60 })
for k, t in ipairs({ "b", "c", "d", "e" }) do -- START changes the type
  local presses = OPTIONS
  for i = 1, k do presses = presses .. " " .. (1200 + 100 * i) .. ":start" end
  add("option_type_" .. t, { scene = 0x1E, step = 0, poke = {}, press = presses, goal = { 0x0C, 2 }, settle = 900, keep = true })
end
local HOWTO = "500:start 800:up 860:circle 1300:select 1600:select 1900:start"
add("howto_menu", { scene = 0x1E, step = 0, poke = {}, press = HOWTO, goal = { 0x1F, 1 }, settle = 120 })

-- How-to demos A-F: the first box of each; the later boxes are in the page viewer
local DEMO_PAGE = { [0] = 0x8007BE78, 0x8007C038, 0x8007C198, 0x8007C2C4, 0x8007C614, 0x8007C7D8 }
for d, step in pairs({ [0] = 0x09, 0x10F, 0xE8, 0x6C, 0x89, 0x154 }) do
  add("howto_demo_" .. ("abcdef"):sub(d + 1, d + 1), { scene = 0x21, step = 0, poke = story(0, 0, { [DEMO] = { d, 0 } }),
    goal = { 0x21, step }, settle = 400, page = DEMO_PAGE[d] })
end

-- Character and level select, the versus card
local PICK = "300-9000/60:circle"
add("select_story", { scene = 0x24, step = 0, poke = story(0, 0), goal = { 0x24, 3 }, settle = 120 })
add("select_story_level", { scene = 0x24, step = 0, poke = story(0, 0), press = PICK, goal = { 0x24, 0xB }, settle = 60 })
add("select_story_ready", { scene = 0x24, step = 0, poke = story(0, 0), press = PICK, goal = { 0x24, 0xF }, settle = 60 })
add("select_versus", { scene = 0x2F, step = 0, poke = versus(1), goal = { 0x20, 5 }, settle = 120 })
add("select_versus_level", { scene = 0x2F, step = 0, poke = versus(1), press = PICK, goal = { 0x20, 0xA }, settle = 6 })
add("select_versus_ready", { scene = 0x2F, step = 0, poke = versus(1), press = PICK, goal = { 0x20, 0xF }, settle = 30 })
add("versus_card", { scene = 0x2F, step = 0, poke = versus(1), press = PICK, goal = { 0x23, 0xA }, settle = 60 })

-- Matches: the opponent's screens, pause, results. A forced result enters the scene a real one does (04 won, 03 lost,
-- 17/18 = player 1/2 wins a versus round).
local SKIP = "600-900/60:start"
for g, foe in ipairs(FOES) do
  add("match_" .. foe, { scene = 0x1A, step = 0, poke = story(0, (g - 1) * 3), press = SKIP, goal = { 0x0E, 1 }, settle = 900,
    flag = { STAGE, (g - 1) * 3 } })
end
local IN_MATCH = 1700
add("match_beginner", { scene = 0x1E, step = 0, poke = {}, press = "500:start 800:circle", goal = { 0x0E, 1 }, settle = 900,
  flag = { MODE, 0x12 } })
for name, settle in pairs({ stage = 60, ready = 325 }) do -- "STAGE 1" sweeps past, then "READY" over the field
  add("match_" .. name, { scene = 0x1A, step = 0, poke = story(0, 0), press = SKIP, goal = { 0x0E, 1 }, settle = settle,
    flag = { STAGE, 0 } })
end
add("match_pause", { scene = 0x1A, step = 0, poke = story(1, 2), press = SKIP .. " 1850:start", goal = { 0x0E, 1 }, settle = 1100,
  keep = true, flag = { STAGE, 2 } })
add("match_clear", { scene = 0x1A, step = 0, poke = story(1, 2), press = SKIP, when = { { 0, -1, {}, 4, 0, IN_MATCH } },
  goal = { 4, 2 }, settle = 60 })
add("match_tries", { scene = 0x1A, step = 0, poke = story(1, 2), press = SKIP, when = { { 0, -1, {}, 0x11, 0, IN_MATCH } },
  goal = { 0x11, 1 }, settle = 40 }) -- "tries left"
add("match_gameover", { scene = 0x1A, step = 0, poke = story(1, 2), press = SKIP, when = { { 0, -1, {}, 3, 0, IN_MATCH } },
  goal = { 3, 1 }, settle = 120 })
local VS_MATCH = 1700
add("versus_match", { scene = 0x2F, step = 0, poke = versus(1), press = "300-1000/50:circle", goal = { 0x0E, 1 }, settle = 900,
  flag = { PLAYERS, 2 } })
add("versus_win_1", { scene = 0x2F, step = 0, poke = versus(1), press = "300-1000/50:circle", when = { { 0, -1, {}, 0x17, 0, VS_MATCH } },
  goal = { 0x17, 2 }, settle = 120 })
add("versus_win_2", { scene = 0x2F, step = 0, poke = versus(1), press = "300-1000/50:circle", when = { { 0, -1, {}, 0x18, 0, VS_MATCH } },
  goal = { 0x18, 2 }, settle = 120 })
add("versus_again", { scene = 0x2F, step = 0, poke = versus(1), press = "300-1000/50:circle",
  when = { { 0, -1, { [WINS1] = 1 }, 0x17, 0, VS_MATCH } }, goal = { 0x27, 4 }, settle = 60 })

-- Story, for each lead: the introduction, the talk before each opponent and the words after it
for c = 0, 2 do
  local who = LEADS[c + 1]
  local right = ({ [0] = "", "700:right ", "700:right 760:right " })[c]
  add("intro_" .. who, { scene = 0x24, step = 0, poke = story(0, 0), press = right .. "900-9000/60:circle",
    goal = { 0x26, 4, 0x80078CA8 + c * 8 }, settle = 300 })
  for g = 0, 10 do
    add("talk_" .. who .. "_" .. FOES[g + 1], { scene = 0x1A, step = 0, poke = story(c, g * 3),
      press = g == 3 and "300-9000/40:circle" or nil, -- Hanako calls out first and waits for the button
      goal = { 0x1A, 8, 0x80078AB8 + (g * 3 + c) * 8 }, settle = 300 })
  end
  add("talk_" .. who .. "_hanako_call", { scene = 0x1A, step = 0, poke = story(c, 9), goal = { 0x1A, 4 }, settle = 400,
    page = 0x80078D2C })
  for g = 0, 9 do -- the last win before the Chairman jumps to stage 30: rival2 on easy, treasury on normal, yamiko on hard
    local stage, level = g * 3 + 3, 0
    if g > 6 then stage, level = 30, g - 7 end
    add("won_" .. who .. "_" .. FOES[g + 1], { scene = 0x25, step = 0, poke = story(c, stage, { [LEVEL] = { level, 0 } }),
      goal = { 0x25, 6, 0x8007A46C + c * 0x50 + g * 8 }, settle = 300 })
  end
  -- Endings: all badges (0F), the photo a year later (28), the school spirits' wish (29), the epilogue (2A)
  local e = function(more) return story(c, 33, more) end
  local text = "300-20000/40:circle"
  add("ending_badges_" .. who, { scene = 0x0F, step = 0, poke = e(), goal = { 0x0F, 5, 0x8007A768 + c * 8 }, settle = 300 })
  add("ending_light_" .. who, { scene = 0x0F, step = 0, poke = e(), press = text, goal = { 0x0F, 0x15, 0x8007A7C0 + c * 8 }, settle = 120 })
  -- 28 and 29 draw their text with what 0F loaded, and the epilogue keeps the picture of 29, so enter at 0F and jump
  -- from each typing step to the next step wanted. 0F's last step (19) picks 28 (easy) or 29 (normal, hard); 29
  -- ends in the credits (normal) or the epilogue (hard).
  local function ending(level, jumps, goal, settle)
    local w = { { 0x0F, 5, {}, 0x0F, 0x19 } }
    for _, j in ipairs(jumps) do w[#w + 1] = { j[1], j[2], {}, j[1], j[3] } end
    return { scene = 0x0F, step = 0, poke = e({ [LEVEL] = { level, 0 } }), press = text, when = w, goal = goal, settle = settle or 300 }
  end
  local J1, J2, J3, J4 = { 0x29, 6, 7 }, { 0x29, 0xC, 0xD }, { 0x29, 0x13, 0x14 }, { 0x29, 0x19, 0x1A }
  add("ending_photo_" .. who, ending(0, {}, { 0x28, 5, 0x8007A8D8 + c * 8 }))
  add("ending_wish_1_" .. who, ending(1, {}, { 0x29, 6 }))
  S["ending_wish_1_" .. who].page = 0x8007A994
  add("ending_wish_2_" .. who, ending(1, { J1 }, { 0x29, 0xC }))
  S["ending_wish_2_" .. who].page = 0x8007A9C4
  add("ending_wish_3_" .. who, ending(1, { J1, J2 }, { 0x29, 0x13, 0x8007AA9C + c * 8 }))
  add("ending_wish_4_" .. who, ending(1, { J1, J2, J3 }, { 0x29, 0x19, 0x8007AB2C + c * 8 }))
  add("ending_after_1_" .. who, ending(2, { J1, J2, J3, J4 }, { 0x2A, 5, 0x8007ACE0 + c * 8 }, 450))
  add("ending_after_2_" .. who, ending(2, { J1, J2, J3, J4, { 0x2A, 5, 6 } }, { 0x2A, 0xB, 0x8007AD2C + c * 8 }, 450))
  -- the last page loads its own picture (step E fades to it), so it needs only what 0F loaded
  local last = ending(2, {}, { 0x2A, 0x14, 0x8007AE94 + c * 8 })
  last.when = { { 0x0F, 5, {}, 0x2A, 0xE } }
  add("ending_after_3_" .. who, last)
end

-- Credits: one scene for each page. Odd step k draws a page, which is fully lit in step k + 2; the end of
-- step 1 sets the draw mode for all of them, so jump from step 2.
local CREDITS = { 0x80078F2D, 0x80078F65, 0x80078F95, 0x80078FC5, 0x80078FF5, 0x80079025, 0x80079055, 0x80079085,
  0x800790B5, 0x800790E5, 0x80079115, 0x80079175, 0x800791A5, 0x800791DD, 0x80079249, 0x80079279, 0x800792B1,
  0x80079319, 0x80079355, 0x80079385, 0x800793C9, 0x8007940D, 0x80079441 }
for k, page in ipairs(CREDITS) do
  local step = 2 * k - 1
  add(string.format("credits_%02d", k), { scene = 0x1B, step = 0, poke = {}, page = page,
    when = k > 2 and { { 0x1B, 2, {}, 0x1B, step - 1 } } or nil, goal = { 0x1B, step + 2 }, settle = 40 })
end
add("credits_the_end", { scene = 0x1B, step = 0x30, poke = {}, goal = { 0x1B, 0x32 }, settle = 60 })

-- Profiles shown on the title loop: three pages for each lead, each left up for WAIT = 1360 frames
local WAIT = 0x80136A3C
local PROFILE = { haruto = { 0x8007B52C, 0x8007B540, 0x8007B550 }, mutsuki = { 0x8007B598, 0x8007B5A4, 0x8007B5B0 },
  kazumi = { 0x8007B5F8, 0x8007B608, 0x8007B614 } }
for name, sc in pairs({ haruto = 0x31, mutsuki = 0x32, kazumi = 0x2E }) do
  for k, step in ipairs({ 3, 6, 9 }) do
    add("profile_" .. name .. "_" .. k, { scene = sc, step = 0, poke = story(0, 0), goal = { sc, step }, settle = 90,
      when = k > 1 and { { sc, 3, { [WAIT] = { 1, 0 } } }, k > 2 and { sc, 6, { [WAIT] = { 1, 0 } } } or nil } or nil,
      page = PROFILE[name][k] })
  end
end

-- Memory card: save, load, and each message
local YES = "300-9000/60:circle"
add("save_ask", { scene = 0x2B, step = 0, poke = story(1, 3), goal = { 0x2B, 3 }, settle = 120 })
add("save_slots", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, goal = { 0x2B, 0xE }, settle = 90 })
add("save_sure", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, goal = { 0x2B, 0x14 }, settle = 60 })
add("save_done", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, goal = { 0x2B, 0x1A }, settle = 60 })
local SAVED = { { 0x1A, -1, {}, 0x2C, 0 } } -- a save first, then the load screen reads it
add("load_ask", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, when = SAVED, goal = { 0x2C, 4 }, settle = 60 })
add("load_slots", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, when = SAVED, goal = { 0x2C, 0xE }, settle = 90 })
add("load_sure", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, when = SAVED, goal = { 0x2C, 0x14 }, settle = 60 })
add("save_gameover", { scene = 0x30, step = 0, poke = story(1, 2), goal = { 0x30, 3 }, settle = 120 })
for r = 0, 2 do
  add("unlock_" .. r + 1, { scene = 0x33, step = 0, poke = story(1, 33, { [LEVEL] = { r, 0 } }), goal = { 0x33, 7 }, settle = 60 })
end
add("save_over", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, when = { { 0x1A, -1, {}, 0x2B, 0 } },
  goal = { 0x2B, 0x14 }, settle = 60 }) -- the second save meets the first one in the slot
add("save_failed", { scene = 0x2B, step = 0, poke = story(1, 3, { [CARD_WRITE] = returns(1) }), press = YES,
  goal = { 0x2B, 0x18 }, settle = 30 })
-- (these three stay up while the card works; without a save, versus mode does not load)
add("save_last", { scene = 0x33, step = 0, poke = story(1, 33), goal = { 0x33, 6 }, settle = 12 })
local TO_VERSUS = { { 0x1A, -1, versus(1), 0x2F, 0 } }
add("versus_loading", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, when = TO_VERSUS, goal = { 0x2F, 2 }, settle = 12 })
add("versus_loaded", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES, when = TO_VERSUS, goal = { 0x2F, 3 }, settle = 4,
  flag = { PLAYERS, 2 } })
add("select_versus_hidden", { scene = 0x2B, step = 0, poke = story(1, 3), press = YES .. " 2600-3400/100:right", goal = { 0x20, 5 },
  when = { TO_VERSUS[1], { 0x2F, 3, { [HIDDEN] = 7 } } }, settle = 120 })
local function card(...) return { scene = 0x2B, step = 0, poke = story(1, 3, ...), press = YES, goal = { 0x2D, 3 }, settle = 60 } end
add("card_missing", card({ [CARD_STATUS] = returns(1) }))
add("card_unformatted", card({ [CARD_STATUS] = returns(3) }))
add("card_full", card({ [CARD_STATUS] = returns(0), [CARD_FULL] = returns(1) }))
-- YES to "format it?" formats (step 5), asks the card again in step 6, which draws the result and goes back to step 0;
-- the result stays up for only 20 to 40 frames, and a failure comes after five tries: r = {answer, frames until then}
for name, r in pairs({ failed = { 3, 372 }, done = { 0, 90 } }) do
  local d = card({ [CARD_STATUS] = ASKS, [ANSWER] = 3 })
  d.when, d.goal, d.settle = { { 0x2D, 5, { [ANSWER] = r[1] } }, { 0x2D, 6 } }, { 0x2D, 0 }, r[2]
  add("card_format_" .. name, d)
end
add("card_formatting", { scene = 0x2B, step = 0, poke = story(1, 3, { [CARD_STATUS] = returns(3) }), press = YES,
  goal = { 0x2D, 6 }, settle = 5 })

if PAGES then S.viewer = { scene = 0x25, step = 0, poke = story(0, 1) } end -- tools/debug/viewer.py

if EXPLORE then -- tools/debug/explore.py: EXPLORE={scene, step, lead, stage}
  S.explore = { scene = EXPLORE[1], step = EXPLORE[2], poke = story(EXPLORE[3] or 0, EXPLORE[4] or 0, XPOKE), when = XWHEN }
end
return S

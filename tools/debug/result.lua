-- Playtester's cheat: end a running match at once. L2 = player 1 wins, R2 = player 1 loses.
--   play.py SESSION --rom build/haunted_en.cue --bios tools/bios/scph5500.bin --script tools/debug/result.lua
-- Enters the scene a real result does, as warp.lua's match_clear and match_gameover do, and only from scene 00, the running
-- match, so nothing else of the game is touched: story 04 (STAGE CLEAR) / 03 (GAME OVER), two players 17 / 18. In 2P mode
-- both buttons end the round as player 1's win (docs/re/scenes.md): to see player 1 lose there, lose.
-- Works from the third second of a match; before that the field is still being set up.
-- The match clock (task 3) is stopped first, as a real win does (F_800185E0 clears all tasks): STAGE CLEAR counts the same
-- clock down for the time bonus and ends only at exactly 0, so with both running it could pass 0 and never end.
local mem = PCSX.getMemPtr
local function peek16(a) return mem()[a % 0x200000] + 256 * mem()[(a + 1) % 0x200000] end
local function poke16(a, v)
  mem()[a % 0x200000] = v % 256
  mem()[(a + 1) % 0x200000] = math.floor(v / 256)
end
local SCENE, STEP, HELD, PLAYERS = 0x80136B34, 0x80136A44, 0x80136A98, 0x80136AC8
local TASKS, CLOCK = 0x801C1404, 3 -- the 32 tasks of list 0, FFFF = free (F_80021368 adds, F_8002143C removes)
local L2, R2 = 1, 2 -- libetc's PadRead bits

L.on_frame(function(n)
  if peek16(SCENE) ~= 0 then return end
  local held = peek16(HELD)
  local win, lose = held % 2 == L2, math.floor(held / 2) % 2 == R2 / 2
  if win == lose then return end
  for i = 0, 31 do
    if peek16(TASKS + 2 * i) == CLOCK then poke16(TASKS + 2 * i, 0xFFFF) end
  end
  local versus = peek16(PLAYERS) == 2
  local to = win and (versus and 0x17 or 4) or (versus and 0x18 or 3)
  poke16(SCENE, to)
  poke16(STEP, 0)
  L.log(string.format("RESULT %s -> scene %02X frame %d", win and "win" or "lose", to, n))
end)

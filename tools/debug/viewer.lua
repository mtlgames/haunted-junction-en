-- String viewer, driven by tools/debug/viewer.py. Loaded after warp.lua; reads one of two job files:
-- PAGES=<file>, SCENE='viewer': lines "page script-hex". Shows each message page in the box of scene 25 (the words after
--   a win): puts {page, script} in that scene's table and runs its step 5 (draw the page, start typing) again for each.
--   The scripts pause at the end of each box (F8 F7); the shot page_<address>_<box>.png is taken there.
-- SCREENS=<file>, SCENE='howto_menu': lines "id,x,y,slot id,x,y,slot ..": one screen of menu words each, drawn by the
--   how-to menu (scene 1F, step 0) from its own spawn list. Shots words_<n>.png; the last screen has no words.
local mem = PCSX.getMemPtr
local function peek(a) return mem()[a % 0x200000] end
local function poke(a, v) mem()[a % 0x200000] = v end
local function peek16(a) return peek(a) + 256 * peek(a + 1) end
local function poke16(a, v) v = v % 65536; poke(a, v % 256); poke(a + 1, math.floor(v / 256)) end
local function peek32(a) return peek16(a) + 65536 * peek16(a + 2) end
local function poke32(a, v) poke16(a, v % 65536); poke16(a + 2, math.floor(v / 65536)) end

local TASK_SCENE, TASK_STEP, TYPING, TIMER = 0x80136B34, 0x80136A44, 0x80136A10, 0x80136994

local function lines_of(path)
  local out = {}
  for ln in io.lines(path) do if ln ~= "" then out[#out + 1] = ln end end
  return out
end

if PAGES then
  local ENTRY = 0x8007A46C  -- {page, script} of the words after a win: lead 0, opponent 0
  local SCRIPT = 0x801E9000 -- free RAM
  local jobs, k, stops, box = lines_of(PAGES), 0, {}, 0
  local function load_next()
    k = k + 1
    local page, hex = jobs[k]:match("(%x+) (%x+)")
    local at = SCRIPT
    stops, box = {}, 1
    for b in hex:gmatch("%x%x") do
      local v = tonumber(b, 16)
      if v == 0xF7 then stops[#stops + 1] = at end
      poke(at, v)
      at = at + 1
    end
    poke32(ENTRY, tonumber(page, 16))
    poke32(ENTRY + 4, SCRIPT)
  end
  L.on_frame(function(n)
    if peek16(TASK_SCENE) ~= 0x25 then return end
    if k == 0 then load_next() end
    local step = peek16(TASK_STEP)
    if step == 6 and stops[box] and peek32(TYPING) == stops[box] and peek16(TIMER) <= 26 then
      L.shot(string.format("page_%s_%d.png", jobs[k]:match("%x+"), box))
      poke16(TIMER, 1)
      box = box + 1
    elseif step == 7 then
      L.log(string.format("PAGE %s boxes %d of %d frame %d", jobs[k]:match("%x+"), box - 1, #stops, n))
      if k == #jobs then L.stop() else load_next(); poke16(TASK_STEP, 5) end
    end
  end)
end

if SCREENS then
  local LIST = 0x8007659C -- the how-to menu's spawn list: record 0 is the cursor, 28 records fit
  local screens, k, since = lines_of(SCREENS), 0, nil
  screens[#screens + 1] = "" -- nothing but the background, to compare with
  L.on_frame(function(n)
    if peek16(TASK_SCENE) ~= 0x1F or peek16(TASK_STEP) ~= 1 then since = nil; return end
    since = since or n
    if n < since + 90 then return end
    if k > 0 then
      L.shot(string.format("words_%02d.png", k))
      L.log(string.format("WORDS screen %d frame %d", k, n))
      if k == #screens then L.stop(); return end
    end
    k, since = k + 1, nil
    local at = LIST + 12
    for id, x, y, slot in screens[k]:gmatch("(%d+),(%d+),(%d+),(%d+)") do
      for i, v in ipairs({ tonumber(id) + 0x8000, tonumber(x), tonumber(y), tonumber(slot), 1, 0 }) do
        poke16(at + 2 * (i - 1), v)
      end
      at = at + 12
    end
    poke16(at, 0xFFFF)
    poke16(TASK_STEP, 0)
  end)
end

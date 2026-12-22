-- Debug warp: from a cold boot, enter any scene of the game at any step, with the character and stage it needs.
--   emu.py DISC --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='name'" --frames 12000 --sheet
--   names: tools/debug/scenes.tsv (defined in scenes.lua). The run ends by itself shortly after the scene's goal;
--   STAY=1 keeps it running to --frames. PRESS="600:start 700:circle 800-2000/60:circle": pad script instead of the
--   scene's own, in frames after the warp.
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL, a RAM byte; SCENE_OK needs that byte and the scene's goal.
-- How: every scene change goes through scene 0B, the fade, which pops {scene, step} off task 0's stack
-- (F_800142AC pushes, F_80014334 pops). While the boot's fade into the opening crawl (scene 1D) runs, its stack entry
-- is replaced, so the game itself enters the wanted scene with the screen faded out and everything set up.
local mem = PCSX.getMemPtr
local function peek(a) return mem()[a % 0x200000] end
local function poke(a, v) mem()[a % 0x200000] = v end
local function peek16(a) return peek(a) + 256 * peek(a + 1) end
local function poke16(a, v) poke(a, v % 256); poke(a + 1, math.floor(v / 256) % 256) end
local function peek32(a) return peek16(a) + 65536 * peek16(a + 2) end

local TASK_SCENE, TASK_STEP = 0x80136B34, 0x80136A44
local STACK_TOP, STACK_SCENE, STACK_STEP = 0x801367B8, 0x8014B810, 0x801CBF40
local TYPING = 0x80136A10 -- where the typing script of the text on screen is read
local FADE, OPENING = 0x0B, 0x1D

local scenes = dofile(ROOT .. "tools/debug/scenes.lua")
if LIST then -- tools/debug/mktsv.py: write the scene list and stop
  local names, f = {}, assert(io.open(LIST, "w"))
  for name in pairs(scenes) do names[#names + 1] = name end
  table.sort(names)
  for _, name in ipairs(names) do
    local d = scenes[name]
    local flag = d.flag or { TASK_SCENE, d.goal[1] }
    -- the page the shot must show, for textproof.py: its address, or the address of its {page, script} pair
    local page = d.page and string.format("\t# page %08X", d.page) or
      d.goal[3] and string.format("\t# pair %08X", d.goal[3]) or ""
    f:write(string.format("%s\t0x%08X=0x%02X%s\n", name, flag[1], flag[2], page))
  end
  f:close()
end

local def
if SCENE and SCENE ~= "" then
  def = scenes[SCENE]
  if not def then error("warp.lua: no scene " .. tostring(SCENE)) end
end

local BUTTON = PCSX.CONSTS.PAD.BUTTON
local presses = {}
local pad_script = PRESS or (def and def.press) or ""
for t, b in pad_script:gmatch("(%d+):(%w+)") do presses[#presses + 1] = { tonumber(t), b:upper() } end
-- "from-to/every:button" repeats a press (the typing script's FC waits for circle at every box)
for a, z, e, b in pad_script:gmatch("(%d+)%-(%d+)/(%d+):(%w+)") do
  for t = tonumber(a), tonumber(z), tonumber(e) do presses[#presses + 1] = { t, b:upper() } end
end
-- when = { {scene, step or -1, {poke}, goto scene, goto step, not before frame}, .. }: one by one, each fires once
-- task 0 is at scene:step
local when, stage = (def and def.when) or {}, 1

local function write(tbl)
  for a, v in pairs(tbl or {}) do
    if type(v) == "table" then
      for i, b in ipairs(v) do poke(a + i - 1, b) end
    else
      poke(a, v)
    end
  end
end

-- goal = {scene, step, pair}: pair is the address of a {page, typing script} entry, whose script must be the one read
local function at_goal(goal)
  if peek16(TASK_SCENE) ~= goal[1] or peek16(TASK_STEP) ~= goal[2] then return false end
  if not goal[3] then return true end
  local script, now = peek32(goal[3] + 4), peek32(TYPING)
  return now >= script and now < script + 80
end

local warped, start, reached, last = def == nil, 0, nil, nil
local pad = PCSX.SIO0.slots[1].pads[1] -- the emulator has no pad in port 2: let the computer play (0x801367E6)
local function press(n)
  for _, p in ipairs(presses) do
    if n == start + p[1] + 5 then pad.clearOverride(BUTTON[p[2]]) end
    if n == start + p[1] and (def.keep or not reached) then pad.setOverride(BUTTON[p[2]]) end
  end
end

L.on_frame(function(n)
  if not warped and peek16(TASK_SCENE) == FADE then
    local top = peek16(STACK_TOP) - 1
    if top == 0 and peek16(STACK_SCENE) == OPENING then
      write(def.poke)
      poke16(STACK_SCENE, def.scene)
      poke16(STACK_STEP, def.step or 0)
      warped, start = true, n
      L.log("WARP " .. SCENE .. " frame " .. n)
    end
  end
  if warped and def then
    local w = when[stage]
    if w and n > start + (w[6] or 0) and peek16(TASK_SCENE) == w[1] and (w[2] < 0 or peek16(TASK_STEP) == w[2]) then
      write(w[3])
      if w[4] then poke16(TASK_SCENE, w[4]); poke16(TASK_STEP, w[5] or 0) end
      L.log(string.format("WHEN %d frame %d", stage, n))
      stage = stage + 1
    end
    if def.goal and not reached and stage > #when and at_goal(def.goal) then
      reached = n
      L.log("GOAL " .. SCENE .. " frame " .. n)
    end
    press(n)
    if reached and not STAY and n == reached + (def.settle or 300) then L.stop() end
  end
  if SCENE_FLAG then
    local ok = warped and (not def or not def.goal or reached ~= nil) and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)

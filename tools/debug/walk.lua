-- Read a scene's text to the end, driven by tools/debug/walk.py. Loaded after warp.lua with STAY=1: the game types its
-- own scripts; each time one stops at the end of a box (F7, FC, FD or FF, docs/re/scenes.md) a shot box_<address>.png is
-- taken, and circle is pressed where the script waits for it. Ends IDLE frames after the last new box.
local mem = PCSX.getMemPtr
local function peek(a) return mem()[a % 0x200000] end
local function peek32(a) return peek(a) + 256 * (peek(a + 1) + 256 * (peek(a + 2) + 256 * peek(a + 3))) end

local TYPING = 0x80136A10
local ENDS = { [0xF7] = true, [0xFC] = true, [0xFD] = true, [0xFF] = true }
local CIRCLE = PCSX.CONSTS.PAD.BUTTON.CIRCLE
local pad = PCSX.SIO0.slots[1].pads[1]
local at, since, last, press, done = 0, 0, nil, nil, {}

if EVERY then -- the opening scrolls: a shot every EVERY frames
  L.on_frame(function(n) if n > (FROM or 1600) and n % EVERY == 0 then L.shot(string.format("box_%06d.png", n)) end end)
  return
end

L.on_frame(function(n)
  if press and n == press then pad.setOverride(CIRCLE) end
  if press and n == press + 4 then pad.clearOverride(CIRCLE); press = nil end
  if last and n > last + (IDLE or 700) then L.stop(); return end
  local now = peek32(TYPING)
  if now ~= at then at, since = now, n end
  if at < 0x80060000 or at >= 0x80110000 or not ENDS[peek(at)] then return end
  -- FD = the box is full, the voice still talks. After FF the scene may take the box away at once: don't wait there.
  if n < since + (peek(at) == 0xFF and 0 or 4) then return end
  if not done[at] then
    done[at], last = true, n
    L.shot(string.format("box_%08X.png", at))
    L.log(string.format("BOX %08X frame %d", at, n))
  end
  if peek(at) == 0xFC and not press and (n - since) % 40 == 6 then press = n + 1 end
end)

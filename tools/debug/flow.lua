-- Shots for the player's routes (tools/tour.py, tools/routes/flow_*.txt): f<frame>.png 24 frames after every change of
-- scene or step and every 60 frames in between; while a match runs only every 900, because the balls never stand still.
-- log.txt: "SCENE <scene> <step> frame <n>" at every change of scene. Scenes: docs/re/scenes.md.
local mem = PCSX.getMemPtr
local function peek16(a) return mem()[a % 0x200000] + 256 * mem()[(a + 1) % 0x200000] end
local SCENE, STEP = 0x80136B34, 0x80136A44
local MATCH, FADE = { [0x00] = true, [0x01] = true, [0x02] = true, [0x05] = true, [0x06] = true, [0x07] = true,
  [0x08] = true, [0x09] = true, [0x0A] = true, [0x13] = true, [0x19] = true, [0x34] = true }, 0x0B
local was, scene, due, last = nil, nil, nil, 0

local function shoot(n)
  L.shot(string.format("f%06d.png", n))
  last, due = n, nil
end

L.on_frame(function(n)
  local s, t = peek16(SCENE), peek16(STEP)
  if s ~= scene then
    L.log(string.format("SCENE %02X %02X frame %d", s, t, n))
    scene = s
  end
  local now = s * 65536 + t
  if now ~= was then
    was = now
    if s ~= FADE and not MATCH[s] and not due then due = n + 24 end
  end
  if due and n >= due or n - last >= (MATCH[s] and 900 or 60) then shoot(n) end
end)

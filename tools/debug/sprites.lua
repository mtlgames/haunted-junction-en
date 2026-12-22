-- Put sprites into the running game, to see redrawn graphics that only an event in a match shows (docs/re/graphics.md).
-- Appended after emu.py's driver, on a savestate of the same build:
--   emu.py CUE --state-in work/states/haunted_en/match_nino.sstate --script tools/debug/sprites.lua
--          --var "SPRITES={{0x375,0,0,0,0x110D}}"      {id, x, y, z, flags}; flags pick how it moves
--          --var "LIST=0x8007A168"                     or the address of a list in the EXE (ends with id -1)
--          --var "AT=10"                               frame to do it at (default 5)
-- It does what F_80032840 + F_8002B878 do: the first free of the 256 sprite slots, from the top.
local mem = PCSX.getMemPtr
local function r8(a) return mem()[a % 0x200000] end
local function r16(a) return r8(a) + r8(a + 1) * 256 end
local function r32(a) return r16(a) + r16(a + 2) * 65536 end
local function s16(v) return v >= 0x8000 and v - 0x10000 or v end
local function w8(a, v) mem()[a % 0x200000] = v % 256 end
local function w16(a, v) w8(a, v); w8(a + 1, math.floor(v / 256)) end
local function w32(a, v) w16(a, v % 65536); w16(a + 2, math.floor(v / 65536)) end

local function spawn(id, x, y, z, flags)
  local words, pool = r32(0x801367B4), r32(0x801367B0)
  for slot = 255, 0, -1 do
    if r32(words + 4 * slot) == 0 then
      w32(words + 4 * slot, (flags % 0x10000) * 65536 + 0x8000 + z % 0x8000)
      w16(0x801414A8 + 2 * slot, x % 0x10000)
      w16(0x801416A8 + 2 * slot, y % 0x10000)
      for _, a in ipairs({ 0x80140928, 0x80140B28, 0x8015BAC0, 0x8015BCC0, 0x801C1494 }) do w16(a + 2 * slot, 0) end
      local p, d = pool + 16 * slot, r32(0x800737DC + 8 * id)
      local t = 0x80075B54 + 12 * r16(0x800737E0 + 8 * id)
      local frames = r32(d + 8)
      w32(p + 8, d)
      w16(p + 6, r16(d + 4))
      w8(p + 3, r8(t + 5)); w8(p + 4, r8(t + 6)); w8(p + 5, 2); w8(p + 2, 0)
      w16(p, math.max(1, math.floor((s16(r16(frames)) + 1) / 2)) % 0x10000)
      w32(p + 12, r32(frames + 4))
      L.log(string.format("sprite %d in slot %d at %d,%d flags %04x", id, slot, x, y, flags % 0x10000))
      return
    end
  end
  L.log("no free slot for sprite " .. id)
end

L.on_frame(function(n)
  if n ~= (AT or 5) then return end
  for _, s in ipairs(SPRITES or {}) do spawn(s[1], s[2], s[3], s[4], s[5]) end
  local a = LIST
  while a and s16(r16(a)) ~= -1 do
    if s16(r16(a)) >= 0 then
      spawn(r16(a), s16(r16(a + 2)), s16(r16(a + 4)), r16(a + 8), r16(a + 10))
    end
    a = a + 12  -- {id, x, y, slot, z, flags}; the slot is not used here
  end
end)

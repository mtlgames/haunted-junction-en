-- Log every change of the two tasks' scene:step, and of any extra bytes in WATCH ("80136940 80136941"), as "TRACE ..." lines.
--   emu.py DISC --out D --script tools/lua/trace.lua --route tools/routes/boot.txt [--var "WATCH='80136940'"]
local function u16(a)
  local m = PCSX.getMemPtr()
  return m[a % 0x200000] + 256 * m[a % 0x200000 + 1]
end
local extra = {}
for a in (WATCH or ""):gmatch("%x+") do extra[#extra + 1] = tonumber(a, 16) end
local last
L.on_frame(function(n)
  local t = string.format("t0 %02x:%x t1 %02x:%x", u16(0x80136B34), u16(0x80136A44), u16(0x80136B36), u16(0x80136A46))
  for _, a in ipairs(extra) do t = t .. string.format(" %x=%02x", a % 0x1000000, PCSX.getMemPtr()[a % 0x200000]) end
  if t ~= last then L.log("TRACE f" .. n .. " " .. t); last = t end
end)

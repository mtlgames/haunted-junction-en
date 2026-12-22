-- Dump RAM (2 MB) and VRAM after DUMPAT frames: emu.py ... --script tools/lua/dumpram.lua --var DUMPAT=2 --frames 4
-- Writes DIR/ram.bin and DIR/ram.vram.bin (1024x512, 16 bpp).
local done = false
L.on_frame(function(n)
  if n >= (DUMPAT or 2) and not done then
    done = true
    L.dump_ram("ram.bin")
    L.dump_ppu("ram")
    L.log("dumped at " .. n)
  end
end)

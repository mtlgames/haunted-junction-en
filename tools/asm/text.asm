; English dialogue drawing. Assembled by tools/exe.py with EXE, TEXT_CODE, TEXT_END and DEMO_PAUSE defined.
;
; The game expands each 16x15 one-bit cell of a line to 4bpp with F_8003A110: 0 = clear, 1 = white. This version also
; writes 2 on every clear pixel that touches a white one, across cell borders, and tools/exe.py makes colour 2 dark:
; the text gets an outline and stays readable over portraits.
.psx
.open EXE, 0x8000F800

.org 0x8003A064                 ; in F_80039F0C, the loop over a line's 16 cells
  jal expand_cell

.org 0x800239FC                 ; typing script F8: how long a finished box of the how-to demos stays (was 30 frames)
  ori v0, zero, DEMO_PAUSE

.org 0x800360D8                 ; F_800360B4, the loop over a screen's texture list: a0 = the list's byte
  jal load_texture

.org 0x80032AC0                 ; F_80032A7C, options: draw what each button does (a0 = the list, 5 sprites a label)
  jal draw_labels
.org 0x80032B70                 ; it cleared the last two sprites of each label after the shorter list 80076F80
.fill 8 * 4, 0                  ; nops

.org TEXT_CODE
; Clear all sprites of the labels first (slots 19-38), because blank cells of a phrase leave the old sprite standing.
draw_labels:
  li    v0, 0x801367B4
  lw    v0, 0(v0)
  li    v1, 20
@@clear:
  sw    zero, 0x4C(v0)          ; 19 * 4
  addiu v1, v1, -1
  bnez  v1, @@clear
  addiu v0, v0, 4
  j     0x80032710
  nop

; Texture 190 (the table has 189) = the third letter sheet. Its file is found through the name of record SHEET3, whose
; placement the stage backgrounds use, so it is loaded into the place of the first sheet, record 68.
load_texture:
  li    v0, 190
  bne   a0, v0, @@plain
  nop
  li    a0, 0x80000044 | SHEET3 << 16
@@plain:
  j     0x8002B554
  nop

; a0 = the cell (30 bytes; the cells left and right of it are 30 bytes away), a1 = its 8 bytes x 16 rows in a
; 128-byte wide picture. t1 t2 t3 = the rows above, here, below: bit 17 the pixel left of the cell, 16-1 the cell, 0 the
; pixel right of it.
expand_cell:
  li    t8, -1                  ; row being drawn; -1 only loads row 0
  move  t1, zero
  move  t2, zero
@@row:
  slti  v0, t8, 14
  beqz  v0, @@loaded            ; no row 15 in the file
  move  t3, zero
  lbu   v0, 0(a0)
  lbu   v1, 1(a0)
  lbu   a2, -29(a0)
  lbu   a3, 30(a0)
  sll   v0, v0, 9
  sll   v1, v1, 1
  andi  a2, a2, 1
  sll   a2, a2, 17
  srl   a3, a3, 7
  or    t3, v0, v1
  or    t3, t3, a2
  or    t3, t3, a3
  addiu a0, a0, 2
@@loaded:
  bltz  t8, @@next
  or    t4, t1, t2
  or    t4, t4, t3
  sll   t5, t4, 1
  srl   t6, t4, 1
  or    t4, t4, t5
  or    t4, t4, t6              ; white pixels and everything that touches them
  sll   t5, t2, 15              ; the cell's first pixel to bit 31
  sll   t4, t4, 15
  li    t7, 8
@@byte:
  srl   v0, t5, 31
  srl   v1, t4, 31
  subu  v1, v1, v0
  sll   v1, v1, 1
  or    v0, v0, v1              ; left pixel: 1 white, 2 outline
  sll   t5, t5, 1
  sll   t4, t4, 1
  srl   a2, t5, 31
  srl   a3, t4, 31
  subu  a3, a3, a2
  sll   a3, a3, 1
  or    a2, a2, a3
  sll   a2, a2, 4
  or    v0, v0, a2
  sb    v0, 0(a1)
  sll   t5, t5, 1
  sll   t4, t4, 1
  addiu t7, t7, -1
  bnez  t7, @@byte
  addiu a1, a1, 1
  addiu a1, a1, 0x78
@@next:
  move  t1, t2
  move  t2, t3
  addiu t8, t8, 1
  slti  v0, t8, 16
  bnez  v0, @@row
  nop
  jr    ra
  nop
.if org() > TEXT_END
  .error "the text code is too long for its space"
.endif

.close

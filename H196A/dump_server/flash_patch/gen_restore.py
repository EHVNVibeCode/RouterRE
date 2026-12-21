p = r"Z:\VMShare\Router\H196A\dump_server\make_mtd4_patch.py"
s = open(p, encoding="utf-8").read()
s = s.replace("OLD_SIZE = 0x00200000", "OLD_SIZE = 0x04000000")
s = s.replace("NEW_SIZE = 0x04000000", "NEW_SIZE = 0x00200000")
s = s.replace("OLD_OFFSET = 0x00300000", "OLD_OFFSET = 0x04800000")
s = s.replace("NEW_OFFSET = 0x04800000", "NEW_OFFSET = 0x00300000")
s = s.replace("open('mtd4_patch.elf', 'wb')", "open('mtd4_restore.elf', 'wb')")
s = s.replace("print('wrote mtd4_patch.elf')", "print('wrote mtd4_restore.elf')")
out = r"Z:\VMShare\Router\H196A\dump_server\make_mtd4_restore.py"
open(out, "w", encoding="utf-8").write(s)
print("created", out)

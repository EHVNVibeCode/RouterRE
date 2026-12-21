/*
 * mtdadd.ko - runtime MTD partition creator for Viettel vG-421WD
 * MIPS big-endian, kernel 3.18.21, no kernel headers required.
 *
 * Exposes unused NAND region as a new MTD partition at runtime.
 * Nothing is written to boot-critical flash; a reboot removes it.
 *
 * Kernel symbols (/proc/kallsyms on device):
 *   get_mtd_device_nm  0x802e658c
 *   put_mtd_device     0x802e6378
 *   mtd_add_partition  0x802ea678
 *   mtd_del_partition  0x802e98b0
 *
 * struct module layout for this config: size 320, .init @0xC0, name @0x0C.
 * master mtd_info* is at offset 0x1D0 of the "reservearea" mtd_part.
 */

typedef unsigned int       u32;
typedef unsigned long long u64;
typedef long long          s64;

#define A_GET_MTD_NM 0x802e658cU
#define A_PUT_MTD    0x802e6378U
#define A_ADD_PART   0x802ea678U
#define A_DEL_PART   0x802e98b0U

/* Tunables (change per build): */
#define MOD_NAME_LAST '9'
#define PART_NAME     "storage"
#define PART_OFFSET   0x06EC0000LL
#define PART_LENGTH   0x06800000LL

typedef void  *(*fn_get_t)(const char *);
typedef void   (*fn_put_t)(void *);
typedef int    (*fn_add_t)(void *, const char *, long long, long long);
typedef int    (*fn_del_t)(void *, int);

static int mtd_add_init(void);

struct module_shim {
	unsigned char before[0xC0];
	int (*init)(void);
	unsigned char after[320 - 0xC0 - 4];
};

struct module_shim __this_module
	__attribute__((used, section(".gnu.linkonce.this_module"))) = {
	.before = {
		[0x0C] = 'm', [0x0D] = 't', [0x0E] = 'd',
		[0x0F] = 'a', [0x10] = 'd', [0x11] = 'd',
		[0x12] = MOD_NAME_LAST, [0x13] = 0,
	},
	.init = mtd_add_init,
	.after = {0},
};

static const char vermagic_str[]
	__attribute__((used, section(".modinfo"))) =
	"vermagic=3.18.21 SMP mod_unload MIPS32_R2 32BIT ";
static const char license_str[]
	__attribute__((used, section(".modinfo"))) =
	"license=GPL";

static void *find_master(void *part)
{
	unsigned char *base = (unsigned char *)part;
	void *p = *(void **)(base + 0x1D0);
	u32 pv = (u32)p;
	u64 sz;
	u32 er;

	if (pv < 0x80000000U || pv >= 0x90000000U || (pv & 3))
		return (void *)0;
	sz = *(u64 *)((unsigned char *)p + 8);   /* mtd_info.size */
	er = *(u32 *)((unsigned char *)p + 16);  /* mtd_info.erasesize */
	if (sz == 0x0E000000ULL && er == 0x20000U)
		return p;
	return (void *)0;
}

static int mtd_add_init(void)
{
	fn_get_t get = (fn_get_t)A_GET_MTD_NM;
	fn_put_t put = (fn_put_t)A_PUT_MTD;
	fn_add_t add = (fn_add_t)A_ADD_PART;
	fn_del_t del = (fn_del_t)A_DEL_PART;
	void *m, *master;
	int i, ret;

	m = get("reservearea");
	if (!m)
		return -100;
	master = find_master(m);
	if (!master) {
		put(m);
		return -101;
	}
	/* remove any partitions created by earlier test loads */
	for (i = 13; i <= 30; i++)
		del(master, i);

	ret = add(master, PART_NAME, PART_OFFSET, PART_LENGTH);
	put(m);
	return ret;
}

int init_module(void)
{
	return mtd_add_init();
}

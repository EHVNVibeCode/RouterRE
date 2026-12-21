/* mtddel.ko - unload helper: delete runtime MTD partitions by index */
typedef unsigned int  u32;
typedef unsigned long long u64;

#define A_GET_MTD_NM 0x802e658cU
#define A_PUT_MTD    0x802e6378U
#define A_DEL_PART   0x802e98b0U

typedef void *(*fn_get_t)(const char *);
typedef void  (*fn_put_t)(void *);
typedef int   (*fn_del_t)(void *, int);

static int mtd_del_init(void);

struct module_shim {
	unsigned char before[0xC0];
	int (*init)(void);
	unsigned char after[320 - 0xC0 - 4];
};

struct module_shim __this_module
	__attribute__((used, section(".gnu.linkonce.this_module"))) = {
	.before = {
		[0x0C]='m',[0x0D]='t',[0x0E]='d',[0x0F]='d',
		[0x10]='e',[0x11]='l',[0x12]=0,
	},
	.init = mtd_del_init,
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
	sz = *(u64 *)((unsigned char *)p + 8);
	er = *(u32 *)((unsigned char *)p + 16);
	if (sz == 0x0E000000ULL && er == 0x20000U)
		return p;
	return (void *)0;
}

static int mtd_del_init(void)
{
	fn_get_t get = (fn_get_t)A_GET_MTD_NM;
	fn_put_t put = (fn_put_t)A_PUT_MTD;
	fn_del_t del = (fn_del_t)A_DEL_PART;
	void *m, *master;
	int i, last = 0;

	m = get("reservearea");
	if (!m)
		return -100;
	master = find_master(m);
	if (!master) {
		put(m);
		return -101;
	}
	for (i = 13; i <= 30; i++) {
		if (del(master, i) == 0)
			last = i;
	}
	put(m);
	return last ? 0 : -102;
}

int init_module(void) { return mtd_del_init(); }

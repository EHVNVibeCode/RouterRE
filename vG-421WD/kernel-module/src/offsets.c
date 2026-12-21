#include <linux/module.h>
#include <stddef.h>

/* sizes encoded as global object sizes so we can read them from ELF symtab */
char sym_size_module[sizeof(struct module)];
char sym_off_state[offsetof(struct module, state)];
char sym_off_list[offsetof(struct module, list)];
char sym_off_name[offsetof(struct module, name)];
char sym_off_init[offsetof(struct module, init)];

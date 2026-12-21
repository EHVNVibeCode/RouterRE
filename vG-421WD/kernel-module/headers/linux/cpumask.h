#ifndef __LINUX_CPUMASK_H
#define __LINUX_CPUMASK_H
typedef struct cpumask { unsigned long bits[1]; } cpumask_t;
typedef cpumask_t cpumask_var_t[1];
#endif

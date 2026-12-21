/* hello.c - minimal smoke test for the HV3601P toolchain.
 * Exercises: stdio, dynamic-ish string handling, double math (soft-float!),
 * syscalls (getpid/time). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <time.h>
#include <sys/utsname.h>

int main(int argc, char **argv)
{
    struct utsname u;
    char buf[128];
    double h = 0.0;
    int i;

    printf("hello %s from zig/musl\n", "armv7");

    if (uname(&u) == 0)
        printf("uname: %s %s %s %s\n", u.sysname, u.release, u.machine, u.version);
    else
        perror("uname");

    for (i = 1; i <= 1000; i++)
        h += 1.0 / (double)i;
    printf("H(1000)=%.9f  (expect 7.485470861)\n", h);

    snprintf(buf, sizeof buf, "pid=%ld time=%ld", (long)getpid(), (long)time(NULL));
    printf("%s\n", buf);
    printf("sizeof(long)=%u sizeof(void*)=%u argc=%d\n",
           (unsigned)sizeof(long), (unsigned)sizeof(void *), argc);

    for (i = 0; i < argc; i++)
        printf("argv[%d]=%s\n", i, argv[i]);

    return 0;
}

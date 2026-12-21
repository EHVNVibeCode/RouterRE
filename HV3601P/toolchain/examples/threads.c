/* threads.c - pthread + syscall smoke test (static musl, no VFP). */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#define N 4
#define LOOPS 100000

static long results[N];

static void *worker(void *arg)
{
    long id = (long)arg;
    long acc = 0;
    int i;
    for (i = 0; i < LOOPS; i++) acc += i % 7 + id;
    results[id] = acc;
    return NULL;
}

int main(void)
{
    pthread_t th[N];
    long i, total = 0;
    int rc;

    for (i = 0; i < N; i++) {
        rc = pthread_create(&th[i], NULL, worker, (void *)i);
        if (rc != 0) { printf("pthread_create failed: %d\n", rc); return 1; }
    }
    for (i = 0; i < N; i++) pthread_join(th[i], NULL);
    for (i = 0; i < N; i++) total += results[i];

    printf("threads=%d loops=%d total=%ld cpus=%ld\n",
           N, LOOPS, total, sysconf(_SC_NPROCESSORS_ONLN));
    return 0;
}

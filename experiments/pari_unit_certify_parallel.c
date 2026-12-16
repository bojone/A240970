#include <errno.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch3.c"

static int
wait_for_pid(pid_t pid)
{
  int status;
  while (waitpid(pid, &status, 0) < 0)
    if (errno != EINTR) return -1;
  return WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 0 : -1;
}

static int
write_whole(int fd, const void *data, size_t size)
{
  const char *p = data;
  while (size)
  {
    ssize_t written = write(fd, p, size);
    if (written < 0)
    {
      if (errno == EINTR) continue;
      return -1;
    }
    p += written;
    size -= (size_t)written;
  }
  return 0;
}

static int
read_whole(int fd, void *data, size_t size)
{
  char *p = data;
  while (size)
  {
    ssize_t got = read(fd, p, size);
    if (got < 0)
    {
      if (errno == EINTR) continue;
      return -1;
    }
    if (got == 0) return -1;
    p += got;
    size -= (size_t)got;
  }
  return 0;
}

long
pari_unit_certify_parallel(GEN bnf, long workers)
{
  pari_sp av = avma;
  GEN nf, cyc, B, U;
  ulong bound, p, checked = 0;
  struct check_pr S;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_unit_certify_parallel [workers must be in 1..64]", stoi(workers));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  U = bnf_build_units(bnf);
  cyc = bnf_get_cyc(bnf);
  S.w = bnf_get_tuN(bnf);
  S.mu = gel(U,1);
  S.fu = vecslice(U,2,lg(U)-1);
  S.cyc = cyc;
  S.cycgen = bnf_build_cycgen(bnf);
  init_bad(&S, nf, bnf_get_gen(bnf));
  B = bound_unit_index(bnf, S.fu);
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_unit_certify_parallel [too many primes to check]");
  pari_printf("UNIT_CERTIFY_PRIME_BOUND %lu WORKERS %ld\n", bound, workers);
  for (i = 0; i < workers; i++)
  {
    ulong first = bound * (ulong)i / (ulong)workers + 1;
    ulong last = bound * (ulong)(i + 1) / (ulong)workers;
    int channel[2];
    pid_t pid;
    if (pipe(channel) < 0)
    {
      failed = 1;
      break;
    }
    pid = fork();
    if (pid < 0)
    {
      close(channel[0]);
      close(channel[1]);
      failed = 1;
      break;
    }
    if (pid == 0)
    {
      forprime_t T;
      ulong q, count = 0;
      int rc;
      close(channel[0]);
      if (u_forprime_init(&T, first, last))
        while ((q = u_forprime_next(&T)))
        {
          check_prime(q, nf, &S);
          count++;
        }
      rc = write_whole(channel[1], &count, sizeof(count));
      close(channel[1]);
      _exit(rc == 0 ? 0 : 1);
    }
    close(channel[1]);
    read_fds[started] = channel[0];
    pids[started++] = pid;
  }
  if (failed)
    for (i = 0; i < started; i++) kill(pids[i], SIGTERM);
  for (i = 0; i < started; i++)
  {
    ulong count;
    if (wait_for_pid(pids[i]) < 0) failed = 1;
    if (read_whole(read_fds[i], &count, sizeof(count)) < 0)
      failed = 1;
    else
      checked += count;
    close(read_fds[i]);
  }
  if (failed) return gc_long(av, 0);
  pari_printf("UNIT_CERTIFY_PRIMES_CHECKED %lu\n", checked);
  if (lg(cyc) > 1)
  {
    GEN f = Z_factor(cyc_get_expo(cyc)), P = gel(f,1);
    long j;
    for (j = lg(P)-1; j; j--)
    {
      p = itou(gel(P,j));
      if (p <= bound) break;
      check_prime(p, nf, &S);
    }
  }
  return gc_long(av, 1);
}

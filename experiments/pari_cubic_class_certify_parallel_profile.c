#include <errno.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

static int
class_wait_pid(pid_t pid)
{
  int status;
  while (waitpid(pid, &status, 0) < 0)
    if (errno != EINTR) return -1;
  return WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 0 : -1;
}

static int
class_write_whole(int fd, const void *data, size_t size)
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
class_read_whole(int fd, void *data, size_t size)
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

static void
class_testprimes_range(GEN bnf, GEN lower, GEN upper)
{
  pari_sp av0 = avma, av;
  ulong count = 0;
  GEN auts, p, nf = bnf_get_nf(bnf), Vbase = bnf_get_vbase(bnf);
  GEN fb = gen_sort_shallow(Vbase, (void*)&cmp_prime_ideal, cmp_nodata);
  ulong pmax = pr_get_smallp(veclast(fb));
  forprime_t S;
  FACT *fact;
  FB_t F;

  (void)recover_partFB(&F, Vbase, nf_get_degree(nf));
  fact = (FACT*)stack_malloc((F.KC+1)*sizeof(FACT));
  forprime_init(&S, lower, upper);
  auts = automorphism_matrices(nf, NULL);
  if (lg(auts) == 1) auts = NULL;
  av = avma;
  while ((p = forprime_next(&S)))
  {
    GEN pr_orbit, vP;
    long j, J;
    if (DEBUGLEVEL == 1 && ++count > 1000)
    {
      err_printf("passing p = %Ps / %Ps\n", p, upper);
      count = 0;
    }
    set_avma(av);
    vP = idealprimedec_limit_norm(nf, p, upper);
    J = lg(vP);
    if (J > 1 && pr_get_e(gel(vP,J-1)) == 1 && prime_over_p_full(vP)) J--;
    if (J == 1) continue;
    if (DEBUGLEVEL>1) err_printf("*** p = %Ps\n",p);
    pr_orbit = auts? zero_zv(J-1): NULL;
    for (j = 1; j < J; j++)
    {
      GEN P = gel(vP,j);
      long k = 0;
      if (pr_orbit)
      {
        if (pr_orbit[j]) continue;
        pr_orbit_fill(pr_orbit, auts, vP, j);
      }
      if (abscmpiu(p, pmax) > 0 || !(k = tablesearch(fb, P, &cmp_prime_ideal)))
        (void)SPLIT(&F, nf, pr_hnf(nf,P), Vbase, fact);
      if (DEBUGLEVEL>1)
      {
        err_printf("  Testing P = %Ps\n",P);
        if (k) err_printf("    #%ld in factor base\n",k);
        else err_printf("    is %Ps\n", isprincipal(bnf,P));
      }
    }
  }
  set_avma(av0);
}

long
pari_cubic_class_certify_parallel(GEN bnf, long workers)
{
  pari_sp av = avma;
  GEN nf, B;
  ulong bound, checked = 0;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_cubic_class_certify_parallel [workers must be in 1..64]", stoi(workers));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  if (nf_get_degree(nf) != 3)
    pari_err_TYPE("pari_cubic_class_certify_parallel [degree must be three]", stoi(nf_get_degree(nf)));
  B = mulrr(dbltor(exp(-1.37420604)), gsqrt(absi_shallow(nf_get_disc(nf)),DEFAULTPREC));
  B = gc_INT(av, ceil_safe(B));
  if (is_bigint(B))
    pari_warn(warner,"Zimmert's bound is large (%Ps), certification will take a long time", B);
  if (!is_pm1(nf_get_index(nf)))
  {
    GEN D = nf_get_diff(nf), L;
    if (DEBUGLEVEL>1) err_printf("**** Testing Different = %Ps\n",D);
    L = bnfisprincipal0(bnf, D, nf_FORCE);
    if (DEBUGLEVEL>1) err_printf("     is %Ps\n", L);
  }
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_cubic_class_certify_parallel [too many primes to check]");
  pari_printf("CLASS_CERTIFY_PRIME_BOUND %lu WORKERS %ld\n", bound, workers);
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
      GEN p, first_gen = utoipos(first), last_gen = utoipos(last);
      ulong count = 0;
      struct timeval start, finish;
      long wall_ms;
      int rc;
      close(channel[0]);
      gettimeofday(&start, NULL);
      class_testprimes_range(bnf, first_gen, last_gen);
      if (forprime_init(&T, first_gen, last_gen))
        while ((p = forprime_next(&T))) count++;
      gettimeofday(&finish, NULL);
      wall_ms = (finish.tv_sec - start.tv_sec) * 1000
        + (finish.tv_usec - start.tv_usec) / 1000;
      fprintf(stderr, "CLASS_WORKER_PROFILE worker=%ld first=%lu last=%lu checked=%lu wall_ms=%ld\n", i, first, last, count, wall_ms);
      fflush(stderr);
      rc = class_write_whole(channel[1], &count, sizeof(count));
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
    if (class_wait_pid(pids[i]) < 0) failed = 1;
    if (class_read_whole(read_fds[i], &count, sizeof(count)) < 0)
      failed = 1;
    else
      checked += count;
    close(read_fds[i]);
  }
  if (failed) return gc_long(av, 0);
  pari_printf("CLASS_CERTIFY_PRIMES_CHECKED %lu\n", checked);
  return gc_long(av, 1);
}

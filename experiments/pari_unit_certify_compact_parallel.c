#include <errno.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch3.c"

static int
compact_unit_wait_pid(pid_t pid)
{
  int status;
  while (waitpid(pid, &status, 0) < 0)
    if (errno != EINTR) return -1;
  return WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 0 : -1;
}

static int
compact_unit_write_whole(int fd, const void *data, size_t size)
{
  const char *p = data;
  while (size)
  {
    ssize_t written = write(fd, p, size);
    if (written < 0) { if (errno == EINTR) continue; return -1; }
    p += written; size -= written;
  }
  return 0;
}

static int
compact_unit_read_whole(int fd, void *data, size_t size)
{
  char *p = data;
  while (size)
  {
    ssize_t got = read(fd, p, size);
    if (got < 0) { if (errno == EINTR) continue; return -1; }
    if (got == 0) return -1;
    p += got; size -= got;
  }
  return 0;
}

static void
primecertify_fast(GEN nf, GEN beta, ulong p, GEN bad)
{
  if (lg(beta) == 2)
  {
    forprime_t T;
    ulong q;
    GEN u = gel(beta,1);
    (void)u_forprime_arith_init(&T, 1, ULONG_MAX, 1, p);
    while ((q = u_forprime_next(&T)))
    {
      GEN vQ;
      long lQ, i;
      ulong m;
      if (!umodiu(bad,q)) continue;
      vQ = idealprimedec_limit_f(nf, utoipos(q), 1);
      lQ = lg(vQ); if (lQ == 1) continue;
      m = (q - 1) / p;
      for (i = 1; i < lQ; i++)
      {
        GEN modpr = zkmodprinit(nf, gel(vQ,i));
        GEN t = nf_to_Fp_coprime(nf, u, modpr);
        if (Fl_powu(umodiu(t, q), m, q) != 1) return;
      }
    }
    pari_err_BUG("primecertify_fast");
  }
  primecertify(nf, beta, p, bad);
}

static void
check_prime_fast(ulong p, GEN nf, struct check_pr *S)
{
  pari_sp av = avma;
  long i, b, lc = lg(S->cyc), lf = lg(S->fu);
  GEN beta = cgetg(lf+lc, t_VEC);
  for (b = 1; b < lc; b++)
  {
    if (umodiu(gel(S->cyc,b), p)) break;
    gel(beta,b) = gel(S->cycgen,b);
  }
  if (S->w % p == 0) gel(beta,b++) = S->mu;
  for (i = 1; i < lf; i++) gel(beta,b++) = gel(S->fu,i);
  setlg(beta, b);
  primecertify_fast(nf, beta, p, S->bad);
  set_avma(av);
}

static GEN
add_elt_primes_to_bad(GEN nf, GEN bad, GEN x)
{
  GEN h, h11, xb, dx;
  if (typ(x) == t_MAT)
  {
    GEN g = gel(x,1);
    long j, l = lg(g);
    for (j = 1; j < l; j++) bad = add_elt_primes_to_bad(nf, bad, gel(g,j));
    return bad;
  }
  h = idealhnf_shallow(nf, x);
  h11 = gcoeff(h,1,1);
  bad = lcmii(bad, numer_i(h11));
  bad = lcmii(bad, denom_i(h11));
  xb = nf_to_scalar_or_basis(nf, x);
  dx = Q_denom(xb);
  return lcmii(bad, dx);
}

long
pari_unit_certify_compact_parallel(GEN bnf, long workers)
{
  pari_sp av = avma;
  GEN nf, cyc, B, cfu;
  ulong bound, p, checked = 0;
  struct check_pr S;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0, compact = 0;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_unit_certify_compact_parallel [workers must be in 1..64]", stoi(workers));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  S.w = bnf_get_tuN(bnf);
  S.mu = bnf_get_tuU(bnf);
  cfu = bnf_compactfu(bnf);
  if (cfu)
  {
    S.fu = cfu;
    compact = 1;
  }
  else
  {
    GEN U = bnf_build_units(bnf);
    S.fu = vecslice(U,2,lg(U)-1);
  }
  cyc = bnf_get_cyc(bnf);
  S.cyc = cyc;
  S.cycgen = bnf_build_cycgen(bnf);
  init_bad(&S, nf, bnf_get_gen(bnf));
  for (i = 1; i < lg(S.fu); i++)
    S.bad = add_elt_primes_to_bad(nf, S.bad, gel(S.fu,i));
  for (i = 1; i < lg(S.cycgen); i++)
    S.bad = add_elt_primes_to_bad(nf, S.bad, gel(S.cycgen,i));

  if (gcmp(bnf_get_reg(bnf), dbltor(30.0)) > 0)
    B = ground(gdiv(bnf_get_reg(bnf), regulatorbound(bnf)));
  else
  {
    GEN U = bnf_build_units(bnf);
    B = bound_unit_index(bnf, vecslice(U,2,lg(U)-1));
  }
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_unit_certify_compact_parallel [too many primes to check]");
  pari_printf("UNIT_CERTIFY_COMPACT_BEGIN compact=%ld PRIME_BOUND=%lu WORKERS=%ld\n", compact, bound, workers);
  for (i = 0; i < workers; i++)
  {
    ulong first = bound * (ulong)i / (ulong)workers + 1;
    ulong last = bound * (ulong)(i + 1) / (ulong)workers;
    int channel[2];
    pid_t pid;
    if (pipe(channel) < 0) { failed = 1; break; }
    pid = fork();
    if (pid < 0) { close(channel[0]); close(channel[1]); failed = 1; break; }
    if (pid == 0)
    {
      forprime_t T;
      ulong q, count = 0;
      int rc;
      close(channel[0]);
      if (u_forprime_init(&T, first, last))
        while ((q = u_forprime_next(&T)))
        {
          check_prime_fast(q, nf, &S);
          count++;
        }
      rc = compact_unit_write_whole(channel[1], &count, sizeof(count));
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
    if (compact_unit_wait_pid(pids[i]) < 0) failed = 1;
    if (compact_unit_read_whole(read_fds[i], &count, sizeof(count)) < 0) failed = 1;
    else checked += count;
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
      check_prime_fast(p, nf, &S);
    }
  }
  return gc_long(av, 1);
}

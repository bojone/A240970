#include <errno.h>
#include <stdlib.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch3.c"

typedef struct {
  GEN zk_alg;
  long n_factors;
  GEN factors;
  GEN exps;
  GEN dabs;
  GEN bad_primes;
} compact_unit_t;

static int
punit_wait_pid(pid_t pid)
{
  int status;
  while (waitpid(pid, &status, 0) < 0)
    if (errno != EINTR) return -1;
  return WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 0 : -1;
}

static int
punit_write_whole(int fd, const void *data, size_t size)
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
punit_read_whole(int fd, void *data, size_t size)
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

static GEN
pure_d_of_nf(GEN nf)
{
  GEN pol = nf_get_pol(nf);
  if (degpol(pol) != 3 || !is_pm1(polcoef_i(pol,3,-1)) || signe(polcoef_i(pol,2,-1)) || signe(polcoef_i(pol,1,-1)))
    return NULL;
  return absi_shallow(polcoef_i(pol,0,-1));
}

static ulong
alg_eval_modp(GEN nf, GEN x, ulong r, ulong q)
{
  GEN c = nf_to_scalar_or_basis(nf, x), num, den, zk = nf_get_zk(nf);
  long i, k;
  ulong acc;
  if (typ(c) != t_COL) return umodiu(c, q);
  c = Q_remove_denom(c, &den);
  acc = 0;
  for (i = 3; i >= 1; i--)
  {
    GEN basis_i = gel(zk, i), num_i, den_i;
    ulong bi = 0, rp = 1;
    if (typ(basis_i) == t_POLMOD) basis_i = lift_shallow(basis_i);
    if (typ(basis_i) == t_POL)
    {
      num_i = Q_remove_denom(basis_i, &den_i);
      for (k = degpol(num_i); k >= 0; k--)
        bi = Fl_add(Fl_mul(bi, r, q), umodiu(gel(num_i, k+2), q), q);
      if (den_i) bi = Fl_div(bi, umodiu(den_i, q), q);
    }
    else bi = umodiu(basis_i, q);
    acc = Fl_add(acc, Fl_mul(umodiu(gel(c, i), q), bi, q), q);
    (void)rp;
  }
  if (den) acc = Fl_div(acc, umodiu(den, q), q);
  return acc;
}

static GEN
collect_bad_primes(GEN bad)
{
  GEN f = Z_factor(bad), P = gel(f,1);
  long i, l = lg(P);
  GEN v = cgetg(l, t_VECSMALL);
  for (i = 1; i < l; i++)
  {
    if (lgefint(gel(P,i)) > 3) pari_err_OVERFLOW("bad prime too large");
    v[i] = (long)itou(gel(P,i));
  }
  return v;
}

static GEN
add_elt_primes_to_bad_v2(GEN nf, GEN bad, GEN x)
{
  GEN h, h11, xb, dx;
  if (typ(x) == t_MAT)
  {
    GEN g = gel(x,1);
    long j, l = lg(g);
    for (j = 1; j < l; j++) bad = add_elt_primes_to_bad_v2(nf, bad, gel(g,j));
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

static void
init_compact_unit(compact_unit_t *U, GEN bnf, GEN nf, GEN fu_vec, GEN cycgen)
{
  pari_sp av = avma;
  GEN all_g = vectrunc_init(64), bad = gen_1, vbase_gen = bnf_get_gen(bnf);
  long i, j, k = 0;
  for (i = 1; i < lg(vbase_gen); i++)
    bad = lcmii(bad, gcoeff(gel(vbase_gen,i),1,1));
  for (i = 1; i < lg(fu_vec); i++)
  {
    GEN f = gel(fu_vec, i);
    if (typ(f) == t_MAT)
    {
      GEN g = gel(f,1), e = gel(f,2);
      for (j = 1; j < lg(g); j++) vectrunc_append(all_g, gcopy(gel(g,j)));
    }
    else vectrunc_append(all_g, gcopy(f));
  }
  for (i = 1; i < lg(cycgen); i++)
  {
    GEN f = gel(cycgen, i);
    if (typ(f) == t_MAT)
    {
      GEN g = gel(f,1);
      for (j = 1; j < lg(g); j++) vectrunc_append(all_g, gcopy(gel(g,j)));
    }
    else vectrunc_append(all_g, gcopy(f));
  }
  for (i = 1; i < lg(all_g); i++)
    bad = add_elt_primes_to_bad_v2(nf, bad, gel(all_g, i));
  U->bad_primes = collect_bad_primes(bad);
  U->dabs = pure_d_of_nf(nf);
  U->n_factors = lg(all_g) - 1;
  U->factors = all_g;
  U->exps = NULL;
  gc_all(av, 2, &U->factors, &U->bad_primes);
  U->dabs = gc_GEN(av, U->dabs);
}

static ulong
eval_compact_elt(GEN nf, GEN elt, ulong r, ulong q)
{
  if (typ(elt) == t_MAT)
  {
    GEN g = gel(elt,1), e = gel(elt,2);
    ulong res = 1, qm1 = q - 1;
    long j, l = lg(g);
    for (j = 1; j < l; j++)
    {
      ulong ex = umodiu(gel(e,j), qm1);
      if (ex)
      {
        ulong v = alg_eval_modp(nf, gel(g,j), r, q);
        res = Fl_mul(res, Fl_powu(v, ex, q), q);
      }
    }
    return res;
  }
  return alg_eval_modp(nf, elt, r, q);
}

static int
is_bad_q(const compact_unit_t *U, ulong q)
{
  GEN bp = U->bad_primes;
  long lo = 1, hi = lg(bp) - 1;
  while (lo <= hi)
  {
    long mid = (lo + hi) >> 1;
    ulong v = (ulong)bp[mid];
    if (v == q) return 1;
    if (v < q) lo = mid + 1; else hi = mid - 1;
  }
  return 0;
}

static void
primecertify_pure1(GEN nf, GEN u, ulong p, const compact_unit_t *U, const ulong *bits, ulong qmax)
{
  ulong k, step = (p == 2) ? 2 : 2 * p, q;
  for (q = (p == 2) ? 3 : 1 + step; q <= qmax; q += step)
  {
    ulong dp, m;
    GEN vQ, modpr, t;
    long lQ, i;
    if (!(bits[q >> 6] & (1UL << (q & 63)))) continue;
    if (is_bad_q(U, q)) continue;
    if (q > 3 && (dp = umodiu(U->dabs, q)) != 0 && q % 3 == 1)
      if (Fl_powu(dp, (q - 1) / 3, q) != 1) continue;
    vQ = idealprimedec_limit_f(nf, utoipos(q), 1);
    lQ = lg(vQ); if (lQ == 1) continue;
    m = (q - 1) / p;
    for (i = 1; i < lQ; i++)
    {
      modpr = zkmodprinit(nf, gel(vQ,i));
      t = nf_to_Fp_coprime(nf, u, modpr);
      if (Fl_powu(umodiu(t, q), m, q) != 1) return;
    }
  }
  {
    forprime_t T;
    (void)u_forprime_arith_init(&T, qmax + 1, ULONG_MAX, 1, p);
    while ((q = u_forprime_next(&T)))
    {
      GEN vQ, modpr, t;
      long lQ, i;
      ulong m;
      if (is_bad_q(U, q)) continue;
      vQ = idealprimedec_limit_f(nf, utoipos(q), 1);
      lQ = lg(vQ); if (lQ == 1) continue;
      m = (q - 1) / p;
      for (i = 1; i < lQ; i++)
      {
        modpr = zkmodprinit(nf, gel(vQ,i));
        t = nf_to_Fp_coprime(nf, u, modpr);
        if (Fl_powu(umodiu(t, q), m, q) != 1) return;
      }
    }
  }
  pari_err_BUG("primecertify_pure1");
}

static void
check_prime_pure_v2(ulong p, GEN nf, struct check_pr *S, const compact_unit_t *U, const ulong *bits, ulong qmax)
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
  if (b == 2)
    primecertify_pure1(nf, gel(beta,1), p, U, bits, qmax);
  else
    primecertify(nf, beta, p, S->bad);
  set_avma(av);
}

long
pari_unit_certify_purecubic_v2(GEN bnf, long workers)
{
  pari_sp av = avma;
  GEN nf, cyc, B, cfu, bad_primes, dabs;
  ulong bound, p, checked = 0, qmax;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0, compact = 0;
  struct check_pr S;
  compact_unit_t U;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_unit_certify_purecubic_v2 [workers must be in 1..64]", stoi(workers));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  if (nf_get_degree(nf) != 3 || !(dabs = pure_d_of_nf(nf)))
    pari_err_TYPE("pari_unit_certify_purecubic_v2 [requires pure cubic field]", nf_get_pol(nf));
  S.w = bnf_get_tuN(bnf);
  S.mu = bnf_get_tuU(bnf);
  cfu = bnf_compactfu(bnf);
  if (cfu) { S.fu = cfu; compact = 1; }
  else { GEN Uu = bnf_build_units(bnf); S.fu = vecslice(Uu,2,lg(Uu)-1); }
  cyc = bnf_get_cyc(bnf);
  S.cyc = cyc;
  S.cycgen = bnf_build_cycgen(bnf);
  init_bad(&S, nf, bnf_get_gen(bnf));
  for (i = 1; i < lg(S.fu); i++) S.bad = add_elt_primes_to_bad_v2(nf, S.bad, gel(S.fu,i));
  for (i = 1; i < lg(S.cycgen); i++) S.bad = add_elt_primes_to_bad_v2(nf, S.bad, gel(S.cycgen,i));
  bad_primes = collect_bad_primes(S.bad);
  U.bad_primes = bad_primes;
  U.dabs = dabs;

  if (gcmp(bnf_get_reg(bnf), dbltor(30.0)) > 0)
    B = ground(gdiv(bnf_get_reg(bnf), regulatorbound(bnf)));
  else
  {
    GEN Uu = bnf_build_units(bnf);
    B = bound_unit_index(bnf, vecslice(Uu,2,lg(Uu)-1));
  }
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_unit_certify_purecubic_v2 [too many primes to check]");
  qmax = bound * 32 + 100000;
  pari_printf("UNIT_CERTIFY_PUREV2_BEGIN compact=%ld PRIME_BOUND=%lu QMAX=%lu WORKERS=%ld\n", compact, bound, qmax, workers);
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
      forprime_t T, Q;
      ulong q, count = 0, *bits;
      size_t nwords = (size_t)(qmax / 64 + 2);
      int rc;
      close(channel[0]);
      bits = (ulong*)calloc(nwords, sizeof(ulong));
      if (!bits) _exit(2);
      if (u_forprime_init(&Q, 2, qmax))
        while ((q = u_forprime_next(&Q)))
          bits[q >> 6] |= (1UL << (q & 63));
      if (u_forprime_init(&T, first, last))
        while ((q = u_forprime_next(&T)))
        {
          check_prime_pure_v2(q, nf, &S, &U, bits, qmax);
          count++;
        }
      free(bits);
      rc = punit_write_whole(channel[1], &count, sizeof(count));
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
    if (punit_wait_pid(pids[i]) < 0) failed = 1;
    if (punit_read_whole(read_fds[i], &count, sizeof(count)) < 0) failed = 1;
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
      check_prime_pure_v2(p, nf, &S, &U, NULL, 0);
    }
  }
  return gc_long(av, 1);
}

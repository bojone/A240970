#include <stdio.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <sys/mman.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch3.c"

static int
uc3_wait_pid(pid_t pid)
{
  int status;
  while (waitpid(pid, &status, 0) < 0)
    if (errno != EINTR) return -1;
  return WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 0 : -1;
}

static int
uc3_write_whole(int fd, const void *data, size_t size)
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
uc3_read_whole(int fd, void *data, size_t size)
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
uc3_add_bad(GEN nf, GEN bad, GEN x)
{
  GEN h, h11, xb, dx;
  if (typ(x) == t_MAT)
  {
    GEN g = gel(x,1);
    long j, l = lg(g);
    for (j = 1; j < l; j++) bad = uc3_add_bad(nf, bad, gel(g,j));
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

static GEN
uc3_bad_primes(GEN bad)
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

static int
uc3_is_bad(GEN bp, ulong q)
{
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

/* Shared odd-prime bitset: bit (q>>1) of word (q>>7) is 1 iff odd q is composite (0 = prime). */
static uint64_t *
build_odd_composite_bits(ulong qmax)
{
  size_t nodd = (size_t)(qmax >> 1) + 2;
  size_t nwords = (nodd + 63) >> 6;
  uint64_t *bits = mmap(NULL, nwords * sizeof(uint64_t), PROT_READ | PROT_WRITE,
                        MAP_SHARED | MAP_ANONYMOUS, -1, 0);
  ulong p, j;
  if (bits == MAP_FAILED) return NULL;
  bits[0] |= 1ULL; /* 1 is not prime */
  for (p = 3; p * p <= qmax; p += 2)
    if (!(bits[p >> 7] & (1ULL << ((p >> 1) & 63))))
      for (j = p * p; j <= qmax; j += 2 * p)
        bits[j >> 7] |= (1ULL << ((j >> 1) & 63));
  return bits;
}


static inline ulong
uc5_mulmod(ulong a, ulong b, ulong m)
{
  return (ulong)(((__uint128_t)a * (__uint128_t)b) % (__uint128_t)m);
}

static inline ulong
uc5_powmod(ulong a, ulong e, ulong m)
{
  ulong r = 1;
  a %= m;
  while (e)
  {
    if (e & 1) r = uc5_mulmod(r, a, m);
    a = uc5_mulmod(a, a, m);
    e >>= 1;
  }
  return r;
}

/* Unconditionally deterministic for all odd n < 341,550,071,728,321 (first 9 prime bases). */
static int
uc5_is_prime_det(ulong n)
{
  static const ulong smallp[11] = {3,5,7,11,13,17,19,23,29,31,37};
  static const ulong bases[9] = {2,3,5,7,11,13,17,19,23};
  ulong d, s, a, x;
  long i;
  if (n < 2) return 0;
  if (n == 2) return 1;
  if (!(n & 1)) return 0;
  for (i = 0; i < 11; i++)
  {
    if (n == smallp[i]) return 1;
    if (n % smallp[i] == 0) return 0;
  }
  d = n - 1; s = 0;
  while (!(d & 1)) { d >>= 1; s++; }
  for (i = 0; i < 9; i++)
  {
    a = bases[i] % n;
    if (!a) continue;
    x = uc5_powmod(a, d, n);
    if (x == 1 || x == n - 1) continue;
    for (ulong r = 1; r < s; r++)
    {
      x = uc5_mulmod(x, x, n);
      if (x == n - 1) break;
    }
    if (x != n - 1) return 0;
  }
  return 1;
}

static void
primecertify_shared_bits(GEN nf, GEN u, ulong p, GEN bad_primes, GEN dabs,
                         const uint64_t *bits, ulong qmax)
{
  pari_sp av = avma;
  ulong step = (p == 2) ? 2 : 2 * p, q0 = (p == 2) ? 3 : 1 + step, q;
  if (bits)
  {
    for (q = q0; q <= qmax; q += step)
    {
      ulong dp, m;
      GEN vQ, modpr, t;
      long lQ, i;
      if (bits[q >> 7] & (1ULL << ((q >> 1) & 63))) continue;
      if (uc3_is_bad(bad_primes, q)) continue;
      if (dabs && q > 3 && (dp = umodiu(dabs, q)) != 0 && q % 3 == 1)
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
      set_avma(av);
    }
  }
  {
    ulong q_mr_end = 341550071728000UL;
    q = q0;
    if (bits && q <= qmax)
      q = q0 + ((qmax - q0) / step + 1) * step;
    for (; q < q_mr_end; q += step)
    {
      ulong dp, m;
      GEN vQ, modpr, t;
      long lQ, i;
      if (!uc5_is_prime_det(q)) continue;
      if (uc3_is_bad(bad_primes, q)) continue;
      if (dabs && q > 3 && (dp = umodiu(dabs, q)) != 0 && q % 3 == 1)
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
      set_avma(av);
    }
  }
  {
    forprime_t T;
    (void)u_forprime_arith_init(&T, 341550071728001UL, ULONG_MAX, 1, p);
    while ((q = u_forprime_next(&T)))
    {
      GEN vQ, modpr, t;
      long lQ, i;
      ulong m;
      if (uc3_is_bad(bad_primes, q)) continue;
      if (dabs && q > 3 && umodiu(dabs, q) != 0 && q % 3 == 1)
        if (Fl_powu(umodiu(dabs, q), (q - 1) / 3, q) != 1) continue;
      vQ = idealprimedec_limit_f(nf, utoipos(q), 1);
      lQ = lg(vQ); if (lQ == 1) continue;
      m = (q - 1) / p;
      for (i = 1; i < lQ; i++)
      {
        modpr = zkmodprinit(nf, gel(vQ,i));
        t = nf_to_Fp_coprime(nf, u, modpr);
        if (Fl_powu(umodiu(t, q), m, q) != 1) return;
      }
      set_avma(av);
    }
  }
  pari_err_BUG("primecertify_shared_bits_v5");
}

static void
check_prime_uc3(ulong p, GEN nf, struct check_pr *S, GEN bad_primes, GEN dabs,
                const uint64_t *bits, ulong qmax)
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
  if (b == 2 && bits)
    primecertify_shared_bits(nf, gel(beta,1), p, bad_primes, dabs, bits, qmax);
  else
    primecertify(nf, beta, p, S->bad);
  set_avma(av);
}

long
pari_unit_certify_compact_v5(GEN bnf, long workers)
{
  pari_sp av = avma;
  GEN nf, cyc, B, cfu, bad_primes, dabs = NULL, pol;
  ulong bound, p, checked = 0, qmax;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0, compact = 0;
  struct check_pr S;
  uint64_t *bits = NULL;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_unit_certify_compact_v5 [workers must be in 1..64]", stoi(workers));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  pol = nf_get_pol(nf);
  if (degpol(pol) == 3 && is_pm1(polcoef_i(pol,3,-1)) && !signe(polcoef_i(pol,2,-1)) && !signe(polcoef_i(pol,1,-1)))
    dabs = absi_shallow(polcoef_i(pol,0,-1));
  S.w = bnf_get_tuN(bnf);
  S.mu = bnf_get_tuU(bnf);
  cfu = bnf_compactfu(bnf);
  if (cfu) { S.fu = cfu; compact = 1; }
  else { GEN Uu = bnf_build_units(bnf); S.fu = vecslice(Uu,2,lg(Uu)-1); }
  cyc = bnf_get_cyc(bnf);
  S.cyc = cyc;
  S.cycgen = bnf_build_cycgen(bnf);
  init_bad(&S, nf, bnf_get_gen(bnf));
  for (i = 1; i < lg(S.fu); i++) S.bad = uc3_add_bad(nf, S.bad, gel(S.fu,i));
  for (i = 1; i < lg(S.cycgen); i++) S.bad = uc3_add_bad(nf, S.bad, gel(S.cycgen,i));
  bad_primes = uc3_bad_primes(S.bad);

  if (gcmp(bnf_get_reg(bnf), dbltor(30.0)) > 0)
    B = ground(gdiv(bnf_get_reg(bnf), regulatorbound(bnf)));
  else
  {
    GEN Uu = bnf_build_units(bnf);
    B = bound_unit_index(bnf, vecslice(Uu,2,lg(Uu)-1));
  }
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_unit_certify_compact_v5 [too many primes to check]");
  qmax = bound * 48 + 200000;
  {
    const char *qb = getenv("UC5_QBITS");
    ulong qbits = (qb && *qb) ? (ulong)atol(qb) : 2000000UL;
    if (qmax > qbits) qmax = qbits;
    if (qmax >= 1000) bits = build_odd_composite_bits(qmax);
  }
  pari_printf("UNIT_CERTIFY_COMPACT_V5_BEGIN compact=%ld shared_bits=%d PRIME_BOUND=%lu QMAX=%lu WORKERS=%ld\n",
              compact, bits != NULL, bound, qmax, workers);
  if (workers == 1)
  {
    pari_sp av_in = avma;
    volatile int err_flag = 0;
    volatile ulong cnt = 0;
    pari_CATCH(CATCH_ALL) { err_flag = 1; set_avma(av_in); }
    pari_TRY {
      forprime_t T;
      ulong q;
      if (u_forprime_init(&T, 1, bound))
        while ((q = u_forprime_next(&T)))
        {
          check_prime_uc3(q, nf, &S, bad_primes, dabs, bits, qmax);
          cnt++;
        }
    } pari_ENDCATCH;
    checked = cnt;
    if (err_flag) failed = 1;
  }
  else
  {
  fflush(NULL);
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
      pari_CATCH(CATCH_ALL) { _exit(1); }
      pari_TRY {
        if (u_forprime_init(&T, first, last))
          while ((q = u_forprime_next(&T)))
          {
            check_prime_uc3(q, nf, &S, bad_primes, dabs, bits, qmax);
            count++;
          }
      } pari_ENDCATCH;
      rc = uc3_write_whole(channel[1], &count, sizeof(count));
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
    if (uc3_wait_pid(pids[i]) < 0) failed = 1;
    if (uc3_read_whole(read_fds[i], &count, sizeof(count)) < 0) failed = 1;
    else checked += count;
    close(read_fds[i]);
  }
  }
  if (bits) munmap(bits, (((size_t)(qmax >> 1) + 2 + 63) >> 6) * sizeof(uint64_t));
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

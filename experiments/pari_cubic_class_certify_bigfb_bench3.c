#include <time.h>
#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

static inline unsigned long long now_ns(void) {
  struct timespec ts; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts);
  return (unsigned long long)ts.tv_sec * 1000000000ULL + ts.tv_nsec;
}
static unsigned long long t_decomp = 0, t_pmin = 0, t_fg_norm = 0, t_zppo = 0, t_divp = 0, t_other_split = 0;
static long n_decomp = 0, n_pmin = 0, n_fg = 0, n_zppo = 0;

static long
timed_factorgen(FB_t *F, GEN nf, GEN I, GEN NI, GEN m, FACT *fact)
{
  unsigned long long a = now_ns(), b, c, d;
  long e, ok = 1, i, l;
  fact[0].pr = 0; GEN Nm = embed_norm(RgM_RgC_mul(nf_get_M(nf),m), nf_get_r1(nf));
  GEN N = grndtoi(NI? divri(Nm, NI): Nm, &e), f, p, ex;
  b = now_ns(); t_fg_norm += b - a; n_fg++;
  if (e > -32) return 0;
  if (!is_pm1(N)) {
    if (!is_pm1(Z_ppo(N, F->prodZ))) { c = now_ns(); t_zppo += c - b; n_zppo++; return 0; }
  }
  c = now_ns(); t_zppo += c - b; n_zppo++;
  if (!is_pm1(N)) {
    f = absZ_factor(N); p = gel(f,1); ex = gel(f,2); l = lg(p);
    for (i = 1; i < l; i++)
      if (!divide_p(F, itou(gel(p,i)), itou(gel(ex,i)), nf, I, m, fact)) { ok = 0; break; }
  }
  d = now_ns(); t_divp += d - c;
  return ok;
}

static GEN
timed_SPLIT_i(FB_t *F, GEN nf, GEN G, GEN x, GEN xred, GEN Nx, FACT *fact)
{
  pari_sp av = avma;
  unsigned long long a = now_ns(), b;
  GEN L = idealpseudominvec(xred, G);
  long k, l = lg(L);
  b = now_ns(); t_pmin += b - a; n_pmin++;
  for(k = 1; k < l; k++)
    if (timed_factorgen(F, nf, x, Nx, gel(L,k), fact)) return gel(L,k);
  return gc_NULL(av);
}

long
bench_class_profile(GEN bnf, GEN Vext, GEN lower, GEN upper)
{
  pari_sp av0 = avma, av;
  GEN nf = bnf_get_nf(bnf), p, fb = gen_sort_shallow(Vext, (void*)&cmp_prime_ideal, cmp_nodata);
  ulong pmax = pr_get_smallp(veclast(fb)), checked = 0, splits = 0;
  forprime_t S;
  FACT *fact;
  FB_t F;
  t_decomp = t_pmin = t_fg_norm = t_zppo = t_divp = t_other_split = 0;
  n_decomp = n_pmin = n_fg = n_zppo = 0;
  (void)recover_partFB(&F, Vext, nf_get_degree(nf));
  fact = (FACT*)stack_malloc((F.KC+1)*sizeof(FACT));
  forprime_init(&S, lower, upper);
  av = avma;
  while ((p = forprime_next(&S)))
  {
    GEN vP, G0, G1, G2, hnfP;
    long j, J;
    unsigned long long a, b;
    checked++;
    set_avma(av);
    a = now_ns();
    vP = idealprimedec_limit_norm(nf, p, upper);
    J = lg(vP);
    if (J > 1 && pr_get_e(gel(vP,J-1)) == 1 && prime_over_p_full(vP)) J--;
    b = now_ns(); t_decomp += b - a; n_decomp++;
    if (J == 1) continue;
    for (j = 1; j < J; j++)
    {
      GEN P = gel(vP,j), Nx;
      if (abscmpiu(p, pmax) <= 0 && tablesearch(fb, P, &cmp_prime_ideal)) continue;
      splits++;
      a = now_ns();
      G0 = nf_get_roundG(nf); G1 = nf_get_Gtwist1(nf, 1); G2 = nf_get_Gtwist1(nf, 2); hnfP = pr_hnf(nf, P); Nx = p;
      if (timed_SPLIT_i(&F, nf, G0, hnfP, hnfP, Nx, fact)) continue;
      if (timed_SPLIT_i(&F, nf, G1, hnfP, hnfP, Nx, fact)) continue;
      if (timed_SPLIT_i(&F, nf, G2, hnfP, hnfP, Nx, fact)) continue;
      b = now_ns(); t_other_split += b - a;
      (void)SPLIT(&F, nf, hnfP, Vext, fact);
    }
  }
  set_avma(av0);
  pari_printf("PROFILE checked=%lu splits=%lu decomp_ms=%.1f pmin_ms=%.1f(%ld) fg_norm_ms=%.1f(%ld) zppo_ms=%.1f(%ld) divp_ms=%.1f fallback_ms=%.1f\n",
              checked, splits, t_decomp/1e6, t_pmin/1e6, n_pmin, t_fg_norm/1e6, n_fg, t_zppo/1e6, n_zppo, t_divp/1e6, t_other_split/1e6);
  return (long)checked;
}

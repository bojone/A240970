#include <time.h>
#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

static long stat_pseudomin = 0, stat_vecs = 0, stat_zppo = 0, stat_smooth = 0, stat_iters = 0;

static long
fast_can_factor_count(FB_t *F, GEN nf, GEN I, GEN m, GEN N, FACT *fact)
{
  GEN f, p, e;
  long i, l;
  fact[0].pr = 0;
  if (is_pm1(N)) { stat_smooth++; return 1; }
  stat_zppo++;
  if (!is_pm1(Z_ppo(N, F->prodZ))) return 0;
  stat_smooth++;
  f = absZ_factor(N); p = gel(f,1); e = gel(f,2); l = lg(p);
  for (i = 1; i < l; i++)
    if (!divide_p(F, itou(gel(p,i)), itou(gel(e,i)), nf, I, m, fact)) return 0;
  return 1;
}

static long
factorgen_count(FB_t *F, GEN nf, GEN I, GEN NI, GEN m, FACT *fact)
{
  long e;
  GEN Nm = embed_norm(RgM_RgC_mul(nf_get_M(nf),m), nf_get_r1(nf));
  GEN N = grndtoi(NI? divri(Nm, NI): Nm, &e);
  if (e > -32) return 0;
  return fast_can_factor_count(F, nf, I, m, N, fact);
}

static GEN
SPLIT_i_count(FB_t *F, GEN nf, GEN G, GEN x, GEN xred, GEN Nx, FACT *fact)
{
  pari_sp av = avma;
  GEN L = idealpseudominvec(xred, G);
  long k, l = lg(L);
  stat_pseudomin++;
  stat_vecs += l - 1;
  for(k = 1; k < l; k++)
    if (factorgen_count(F, nf, x, Nx, gel(L,k), fact)) return gel(L,k);
  return gc_NULL(av);
}

static GEN
SPLIT_count(FB_t *F, GEN nf, GEN x, GEN Vbase, FACT *fact)
{
  GEN vecG, ex, y, x0, Nx = ZM_det_triangular(x);
  long ntest_lim, ntest, i, j, ru, nsub, maxnsub;
  if (expi(gcoeff(x,1,1)) < 100 &&
      fast_can_factor_count(F, nf, x, NULL, Nx, fact)) return NULL;
  if ((y = SPLIT_i_count(F, nf, nf_get_roundG(nf), x, x, Nx, fact))) return y;
  ru = lg(nf_get_roots(nf));
  vecG = cgetg(ru, t_VEC);
  for (j=1; j<ru; j++)
  {
    gel(vecG,j) = nf_get_Gtwist1(nf, j);
    if ((y = SPLIT_i_count(F, nf, gel(vecG,j), x, x, Nx, fact))) return y;
  }
  maxnsub = minss(7, lg(Vbase) - 1);
  ntest = 1; ntest_lim = 4;
  ex = cgetg(maxnsub + 1, t_VECSMALL);
  nsub = 2; setlg(ex, nsub + 1);
  x0 = init_famat(x);
  for(;;)
  {
    GEN Ired, I, NI, id = x0;
    pari_sp av = avma;
    stat_iters++;
    for (i = 1; i <= nsub; i++)
    {
      ex[i] = random_bits(RANDOM_BITS);
      if (ex[i]) id = idealmulpowprime2(nf, id, gel(Vbase,i), ex[i]);
    }
    if (id == x0) continue;
    I = gel(id,1); NI = ZM_det_triangular(I);
    if (fast_can_factor_count(F, nf, I, NULL, NI, fact))
    {
      inv_fact(fact);
      for (i = 1; i <= nsub; i++)
        if (ex[i]) add_to_fact(Vbase_to_FB(F,gel(Vbase,i)), ex[i], fact);
      return gel(id,2);
    }
    Ired = ru == 2? I: ZM_lll(I, 0.99, LLL_INPLACE);
    for (j=1; j<ru; j++)
      if ((y = SPLIT_i_count(F, nf, gel(vecG,j), I, Ired, NI, fact)))
      {
        for (i = 1; i <= nsub; i++)
          if (ex[i]) add_to_fact(Vbase_to_FB(F,gel(Vbase,i)), ex[i], fact);
        return famat_mul_shallow(gel(id,2), y);
      }
    set_avma(av);
    if (++ntest > ntest_lim)
    {
      ntest = 0;
      if (nsub >= maxnsub) ntest_lim = LONG_MAX;
      else { nsub++; setlg(ex, nsub + 1); ntest_lim <<= 1; }
    }
  }
}

long
bench_class_slice_stats(GEN bnf, GEN Vext, GEN lower, GEN upper)
{
  pari_sp av0 = avma, av;
  GEN nf = bnf_get_nf(bnf), p, fb = gen_sort_shallow(Vext, (void*)&cmp_prime_ideal, cmp_nodata);
  ulong pmax = pr_get_smallp(veclast(fb)), checked = 0, splits = 0;
  forprime_t S;
  FACT *fact;
  FB_t F;
  stat_pseudomin = stat_vecs = stat_zppo = stat_smooth = stat_iters = 0;
  (void)recover_partFB(&F, Vext, nf_get_degree(nf));
  fact = (FACT*)stack_malloc((F.KC+1)*sizeof(FACT));
  forprime_init(&S, lower, upper);
  av = avma;
  while ((p = forprime_next(&S)))
  {
    GEN vP;
    long j, J;
    checked++;
    set_avma(av);
    vP = idealprimedec_limit_norm(nf, p, upper);
    J = lg(vP);
    if (J > 1 && pr_get_e(gel(vP,J-1)) == 1 && prime_over_p_full(vP)) J--;
    if (J == 1) continue;
    for (j = 1; j < J; j++)
    {
      GEN P = gel(vP,j);
      if (abscmpiu(p, pmax) > 0 || !tablesearch(fb, P, &cmp_prime_ideal))
      {
        splits++;
        (void)SPLIT_count(&F, nf, pr_hnf(nf,P), Vext, fact);
      }
    }
  }
  set_avma(av0);
  pari_printf("STATS checked=%lu splits=%lu rand_iters=%ld pseudomin=%ld vecs=%ld zppo=%ld smooth=%ld\n",
              checked, splits, stat_iters, stat_pseudomin, stat_vecs, stat_zppo, stat_smooth);
  return (long)checked;
}

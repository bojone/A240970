#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

static ulong
bench_slice_with_fb(GEN nf, GEN Vbase, GEN lower, GEN upper, long *split_calls)
{
  pari_sp av0 = avma, av;
  ulong checked = 0;
  GEN p, fb = gen_sort_shallow(Vbase, (void*)&cmp_prime_ideal, cmp_nodata);
  ulong pmax = pr_get_smallp(veclast(fb));
  forprime_t S;
  FACT *fact;
  FB_t F;

  (void)recover_partFB(&F, Vbase, nf_get_degree(nf));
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
      long k = 0;
      if (abscmpiu(p, pmax) > 0 || !(k = tablesearch(fb, P, &cmp_prime_ideal)))
      {
        (*split_calls)++;
        (void)SPLIT(&F, nf, pr_hnf(nf,P), Vbase, fact);
      }
    }
  }
  set_avma(av0);
  return checked;
}

long
bench_class_slice_orig(GEN bnf, GEN lower, GEN upper)
{
  pari_sp av = avma;
  long splits = 0;
  ulong checked = bench_slice_with_fb(bnf_get_nf(bnf), bnf_get_vbase(bnf), lower, upper, &splits);
  pari_printf("ORIG checked=%lu splits=%ld\n", checked, splits);
  return gc_long(av, (long)checked);
}

long
bench_class_slice_bigfb(GEN bnf, GEN Vext, GEN lower, GEN upper)
{
  pari_sp av = avma;
  long splits = 0;
  ulong checked = bench_slice_with_fb(bnf_get_nf(bnf), Vext, lower, upper, &splits);
  pari_printf("BIGFB checked=%lu splits=%ld\n", checked, splits);
  return gc_long(av, (long)checked);
}

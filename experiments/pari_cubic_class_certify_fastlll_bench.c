#include <math.h>
#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

typedef struct {
  double G[3][3];
  double emb_re[3], emb_im1[3], emb_im2[3];
} fast3_ctx;

static void
fast3_init(fast3_ctx *ctx, GEN nf, GEN G)
{
  long i, j;
  GEN ro = nf_get_roots(nf), zk = nf_get_zk(nf);
  for (i = 0; i < 3; i++)
    for (j = 0; j < 3; j++)
      ctx->G[i][j] = gtodouble(gcoeff(G, i+1, j+1));
  for (j = 0; j < 3; j++)
  {
    GEN c = gel(zk, j+1), v1, v2;
    if (typ(c) == t_POLMOD) c = lift_shallow(c);
    v1 = poleval(c, gel(ro,1));
    v2 = poleval(c, gel(ro,2));
    ctx->emb_re[j]  = gtodouble(v1);
    ctx->emb_im1[j] = gtodouble(real_i(v2));
    ctx->emb_im2[j] = gtodouble(imag_i(v2));
  }
}

static void
gs3(const double B[3][3], double Bs[3][3], double mu[3][3], double D[3])
{
  long i, j, k;
  for (i = 0; i < 3; i++)
  {
    for (k = 0; k < 3; k++) Bs[i][k] = B[i][k];
    for (j = 0; j < i; j++)
    {
      double dot = 0;
      for (k = 0; k < 3; k++) dot += B[i][k] * Bs[j][k];
      mu[i][j] = dot / D[j];
      for (k = 0; k < 3; k++) Bs[i][k] -= mu[i][j] * Bs[j][k];
    }
    D[i] = 0;
    for (k = 0; k < 3; k++) D[i] += Bs[i][k] * Bs[i][k];
  }
}

static int
lll3_double(const double G[3][3], const long I[3][3], long U[3][3])
{
  double B[3][3], Bs[3][3], mu[3][3], D[3];
  long i, j, k, iter = 0;
  for (j = 0; j < 3; j++)
  {
    for (i = 0; i < 3; i++)
    {
      B[j][i] = G[i][0]*I[j][0] + G[i][1]*I[j][1] + G[i][2]*I[j][2];
      U[j][i] = (i == j) ? 1 : 0;
    }
  }
  gs3(B, Bs, mu, D);
  k = 1;
  while (k < 3)
  {
    long q;
    if (++iter > 200) return 0;
    for (j = k - 1; j >= 0; j--)
    {
      q = (long)llround(mu[k][j]);
      if (q)
      {
        if (labs(q) > 1000000L) return 0;
        for (i = 0; i < 3; i++) { B[k][i] -= q * B[j][i]; U[k][i] -= q * U[j][i]; }
        gs3(B, Bs, mu, D);
      }
    }
    if (D[k] >= (0.99 - mu[k][k-1]*mu[k][k-1]) * D[k-1])
    {
      k++;
    }
    else
    {
      for (i = 0; i < 3; i++)
      {
        double td = B[k][i]; B[k][i] = B[k-1][i]; B[k-1][i] = td;
        long tl = U[k][i]; U[k][i] = U[k-1][i]; U[k-1][i] = tl;
      }
      gs3(B, Bs, mu, D);
      if (k > 1) k--;
    }
  }
  return 1;
}

static GEN
col3_mul_I(const long I[3][3], long x, long y, long z)
{
  __int128 a = (__int128)I[0][0]*x + (__int128)I[1][0]*y + (__int128)I[2][0]*z;
  __int128 b = (__int128)I[0][1]*x + (__int128)I[1][1]*y + (__int128)I[2][1]*z;
  __int128 c = (__int128)I[0][2]*x + (__int128)I[1][2]*y + (__int128)I[2][2]*z;
  if ((__int128)(long)a != a || (__int128)(long)b != b || (__int128)(long)c != c) return NULL;
  return mkcol3(stoi((long)a), stoi((long)b), stoi((long)c));
}

static GEN
fast_minvec3(const fast3_ctx *ctx, GEN Igen)
{
  long I[3][3], U[3][3], i, j, k = 1;
  GEN L = cgetg(10, t_VEC), v;
  for (j = 0; j < 3; j++)
    for (i = 0; i < 3; i++)
    {
      GEN e = gcoeff(Igen, i+1, j+1);
      if (lgefint(e) > 3) return NULL;
      I[j][i] = itos(e);
    }
  if (!lll3_double(ctx->G, I, U)) return NULL;
  for (j = 0; j < 3; j++)
  {
    v = col3_mul_I(I, U[j][0], U[j][1], U[j][2]);
    if (!v) return NULL;
    if (!ZV_isscalar(v)) gel(L, k++) = v;
  }
  for (j = 1; j < 3; j++)
    for (i = 0; i < j; i++)
    {
      v = col3_mul_I(I, U[j][0]+U[i][0], U[j][1]+U[i][1], U[j][2]+U[i][2]);
      if (!v) return NULL;
      if (!ZV_isscalar(v)) gel(L, k++) = v;
      v = col3_mul_I(I, U[j][0]-U[i][0], U[j][1]-U[i][1], U[j][2]-U[i][2]);
      if (!v) return NULL;
      if (!ZV_isscalar(v)) gel(L, k++) = v;
    }
  setlg(L, k);
  return L;
}

static int
fast_SPLIT_try(FB_t *F, GEN nf, const fast3_ctx *ctx, GEN I, GEN NI, FACT *fact)
{
  pari_sp av = avma;
  GEN L = fast_minvec3(ctx, I);
  long k, l;
  double p = gtodouble(NI);
  if (!L) { set_avma(av); return -1; }
  l = lg(L);
  for (k = 1; k < l; k++)
  {
    GEN m = gel(L, k);
    long m0 = itos(gel(m,1)), m1 = itos(gel(m,2)), m2 = itos(gel(m,3));
    double s1 = m0*ctx->emb_re[0] + m1*ctx->emb_re[1] + m2*ctx->emb_re[2];
    double sr = m0*ctx->emb_im1[0] + m1*ctx->emb_im1[1] + m2*ctx->emb_im1[2];
    double si = m0*ctx->emb_im2[0] + m1*ctx->emb_im2[1] + m2*ctx->emb_im2[2];
    double nrm = fabs(s1) * (sr*sr + si*si) / p;
    if (nrm > 1.5e8) continue;
    if (factorgen(F, nf, I, NI, m, fact)) return 1;
  }
  set_avma(av);
  return 0;
}

long
bench_class_fastlll(GEN bnf, GEN Vext, GEN lower, GEN upper)
{
  pari_sp av0 = avma, av;
  GEN nf = bnf_get_nf(bnf), p, fb = gen_sort_shallow(Vext, (void*)&cmp_prime_ideal, cmp_nodata);
  ulong pmax = pr_get_smallp(veclast(fb)), checked = 0, splits = 0, fallbacks = 0;
  forprime_t S;
  FACT *fact;
  FB_t F;
  fast3_ctx c0, c1, c2;
  fast3_init(&c0, nf, nf_get_roundG(nf));
  fast3_init(&c1, nf, nf_get_Gtwist1(nf, 1));
  fast3_init(&c2, nf, nf_get_Gtwist1(nf, 2));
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
      GEN P = gel(vP,j), hnfP;
      int rc;
      if (abscmpiu(p, pmax) <= 0 && tablesearch(fb, P, &cmp_prime_ideal)) continue;
      splits++;
      hnfP = pr_hnf(nf, P);
      rc = fast_SPLIT_try(&F, nf, &c0, hnfP, p, fact);
      if (rc == 1) continue;
      rc = fast_SPLIT_try(&F, nf, &c1, hnfP, p, fact);
      if (rc == 1) continue;
      rc = fast_SPLIT_try(&F, nf, &c2, hnfP, p, fact);
      if (rc == 1) continue;
      fallbacks++;
      (void)SPLIT(&F, nf, hnfP, Vext, fact);
    }
  }
  set_avma(av0);
  pari_printf("FASTLLL checked=%lu splits=%lu fallbacks=%lu\n", checked, splits, fallbacks);
  return (long)checked;
}

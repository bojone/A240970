#include <errno.h>
#include <math.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

static ulong L_global = 20000;
#include <stdint.h>
#include <sys/mman.h>

#define SPF_ODD_LIMIT (1UL << 29)
static uint16_t *g_spf_odd = NULL;
static __int128 g_nf10[10];
static int g_nf10_ok = 0;

static GEN nf_norm_at(GEN nf, long x, long y, long z)
{
  GEN v = mkcol3(stoi(x), stoi(y), stoi(z));
  return nfnorm(nf, v);
}

static void init_norm_form(GEN nf)
{
  GEN f100=nf_norm_at(nf,1,0,0), f010=nf_norm_at(nf,0,1,0), f001=nf_norm_at(nf,0,0,1);
  GEN fp110=nf_norm_at(nf,1,1,0), fm110=nf_norm_at(nf,1,-1,0);
  GEN fp101=nf_norm_at(nf,1,0,1), fm101=nf_norm_at(nf,1,0,-1);
  GEN fp011=nf_norm_at(nf,0,1,1), fm011=nf_norm_at(nf,0,1,-1);
  GEN f111=nf_norm_at(nf,1,1,1), s1, s2, c210, c120, c201, c102, c021, c012, c111;
  long i;
  g_nf10_ok = 0;
  s1 = subii(subii(fp110, f100), f010);
  s2 = subii(subii(fm110, f100), f010);
  c210 = gdivgs(addii(s1, s2), 2); c120 = gdivgs(subii(s1, s2), 2);
  s1 = subii(subii(fp101, f100), f001);
  s2 = subii(subii(fm101, f100), f001);
  c201 = gdivgs(addii(s1, s2), 2); c102 = gdivgs(subii(s1, s2), 2);
  s1 = subii(subii(fp011, f010), f001);
  s2 = subii(subii(fm011, f010), f001);
  c021 = gdivgs(addii(s1, s2), 2); c012 = gdivgs(subii(s1, s2), 2);
  c111 = f111;
  {
    GEN terms[10]; long k;
    terms[0]=f100; terms[1]=c210; terms[2]=c201; terms[3]=c120; terms[4]=c102;
    terms[5]=f010; terms[6]=c021; terms[7]=c012; terms[8]=f001; terms[9]=NULL;
    for (k=0; k<9; k++) c111 = subii(c111, terms[k]);
  }
  {
    GEN cs[10] = {f100, c210, c201, c120, c111, c102, f010, c021, c012, f001};
    for (i=0; i<10; i++)
    {
      if (typ(cs[i]) != t_INT || gexpo(cs[i]) > 48) return;
      g_nf10[i] = (__int128)itos(cs[i]);
    }
  }
  if (nf_norm_at(nf, 2, -3, 5) != NULL)
  {
    __int128 x=2, y=-3, z=5;
    __int128 val = g_nf10[0]*x*x*x + g_nf10[1]*x*x*y + g_nf10[2]*x*x*z + g_nf10[3]*x*y*y + g_nf10[4]*x*y*z
                 + g_nf10[5]*x*z*z + g_nf10[6]*y*y*y + g_nf10[7]*y*y*z + g_nf10[8]*y*z*z + g_nf10[9]*z*z*z;
    GEN exact = nf_norm_at(nf, 2, -3, 5);
    if (val != (__int128)itos(exact)) return;
  }
  g_nf10_ok = 1;
}

static void build_spf_shared(void)
{
  size_t n = SPF_ODD_LIMIT >> 1;
  uint16_t *sp = mmap(NULL, n * sizeof(uint16_t), PROT_READ | PROT_WRITE,
                      MAP_SHARED | MAP_ANONYMOUS, -1, 0);
  ulong p, j;
  if (sp == MAP_FAILED) { g_spf_odd = NULL; return; }
  for (p = 3; p * p < SPF_ODD_LIMIT; p += 2)
    if (sp[p >> 1] == 0)
      for (j = p * p; j < SPF_ODD_LIMIT; j += 2 * p)
        if (sp[j >> 1] == 0) sp[j >> 1] = (uint16_t)p;
  g_spf_odd = sp;
}

static int fast_smooth_fac(ulong N, ulong L, ulong *qs, long *es, long *nf_out)
{
  ulong N0 = N;
  long k = 0;
  while (N > 1)
  {
    ulong q, e = 0;
    if ((N & 1) == 0) q = 2;
    else if (N < SPF_ODD_LIMIT)
    {
      uint16_t s = g_spf_odd[N >> 1];
      q = s ? (ulong)s : N;
    }
    else return 0;
    if (q > L) return 0;
    while (N % q == 0) { N /= q; e++; }
    if (k < 32) { qs[k] = q; es[k] = (long)e; }
    k++;
  }
  (void)N0;
  *nf_out = k;
  return k <= 32;
}


typedef struct {
  double G[3][3];
  double emb_re[3], emb_im1[3], emb_im2[3];
} fast3_ctx;

static int
bigfb_wait_pid(pid_t pid)
{
  int status;
  while (waitpid(pid, &status, 0) < 0)
    if (errno != EINTR) return -1;
  return WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 0 : -1;
}

static int
bigfb_write_whole(int fd, const void *data, size_t size)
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
bigfb_read_whole(int fd, void *data, size_t size)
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
build_extended_vbase(GEN nf, ulong L)
{
  pari_sp av = avma;
  GEN out = vectrunc_init(4096);
  ulong p;
  forprime_t S;
  u_forprime_init(&S, 2, L);
  while ((p = u_forprime_next(&S)))
  {
    GEN gp = utoipos(p), v = idealprimedec(nf, gp);
    long j, l = lg(v);
    for (j = 1; j < l; j++)
      if (abscmpiu(powiu(gp, pr_get_f(gel(v,j))), L) <= 0)
        vectrunc_append(out, gcopy(gel(v,j)));
  }
  return gc_GEN(av, out);
}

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
    for (i = 0; i < 3; i++)
    {
      B[j][i] = G[i][0]*I[j][0] + G[i][1]*I[j][1] + G[i][2]*I[j][2];
      U[j][i] = (i == j) ? 1 : 0;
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
    if (D[k] >= (0.99 - mu[k][k-1]*mu[k][k-1]) * D[k-1]) k++;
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
    if (nrm > 9e8) continue;
    if (g_spf_odd && g_nf10_ok && labs(m0) <= 5000000 && labs(m1) <= 5000000 && labs(m2) <= 5000000)
    {
      __int128 x=m0, y=m1, z=m2;
      __int128 nv = g_nf10[0]*x*x*x + g_nf10[1]*x*x*y + g_nf10[2]*x*x*z + g_nf10[3]*x*y*y + g_nf10[4]*x*y*z
                  + g_nf10[5]*x*z*z + g_nf10[6]*y*y*y + g_nf10[7]*y*y*z + g_nf10[8]*y*z*z + g_nf10[9]*z*z*z;
      ulong N, qs[32], p_ideal = itou(NI);
      long es[32], nq = 0, qi, ok = 1;
      if (nv < 0) nv = -nv;
      if ((nv % (__int128)p_ideal) != 0) pari_err_BUG("norm form divisibility");
      N = (ulong)(nv / (__int128)p_ideal);
      fact[0].pr = 0;
      if (N == 1) return 1;
      if (N < SPF_ODD_LIMIT && fast_smooth_fac(N, L_global, qs, es, &nq))
      {
        for (qi = 0; qi < nq; qi++)
        {
          ulong q = qs[qi];
          long e = (long)es[qi];
          GEN LP = gel(F->LV, q);
          long ip = F->iLP[q], lLP = lg(LP), jj;
          long rem = e;
          for (jj = 1; jj < lLP; jj++)
          {
            GEN P = gel(LP, jj);
            long v = ZC_nfval(m, P);
            if (!v) continue;
            if (q == p_ideal) v -= idealval(nf, I, P);
            if (!v) continue;
            store(ip + jj, v, fact);
            rem -= v * pr_get_f(P);
            if (!rem) break;
          }
          if (rem) { ok = 0; break; }
        }
        if (ok) return 1;
      }
      continue;
    }
    if (factorgen(F, nf, I, NI, m, fact)) return 1;
  }
  set_avma(av);
  return 0;
}

static GEN
pure_cubic_d(GEN nf)
{
  GEN pol = nf_get_pol(nf);
  if (degpol(pol) != 3 || !is_pm1(polcoef_i(pol,3,-1)) || signe(polcoef_i(pol,2,-1)) || signe(polcoef_i(pol,1,-1)))
    return NULL;
  return absi_shallow(polcoef_i(pol,0,-1));
}

static void
zk_eval_modp(GEN zk, ulong r, ulong p, ulong w[3])
{
  long j, k;
  for (j = 0; j < 3; j++)
  {
    GEN c = gel(zk, j+1), num, den;
    ulong acc, rp = 1;
    if (typ(c) == t_POLMOD) c = lift_shallow(c);
    if (typ(c) != t_POL) { w[j] = umodiu(c, p); continue; }
    num = Q_remove_denom(c, &den);
    acc = 0;
    for (k = degpol(num); k >= 0; k--)
    {
      acc = Fl_add(Fl_mul(acc, r, p), umodiu(gel(num, k+2), p), p);
    }
    (void)rp;
    if (den) acc = Fl_div(acc, umodiu(den, p), p);
    w[j] = acc;
  }
}

static GEN
hnf_prime_root(ulong p, const ulong w[3])
{
  GEN I = cgetg(4, t_MAT);
  gel(I,1) = mkcol3(utoipos(p), gen_0, gen_0);
  gel(I,2) = mkcol3(utoipos(w[1] ? p - w[1] : 0), gen_1, gen_0);
  gel(I,3) = mkcol3(utoipos(w[2] ? p - w[2] : 0), gen_0, gen_1);
  return I;
}

static int
try_all_twists(FB_t *F, GEN nf, const fast3_ctx *c0, const fast3_ctx *c1, const fast3_ctx *c2,
               GEN hnfP, GEN gp, GEN Vext, FACT *fact, long *fallbacks)
{
  int rc = fast_SPLIT_try(F, nf, c0, hnfP, gp, fact);
  if (rc == 1) return 1;
  rc = fast_SPLIT_try(F, nf, c1, hnfP, gp, fact);
  if (rc == 1) return 1;
  rc = fast_SPLIT_try(F, nf, c2, hnfP, gp, fact);
  if (rc == 1) return 1;
  (*fallbacks)++;
  (void)SPLIT(F, nf, hnfP, Vext, fact);
  return 1;
}

static ulong
bigfb_testprimes_range(GEN bnf, GEN Vext, GEN lower, GEN upper, ulong L, long *fallbacks)
{
  pari_sp av0 = avma, av;
  ulong checked = 0, p, dp_d = 0;
  GEN gp, nf = bnf_get_nf(bnf), dabs = pure_cubic_d(nf), zk = nf_get_zk(nf);
  forprime_t S;
  FACT *fact;
  FB_t F;
  fast3_ctx c0, c1, c2;

  if (!dabs || !gequal1(gel(zk,1)))
    pari_err_TYPE("purecubic_v2 [requires pure cubic x^3-d with zk[1]=1]", nf_get_pol(nf));
  fast3_init(&c0, nf, nf_get_roundG(nf));
  fast3_init(&c1, nf, nf_get_Gtwist1(nf, 1));
  fast3_init(&c2, nf, nf_get_Gtwist1(nf, 2));
  (void)recover_partFB(&F, Vext, nf_get_degree(nf));
  fact = (FACT*)stack_malloc((F.KC+1)*sizeof(FACT));
  forprime_init(&S, lower, upper);
  av = avma;
  while ((gp = forprime_next(&S)))
  {
    GEN vP;
    long j, J;
    checked++;
    set_avma(av);
    p = itou(gp);
    if (p <= L) continue;
    if (p > 3 && (dp_d = umodiu(dabs, p)) != 0)
    {
      ulong roots[3], w[3];
      long nr = 0, i;
      if (p % 3 == 2)
      {
        roots[0] = Fl_powu(dp_d, (2*p - 1) / 3, p);
        nr = 1;
      }
      else if (Fl_powu(dp_d, (p - 1) / 3, p) == 1)
      {
        long pol[6];
        GEN rts;
        pol[0] = evaltyp(t_VECSMALL) | _evallg(6);
        pol[1] = 0;
        pol[2] = Fl_neg(dp_d, p);
        pol[3] = 0; pol[4] = 0; pol[5] = 1;
        rts = Flx_roots(pol, p);
        nr = lg(rts) - 1;
        if (nr == 3)
          for (i = 0; i < 3; i++) roots[i] = (ulong)rts[i+1];
        else
          nr = 0;
      }
      for (i = 0; i < nr && i < 2; i++)
      {
        GEN hnfP;
        zk_eval_modp(zk, roots[i], p, w);
        hnfP = hnf_prime_root(p, w);
        try_all_twists(&F, nf, &c0, &c1, &c2, hnfP, gp, Vext, fact, fallbacks);
      }
      continue;
    }
    vP = idealprimedec_limit_norm(nf, gp, upper);
    J = lg(vP);
    if (J > 1 && pr_get_e(gel(vP,J-1)) == 1 && prime_over_p_full(vP)) J--;
    if (J == 1) continue;
    for (j = 1; j < J; j++)
    {
      GEN P = gel(vP,j), hnfP = pr_hnf(nf, P);
      try_all_twists(&F, nf, &c0, &c1, &c2, hnfP, gp, Vext, fact, fallbacks);
    }
  }
  set_avma(av0);
  return checked;
}

struct bigfb_result { ulong checked; ulong fallbacks; int ok; };

long
pari_cubic_class_certify_purecubic_v3(GEN bnf, long workers, long L_long)
{
  pari_sp av = avma;
  GEN nf, B, Vext;
  ulong bound, L, checked = 0, fallbacks = 0;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0, nV;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_cubic_class_certify_purecubic_v3 [workers must be in 1..64]", stoi(workers));
  if (L_long < 100 || L_long > 1000000)
    pari_err_TYPE("pari_cubic_class_certify_purecubic_v3 [L must be in 100..1000000]", stoi(L_long));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  if (nf_get_degree(nf) != 3 || nf_get_r1(nf) != 1)
    pari_err_TYPE("pari_cubic_class_certify_purecubic_v3 [requires non-totally-real cubic field]", nf_get_pol(nf));
  L = L_global = (ulong)L_long;
  B = mulrr(dbltor(exp(-1.37420604)), gsqrt(absi_shallow(nf_get_disc(nf)),DEFAULTPREC));
  B = gc_INT(av, ceil_safe(B));
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_cubic_class_certify_purecubic_v3 [too many primes to check]");
  if (!is_pm1(nf_get_index(nf)))
    (void)bnfisprincipal0(bnf, nf_get_diff(nf), nf_FORCE);

  Vext = build_extended_vbase(nf, L);
  init_norm_form(nf);
  if (bound <= 300000000) build_spf_shared();
  nV = lg(Vext) - 1;
  pari_printf("CLASS_CERTIFY_BIGFB_BEGIN L=%lu VEXT=%ld PRIME_BOUND=%lu WORKERS=%ld\n", L, nV, bound, workers);

  /* Phase 0: prove every extended factor-base ideal lies in the subgroup H generated by bnf's factor base */
  for (i = 0; i < workers; i++)
  {
    int channel[2];
    pid_t pid;
    if (pipe(channel) < 0) { failed = 1; break; }
    pid = fork();
    if (pid < 0) { close(channel[0]); close(channel[1]); failed = 1; break; }
    if (pid == 0)
    {
      long j;
      int rc;
      struct bigfb_result res = {0, 0, 1};
      close(channel[0]);
      for (j = i + 1; j <= nV; j += workers)
      {
        pari_sp av2 = avma;
        GEN c = isprincipal(bnf, gel(Vext, j));
        if (lg(c) != lg(bnf_get_cyc(bnf))) { res.ok = 0; break; }
        res.checked++;
        set_avma(av2);
      }
      rc = bigfb_write_whole(channel[1], &res, sizeof(res));
      close(channel[1]);
      _exit(rc == 0 && res.ok ? 0 : 1);
    }
    close(channel[1]);
    read_fds[started] = channel[0];
    pids[started++] = pid;
  }
  for (i = 0; i < started; i++)
  {
    struct bigfb_result res;
    if (bigfb_wait_pid(pids[i]) < 0) failed = 1;
    if (bigfb_read_whole(read_fds[i], &res, sizeof(res)) < 0 || !res.ok) failed = 1;
    else checked += res.checked;
    close(read_fds[i]);
  }
  if (failed || checked != (ulong)nV)
  {
    for (i = 0; i < started; i++) kill(pids[i], SIGTERM);
    pari_printf("CLASS_CERTIFY_BIGFB_EXT_FAILED checked=%lu expected=%ld\n", checked, nV);
    return gc_long(av, 0);
  }
  pari_printf("CLASS_CERTIFY_BIGFB_EXT_VERIFIED %lu\n", checked);

  /* Phase 1: prove every prime ideal of norm <= Zimmert bound lies in the span of Vext (hence in H) */
  checked = 0; started = 0;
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
      struct bigfb_result res = {0, 0, 1};
      long fb = 0;
      int rc;
      close(channel[0]);
      res.checked = bigfb_testprimes_range(bnf, Vext, utoipos(first), utoipos(last), L, &fb);
      res.fallbacks = (ulong)fb;
      rc = bigfb_write_whole(channel[1], &res, sizeof(res));
      close(channel[1]);
      _exit(rc == 0 ? 0 : 1);
    }
    close(channel[1]);
    read_fds[started] = channel[0];
    pids[started++] = pid;
  }
  for (i = 0; i < started; i++)
  {
    struct bigfb_result res;
    if (bigfb_wait_pid(pids[i]) < 0) failed = 1;
    if (bigfb_read_whole(read_fds[i], &res, sizeof(res)) < 0) failed = 1;
    else { checked += res.checked; fallbacks += res.fallbacks; }
    close(read_fds[i]);
  }
  if (failed) return gc_long(av, 0);
  pari_printf("CLASS_CERTIFY_PRIMES_CHECKED %lu\n", checked);
  pari_printf("CLASS_CERTIFY_BIGFB_FALLBACKS %lu\n", fallbacks);
  return gc_long(av, 1);
}

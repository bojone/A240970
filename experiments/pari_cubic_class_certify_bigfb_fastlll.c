#include <errno.h>
#include <math.h>
#include <signal.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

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
    if (nrm > 1.5e8) continue;
    if (factorgen(F, nf, I, NI, m, fact)) return 1;
  }
  set_avma(av);
  return 0;
}

static ulong
bigfb_testprimes_range(GEN bnf, GEN Vext, GEN lower, GEN upper, long *fallbacks)
{
  pari_sp av0 = avma, av;
  ulong checked = 0;
  GEN p, nf = bnf_get_nf(bnf);
  GEN fb = gen_sort_shallow(Vext, (void*)&cmp_prime_ideal, cmp_nodata);
  ulong pmax = pr_get_smallp(veclast(fb));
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
      hnfP = pr_hnf(nf, P);
      rc = fast_SPLIT_try(&F, nf, &c0, hnfP, p, fact);
      if (rc == 1) continue;
      rc = fast_SPLIT_try(&F, nf, &c1, hnfP, p, fact);
      if (rc == 1) continue;
      rc = fast_SPLIT_try(&F, nf, &c2, hnfP, p, fact);
      if (rc == 1) continue;
      (*fallbacks)++;
      (void)SPLIT(&F, nf, hnfP, Vext, fact);
    }
  }
  set_avma(av0);
  return checked;
}

struct bigfb_result { ulong checked; ulong fallbacks; int ok; };

long
pari_cubic_class_certify_bigfb_fastlll(GEN bnf, long workers, long L_long)
{
  pari_sp av = avma;
  GEN nf, B, Vext;
  ulong bound, L, checked = 0, fallbacks = 0;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0, nV;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_cubic_class_certify_bigfb_fastlll [workers must be in 1..64]", stoi(workers));
  if (L_long < 100 || L_long > 1000000)
    pari_err_TYPE("pari_cubic_class_certify_bigfb_fastlll [L must be in 100..1000000]", stoi(L_long));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  if (nf_get_degree(nf) != 3 || nf_get_r1(nf) != 1)
    pari_err_TYPE("pari_cubic_class_certify_bigfb_fastlll [requires non-totally-real cubic field]", nf_get_pol(nf));
  L = (ulong)L_long;
  B = mulrr(dbltor(exp(-1.37420604)), gsqrt(absi_shallow(nf_get_disc(nf)),DEFAULTPREC));
  B = gc_INT(av, ceil_safe(B));
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_cubic_class_certify_bigfb_fastlll [too many primes to check]");
  if (!is_pm1(nf_get_index(nf)))
    (void)bnfisprincipal0(bnf, nf_get_diff(nf), nf_FORCE);

  Vext = build_extended_vbase(nf, L);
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
      res.checked = bigfb_testprimes_range(bnf, Vext, utoipos(first), utoipos(last), &fb);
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

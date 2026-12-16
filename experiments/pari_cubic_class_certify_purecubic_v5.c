#include <errno.h>
#include <math.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include "../../pari-2.19.0-gmp/src/basemath/buch2.c"

typedef struct {
  __int128 c[10];
  __int128 denom;
  int ok;
  ulong znum[3][3];
  long zdeg[3];
  ulong zden[3];
  int zk_fast_ok;
} v5_field_ctx;

typedef struct {
  double G[3][3];
} fast3_ctx;

typedef struct {
  FB_t F;
  ulong *primes;
  long nprimes;
  uint8_t *present;
  ulong L;
} v5_fb_ctx;

static GEN
v5_norm_at(GEN nf, long x, long y, long z)
{
  return nfnorm(nf, mkcol3(stoi(x), stoi(y), stoi(z)));
}

static void
v5_init_field(v5_field_ctx *ctx, GEN nf)
{
  pari_sp av = avma;
  GEN zk = nf_get_zk(nf);
  GEN f300 = v5_norm_at(nf, 1, 0, 0), f030 = v5_norm_at(nf, 0, 1, 0), f003 = v5_norm_at(nf, 0, 0, 1);
  GEN fp110 = v5_norm_at(nf, 1, 1, 0), fm110 = v5_norm_at(nf, 1, -1, 0);
  GEN fp101 = v5_norm_at(nf, 1, 0, 1), fm101 = v5_norm_at(nf, 1, 0, -1);
  GEN fp011 = v5_norm_at(nf, 0, 1, 1), fm011 = v5_norm_at(nf, 0, 1, -1);
  GEN f111 = v5_norm_at(nf, 1, 1, 1), s1, s2;
  GEN cs[10];
  long i, j, k;
  __int128 t1 = 3, t2 = -5, t3 = 7, val;
  __int128 u1 = -2, u2 = 3, u3 = 2, val2;
  GEN exact, exact2;

  ctx->ok = 0;
  ctx->zk_fast_ok = 0;

  s1 = subii(subii(fp110, f300), f030);
  s2 = addii(subii(fm110, f300), f030);
  cs[1] = gdivgs(subii(s1, s2), 2); /* c210: x^2 y */
  cs[3] = gdivgs(addii(s1, s2), 2); /* c120: x y^2 */

  s1 = subii(subii(fp101, f300), f003);
  s2 = addii(subii(fm101, f300), f003);
  cs[2] = gdivgs(subii(s1, s2), 2); /* c201: x^2 z */
  cs[5] = gdivgs(addii(s1, s2), 2); /* c102: x z^2 */

  s1 = subii(subii(fp011, f030), f003);
  s2 = addii(subii(fm011, f030), f003);
  cs[7] = gdivgs(subii(s1, s2), 2); /* c021: y^2 z */
  cs[8] = gdivgs(addii(s1, s2), 2); /* c012: y z^2 */

  cs[0] = f300;
  cs[6] = f030;
  cs[9] = f003;
  cs[4] = f111;
  for (i = 0; i < 10; i++)
    if (i != 4) cs[4] = subii(cs[4], cs[i]);

  {
    GEN lcm_den = gen_1;
    for (i = 0; i < 10; i++)
    {
      GEN di = (typ(cs[i]) == t_FRAC) ? gel(cs[i], 2) : gen_1;
      if (typ(cs[i]) != t_INT && typ(cs[i]) != t_FRAC) { set_avma(av); return; }
      lcm_den = glcm(lcm_den, di);
    }
    if (!equaliu(lcm_den, 1) && !equaliu(lcm_den, 3) && !equaliu(lcm_den, 9)) { set_avma(av); return; }
    ctx->denom = (__int128)itou(lcm_den);
    for (i = 0; i < 10; i++)
    {
      GEN ci = gmul(cs[i], lcm_den);
      if (typ(ci) != t_INT || gexpo(ci) > 50) { set_avma(av); return; }
      ctx->c[i] = (__int128)itos(ci);
    }
  }
  val = ctx->c[0]*t1*t1*t1 + ctx->c[1]*t1*t1*t2 + ctx->c[2]*t1*t1*t3 + ctx->c[3]*t1*t2*t2
      + ctx->c[4]*t1*t2*t3 + ctx->c[5]*t1*t3*t3 + ctx->c[6]*t2*t2*t2 + ctx->c[7]*t2*t2*t3
      + ctx->c[8]*t2*t3*t3 + ctx->c[9]*t3*t3*t3;
  exact = mulii(v5_norm_at(nf, 3, -5, 7), stoi((long)ctx->denom));
  if (typ(exact) != t_INT || gexpo(exact) > 62 || val != (__int128)itos(exact)) { set_avma(av); return; }
  val2 = ctx->c[0]*u1*u1*u1 + ctx->c[1]*u1*u1*u2 + ctx->c[2]*u1*u1*u3 + ctx->c[3]*u1*u2*u2
       + ctx->c[4]*u1*u2*u3 + ctx->c[5]*u1*u3*u3 + ctx->c[6]*u2*u2*u2 + ctx->c[7]*u2*u2*u3
       + ctx->c[8]*u2*u3*u3 + ctx->c[9]*u3*u3*u3;
  exact2 = mulii(v5_norm_at(nf, -2, 3, 2), stoi((long)ctx->denom));
  if (typ(exact2) != t_INT || gexpo(exact2) > 62 || val2 != (__int128)itos(exact2)) { set_avma(av); return; }
  ctx->ok = 1;

  for (j = 0; j < 3; j++)
  {
    GEN c = gel(zk, j + 1), num, den;
    if (typ(c) == t_POLMOD) c = lift_shallow(c);
    if (typ(c) == t_INT)
    {
      ctx->zdeg[j] = 0;
      ctx->znum[j][0] = itou(c);
      ctx->zden[j] = 1;
      continue;
    }
    if (typ(c) != t_POL) return;
    num = Q_remove_denom(c, &den);
    if (den && (!is_pm1(den) && !equaliu(den, 2) && !equaliu(den, 3) && !equaliu(den, 6))) return;
    ctx->zden[j] = den ? itou(den) : 1;
    ctx->zdeg[j] = degpol(num);
    if (ctx->zdeg[j] > 2) return;
    for (k = 0; k < 3; k++)
    {
      GEN coef = (k <= ctx->zdeg[j]) ? gel(num, k + 2) : gen_0;
      if (typ(coef) != t_INT || lgefint(coef) > 3) return;
      ctx->znum[j][k] = (ulong)itos(coef);
    }
  }
  ctx->zk_fast_ok = 1;
  set_avma(av);
}

static void
v5_init_fb(v5_fb_ctx *fb, GEN Vext, long N, ulong L)
{
  long i;
  fb->L = L;
  (void)recover_partFB(&fb->F, Vext, N);
  fb->primes = (ulong*)malloc((fb->F.KCZ + 1) * sizeof(ulong));
  fb->nprimes = fb->F.KCZ;
  for (i = 1; i <= fb->F.KCZ; i++) fb->primes[i - 1] = (ulong)fb->F.FB[i];
  fb->present = (uint8_t*)calloc(L + 2, 1);
  for (i = 1; i <= fb->F.KCZ; i++)
  {
    ulong p = (ulong)fb->F.FB[i];
    if (p <= L) fb->present[p] = 1;
  }
}

static void
v5_free_fb(v5_fb_ctx *fb)
{
  free(fb->primes);
  free(fb->present);
}

static int
v5_try_vec(const v5_field_ctx *fc, const v5_fb_ctx *fb, GEN nf, GEN I, ulong p,
           long m0, long m1, long m2, FACT *fact)
{
  __int128 x = m0, y = m1, z = m2, nv;
  ulong rem, facs_q[16];
  long facs_e[16], nfacs = 0, i;
  GEN m;
  FB_t *F = (FB_t*)&fb->F;

  nv = fc->c[0]*x*x*x + fc->c[1]*x*x*y + fc->c[2]*x*x*z + fc->c[3]*x*y*y + fc->c[4]*x*y*z
     + fc->c[5]*x*z*z + fc->c[6]*y*y*y + fc->c[7]*y*y*z + fc->c[8]*y*z*z + fc->c[9]*z*z*z;
  if (nv < 0) nv = -nv;
  if (fc->denom != 1)
  {
    if ((nv % fc->denom) != 0) return -1;
    nv /= fc->denom;
  }
  if (nv == 0 || (nv % (__int128)p) != 0) return -1;
  nv /= (__int128)p;
  if (nv > (__int128)1200000000UL) return 0;
  rem = (ulong)nv;
  fact[0].pr = 0;
  if (rem == 1) return 1;

  for (i = 0; i < fb->nprimes; i++)
  {
    ulong q = fb->primes[i];
    if (q * q > rem) break;
    if (rem % q == 0)
    {
      long k = 0;
      do { rem /= q; k++; } while (rem % q == 0);
      if (nfacs >= 16) return -1;
      facs_q[nfacs] = q;
      facs_e[nfacs++] = k;
    }
  }
  if (rem > 1)
  {
    if (rem <= fb->L && fb->present[rem])
    {
      if (nfacs >= 16) return -1;
      facs_q[nfacs] = rem;
      facs_e[nfacs++] = 1;
    }
    else
      return 0;
  }

  m = mkcol3(stoi(m0), stoi(m1), stoi(m2));
  for (i = 0; i < nfacs; i++)
  {
    ulong q = facs_q[i];
    long k = facs_e[i], j, lLP;
    GEN LP;
    long ip;
    if (q > (ulong)(lg(F->LV) - 1)) return -1;
    LP = gel(F->LV, q);
    if (typ(LP) != t_VEC) return -1;
    ip = F->iLP[q];
    lLP = lg(LP);
    for (j = 1; j < lLP; j++)
    {
      GEN P = gel(LP, j);
      long v = ZC_nfval(m, P);
      if (!v) continue;
      if (q == p && I) v -= idealval(nf, I, P);
      if (!v) continue;
      store(ip + j, v, fact);
      k -= v * pr_get_f(P);
      if (!k) break;
    }
    if (k) return 0;
  }
  return 1;
}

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
fast3_init(fast3_ctx *ctx, GEN G)
{
  long i, j;
  for (i = 0; i < 3; i++)
    for (j = 0; j < 3; j++)
      ctx->G[i][j] = gtodouble(gcoeff(G, i+1, j+1));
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

static int
v5_try_comb(const v5_field_ctx *fc, const v5_fb_ctx *fb, GEN nf, GEN Igen, ulong p,
            const long I[3][3], long x, long y, long z, FACT *fact)
{
  __int128 a = (__int128)I[0][0]*x + (__int128)I[1][0]*y + (__int128)I[2][0]*z;
  __int128 b = (__int128)I[0][1]*x + (__int128)I[1][1]*y + (__int128)I[2][1]*z;
  __int128 c = (__int128)I[0][2]*x + (__int128)I[1][2]*y + (__int128)I[2][2]*z;
  if ((__int128)(long)a != a || (__int128)(long)b != b || (__int128)(long)c != c) return -1;
  if (labs((long)a) > 5000000L || labs((long)b) > 5000000L || labs((long)c) > 5000000L) return -1;
  if (b == 0 && c == 0) return 0;
  return v5_try_vec(fc, fb, nf, Igen, p, (long)a, (long)b, (long)c, fact);
}

static int
fast_SPLIT_try_v5(const v5_field_ctx *fc, const v5_fb_ctx *fb, GEN nf, const fast3_ctx *ctx,
                  const long I[3][3], GEN Igen, ulong p, FACT *fact)
{
  pari_sp av = avma;
  long U[3][3], i, j;
  if (!lll3_double(ctx->G, I, U)) return -1;
  for (j = 0; j < 3; j++)
  {
    int rc = v5_try_comb(fc, fb, nf, Igen, p, I, U[j][0], U[j][1], U[j][2], fact);
    if (rc != 0) { set_avma(av); return rc; }
  }
  for (j = 1; j < 3; j++)
    for (i = 0; i < j; i++)
    {
      int rc = v5_try_comb(fc, fb, nf, Igen, p, I, U[j][0]+U[i][0], U[j][1]+U[i][1], U[j][2]+U[i][2], fact);
      if (rc != 0) { set_avma(av); return rc; }
      rc = v5_try_comb(fc, fb, nf, Igen, p, I, U[j][0]-U[i][0], U[j][1]-U[i][1], U[j][2]-U[i][2], fact);
      if (rc != 0) { set_avma(av); return rc; }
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
v5_zk_eval_modp(const v5_field_ctx *fc, ulong r, ulong p, ulong w[3])
{
  long j, k;
  w[0] = 1;
  for (j = 1; j < 3; j++)
  {
    ulong acc = 0;
    for (k = fc->zdeg[j]; k >= 0; k--)
      {
        long sv = (long)fc->znum[j][k];
        ulong cv = (sv >= 0) ? ((ulong)sv % p) : (p - ((ulong)(-sv) % p)) % p;
        acc = Fl_add(Fl_mul(acc, r, p), cv, p);
      }
    if (fc->zden[j] != 1) acc = Fl_div(acc, fc->zden[j] % p, p);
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
v5_twists_fast(const v5_field_ctx *fc, const v5_fb_ctx *fb, GEN nf,
               const fast3_ctx *c0, const fast3_ctx *c1, const fast3_ctx *c2,
               const long I[3][3], GEN Igen, ulong p, FACT *fact)
{
  int rc = fast_SPLIT_try_v5(fc, fb, nf, c0, I, Igen, p, fact);
  if (rc != 0) return rc;
  rc = fast_SPLIT_try_v5(fc, fb, nf, c1, I, Igen, p, fact);
  if (rc != 0) return rc;
  rc = fast_SPLIT_try_v5(fc, fb, nf, c2, I, Igen, p, fact);
  if (rc != 0) return rc;
  return 0;
}

static int
v5_twists_gen(const v5_field_ctx *fc, const v5_fb_ctx *fb, GEN nf,
              const fast3_ctx *c0, const fast3_ctx *c1, const fast3_ctx *c2,
              GEN hnfP, GEN gp, FACT *fact, int *use_fallback)
{
  long I[3][3], i, j;
  ulong p = itou(gp);
  for (j = 0; j < 3; j++)
    for (i = 0; i < 3; i++)
    {
      GEN e = gcoeff(hnfP, i+1, j+1);
      if (lgefint(e) > 3) { *use_fallback = 1; return 0; }
      I[j][i] = itos(e);
    }
  {
    int rc = v5_twists_fast(fc, fb, nf, c0, c1, c2, I, hnfP, p, fact);
    if (rc == 1) return 1;
    if (rc < 0) { *use_fallback = 1; return 0; }
  }
  *use_fallback = 1;
  return 0;
}

static ulong
bigfb_testprimes_range(GEN bnf, GEN Vext, GEN lower, GEN upper, ulong L, long *fallbacks)
{
  pari_sp av0 = avma, av;
  ulong checked = 0, p, dp_d = 0;
  GEN gp, nf = bnf_get_nf(bnf), dabs = pure_cubic_d(nf), zk = nf_get_zk(nf);
  forprime_t S;
  FACT *fact;
  fast3_ctx c0, c1, c2;
  v5_field_ctx fc;
  v5_fb_ctx fb;

  if (!dabs || !gequal1(gel(zk,1)))
    pari_err_TYPE("purecubic_v5 [requires pure cubic x^3-d with zk[1]=1]", nf_get_pol(nf));
  v5_init_field(&fc, nf);
  fast3_init(&c0, nf_get_roundG(nf));
  fast3_init(&c1, nf_get_Gtwist1(nf, 1));
  fast3_init(&c2, nf_get_Gtwist1(nf, 2));
  v5_init_fb(&fb, Vext, nf_get_degree(nf), L);
  fact = (FACT*)stack_malloc((fb.F.KC+1)*sizeof(FACT));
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
    if (fc.ok && fc.zk_fast_ok && p > 3 && (dp_d = umodiu(dabs, p)) != 0)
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
        long I[3][3];
        int rc;
        I[0][0] = (long)p; I[0][1] = 0; I[0][2] = 0;
        v5_zk_eval_modp(&fc, roots[i], p, w);
        I[1][0] = w[1] ? (long)(p - w[1]) : 0; I[1][1] = 1; I[1][2] = 0;
        I[2][0] = w[2] ? (long)(p - w[2]) : 0; I[2][1] = 0; I[2][2] = 1;
        rc = v5_twists_fast(&fc, &fb, nf, &c0, &c1, &c2, I, NULL, p, fact);
        if (rc == 1) continue;
        if (rc == 0) (*fallbacks)++;
        {
          GEN hnfP = hnf_prime_root(p, w);
          (void)SPLIT(&fb.F, nf, hnfP, Vext, fact);
        }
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
      int use_fb = 0;
      if (fc.ok && v5_twists_gen(&fc, &fb, nf, &c0, &c1, &c2, hnfP, gp, fact, &use_fb)) continue;
      if (!use_fb) (*fallbacks)++;
      (void)SPLIT(&fb.F, nf, hnfP, Vext, fact);
    }
  }
  v5_free_fb(&fb);
  set_avma(av0);
  return checked;
}

struct bigfb_result { ulong checked; ulong fallbacks; long cpu_ms; int ok; };

static long
v5_cpu_ms(void)
{
  return (long)clock() * 1000 / CLOCKS_PER_SEC;
}

long
pari_cubic_class_certify_purecubic_v5(GEN bnf, long workers, long L_long)
{
  pari_sp av = avma;
  GEN nf, B, Vext;
  ulong bound, L, checked = 0, fallbacks = 0, cpu0 = 0, cpu1 = 0;
  pid_t pids[64];
  int read_fds[64];
  long i, started = 0, failed = 0, nV;

  if (workers < 1 || workers > 64)
    pari_err_TYPE("pari_cubic_class_certify_purecubic_v5 [workers must be in 1..64]", stoi(workers));
  if (L_long < 100 || L_long > 1000000)
    pari_err_TYPE("pari_cubic_class_certify_purecubic_v5 [L must be in 100..1000000]", stoi(L_long));
  bnf = checkbnf(bnf);
  nf = bnf_get_nf(bnf);
  if (nf_get_degree(nf) == 1) return 1;
  if (nf_get_degree(nf) != 3 || nf_get_r1(nf) != 1)
    pari_err_TYPE("pari_cubic_class_certify_purecubic_v5 [requires non-totally-real cubic field]", nf_get_pol(nf));
  L = (ulong)L_long;
  B = mulrr(dbltor(exp(-1.37420604)), gsqrt(absi_shallow(nf_get_disc(nf)),DEFAULTPREC));
  B = gc_INT(av, ceil_safe(B));
  bound = itou_or_0(B);
  if (!bound) pari_err_OVERFLOW("pari_cubic_class_certify_purecubic_v5 [too many primes to check]");
  if (!is_pm1(nf_get_index(nf)))
    (void)bnfisprincipal0(bnf, nf_get_diff(nf), nf_FORCE);

  Vext = build_extended_vbase(nf, L);
  nV = lg(Vext) - 1;
  pari_printf("CLASS_CERTIFY_V5_BEGIN L=%lu VEXT=%ld PRIME_BOUND=%lu WORKERS=%ld\n", L, nV, bound, workers);

  fflush(NULL);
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
      struct bigfb_result res = {0, 0, 0, 1};
      long t0 = v5_cpu_ms();
      close(channel[0]);
      pari_CATCH(CATCH_ALL) { _exit(1); }
      pari_TRY {
        for (j = i + 1; j <= nV; j += workers)
        {
          pari_sp av2 = avma;
          GEN c = isprincipal(bnf, gel(Vext, j));
          if (lg(c) != lg(bnf_get_cyc(bnf))) { res.ok = 0; break; }
          res.checked++;
          set_avma(av2);
        }
      } pari_ENDCATCH;
      res.cpu_ms = v5_cpu_ms() - t0;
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
    else { checked += res.checked; cpu0 += (ulong)res.cpu_ms; }
    close(read_fds[i]);
  }
  if (failed || checked != (ulong)nV)
  {
    for (i = 0; i < started; i++) kill(pids[i], SIGTERM);
    pari_printf("CLASS_CERTIFY_BIGFB_EXT_FAILED checked=%lu expected=%ld\n", checked, nV);
    return gc_long(av, 0);
  }
  pari_printf("CLASS_CERTIFY_BIGFB_EXT_VERIFIED %lu CPU_MS=%lu\n", checked, cpu0);

  checked = 0; started = 0;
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
      struct bigfb_result res = {0, 0, 0, 1};
      long fb = 0, t0 = v5_cpu_ms();
      int rc;
      close(channel[0]);
      pari_CATCH(CATCH_ALL) { _exit(1); }
      pari_TRY {
        res.checked = bigfb_testprimes_range(bnf, Vext, utoipos(first), utoipos(last), L, &fb);
      } pari_ENDCATCH;
      res.fallbacks = (ulong)fb;
      res.cpu_ms = v5_cpu_ms() - t0;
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
    else { checked += res.checked; fallbacks += res.fallbacks; cpu1 += (ulong)res.cpu_ms; }
    close(read_fds[i]);
  }
  if (failed) return gc_long(av, 0);
  pari_printf("CLASS_CERTIFY_PRIMES_CHECKED %lu CPU_MS=%lu\n", checked, cpu1);
  pari_printf("CLASS_CERTIFY_BIGFB_FALLBACKS %lu\n", fallbacks);
  return gc_long(av, 1);
}

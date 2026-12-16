#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <numeric>
#include <string>
#include <utility>
#include <vector>
#include <omp.h>
using u64 = std::uint64_t;

static bool square_table[730][730];
static const u64 moduli[] = {4,8,16,32,64,27,5,7,9,11,13,17,19,23,29,31,37,41,43,47,53};

static int valuation(u64 x, u64 p) {
    int e = 0;
    while (x % p == 0) { x /= p; ++e; }
    return e;
}

static bool cube_residue(u64 d, u64 p) {
    for (u64 x = 0; x < p; ++x) if (x*x%p*x%p == d%p) return true;
    return false;
}

static bool possiblem(u64 D, u64 h, u64 n, u64 m) {
    for (u64 q = 0; q < m; ++q) {
        if (std::gcd(q, std::gcd(m, D)) > 1) continue;
        if (!square_table[m][q*(h%m)%m]) continue;
        u64 q3 = q*q%m*q%m;
        for (u64 p = 0; p < m; ++p) {
            u64 p3 = p*p%m*p%m;
            if ((p3 + m - (n%m)*q3%m + m - D%m) % m == 0) return true;
        }
    }
    return false;
}

static bool possibleunit(u64 D, u64 h, u64 n, u64 m) {
    for (u64 q = 1; q < m; ++q) {
        if (std::gcd(q,m) > 1) continue;
        if (!square_table[m][q*(h%m)%m]) continue;
        u64 q3 = q*q%m*q%m;
        for (u64 p = 0; p < m; ++p) {
            u64 p3 = p*p%m*p%m;
            if ((p3 + m - (n%m)*q3%m + m - D%m) % m == 0) return true;
        }
    }
    return false;
}

static bool stronglocal(u64 D, u64 h, u64 n, const std::vector<std::pair<u64,int>>& fa) {
    for (auto [r, exponent] : fa) {
        u64 a = valuation(n,r), d = valuation(D,r);
        if (d == 0 && r > 53 && (a == 0 || cube_residue(D,r))) continue;
        if (d == 0 && r <= 53 && cube_residue(D,r)) continue;
        int H = valuation(h,r);
        if (H % 2) return false;
        u64 h0 = h;
        for (int i = 0; i < H; ++i) h0 /= r;
        if (d > 0 && a > 0) {
            if (d < a && d % 3 != 0) return false;
            if (d > a && a % 3 != 0) return false;
        }
        if (r == 2) {
            if (!possibleunit(D,h0,n,8)) return false;
        } else if (r <= 53) {
            if (!possibleunit(D,h0,n,r)) return false;
        }
    }
    return true;
}

int main() {
    for (u64 m = 0; m <= 729; ++m)
        for (u64 x = 0; x < 730; ++x) square_table[m][x] = false;
    for (u64 m = 1; m <= 729; ++m)
        for (u64 x = 0; x < m; ++x) square_table[m][x*x%m] = true;
    constexpr u64 bound = 1000000;
    std::vector<int> spf(bound+2,0);
    for (u64 i = 2; i <= bound+1; ++i) if (!spf[i]) {
        spf[i] = i;
        if (i*i <= bound+1) for (u64 j = i*i; j <= bound+1; j += i) if (!spf[j]) spf[j] = i;
    }
    std::vector<u64> ns;
    u64 n;
    while (std::cin >> n) ns.push_back(n);
    std::atomic<u64> branches{0};
    #pragma omp parallel for schedule(dynamic,1)
    for (size_t index = 0; index < ns.size(); ++index) {
        u64 n = ns[index];
        if (n < 2 || n > bound) {
            #pragma omp critical
            std::cerr << "unsupported n=" << n << '\n';
            std::exit(2);
        }
        u64 b = n*(n*n-1);
        std::vector<std::pair<u64,int>> fa;
        for (u64 initial : {n-1,n,n+1}) {
            u64 v = initial;
            while (v > 1) {
                u64 p = spf[v];
                int e = 0;
                while (v % p == 0) { v /= p; ++e; }
                fa.push_back({p,e});
            }
        }
        std::sort(fa.begin(),fa.end());
        for (size_t i = 1; i < fa.size();) {
            if (fa[i].first == fa[i-1].first) {
                fa[i-1].second += fa[i].second;
                fa.erase(fa.begin()+i);
            } else ++i;
        }
        std::vector<u64> ds{1};
        for (auto [p,e] : fa) {
            size_t count = ds.size();
            u64 power = 1;
            for (int j = 1; j <= e; ++j) {
                power *= p;
                for (size_t i = 0; i < count; ++i) ds.push_back(ds[i]*power);
            }
        }
        std::sort(ds.begin(),ds.end());
        std::string output;
        for (u64 D : ds) {
            if (n%2 == 0 && valuation(D,2) != valuation(n,2)) continue;
            if (n%2 == 1 && D%2 == 0 && valuation(D,2) > valuation(n*n-1,2)-2) continue;
            u64 h = b/D;
            bool ok = true;
            for (u64 m : moduli) if (!possiblem(D,h,n,m)) { ok = false; break; }
            if (!ok || !stronglocal(D,h,n,fa)) continue;
            output += "LOCAL " + std::to_string(n) + " " + std::to_string(D) + "\n";
            ++branches;
        }
        #pragma omp critical
        std::cout << output;
    }
    std::cerr << "CHECKED_N " << ns.size() << " SURVIVORS " << branches.load() << '\n';
}

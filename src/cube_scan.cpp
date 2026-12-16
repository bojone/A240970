#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using u64 = uint64_t;
using u128 = __uint128_t;

static u64 isqrt128(u128 x) {
    u64 r = std::sqrt((long double)x);
    while ((u128)(r+1)*(r+1) <= x) ++r;
    while ((u128)r*r > x) --r;
    return r;
}

int main(int argc, char **argv) {
    u64 mmax = argc > 1 ? std::strtoull(argv[1], nullptr, 10) : 215;
    if (mmax < 2 || mmax > 464) {
        std::fprintf(stderr, "supported range is 2 <= m <= 464\n");
        return 2;
    }
    std::vector<std::string> outputs(mmax+1);
    #pragma omp parallel for schedule(dynamic, 1)
    for (u64 m = 2; m <= mmax; ++m) {
        std::ostringstream output;
        u128 m2 = (u128)m*m, m3 = m2*m, m6 = m3*m3;
        u128 C = m6-1;
        u64 amax = (u64)(C/(3*m3));
        for (u64 a = 1; a <= amax; ++a) {
            u128 a2 = (u128)a*a;
            if (C*C < 6*C*a2+3*a2*a2) break;
            u128 delta = C*C-6*C*a2-3*a2*a2;
            u64 d = isqrt128(delta);
            if ((u128)d*d != delta) continue;
            u128 base = C-3*a2;
            for (int sign = -1; sign <= 1; sign += 2) {
                if (sign < 0 && d > base) continue;
                u128 numerator = sign < 0 ? base-d : base+d;
                if (!numerator || numerator%(6*a)) continue;
                u128 x = numerator/(6*a);
                if (x <= m3 || x > ~u64(0)) continue;
                u128 z = x+a;
                if ((m*z)%2) continue;
                u128 y = m*z/2;
                if (y > ~u64(0) || (x-m3+1)%2) continue;
                u128 k = (x-m3+1)/2;
                if (!k || k > ~u64(0)) continue;
                output << "m=" << m << " n=" << (unsigned long long)m3
                       << " k=" << (unsigned long long)k << " y=" << (unsigned long long)y
                       << " a=" << a << " x=" << (unsigned long long)x << '\n';
            }
        }
        outputs[m] = output.str();
    }
    for (u64 m = 2; m <= mmax; ++m) {
        std::cout << outputs[m];
    }
}

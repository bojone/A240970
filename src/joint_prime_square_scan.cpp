#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>
#include <omp.h>

using i64 = std::int64_t;
using i128 = __int128_t;

static i64 mod_pow(i64 a, i64 e, i64 m) {
    i64 result = 1;
    while (e > 0) {
        if (e & 1) result = static_cast<i64>((static_cast<i128>(result) * a) % m);
        a = static_cast<i64>((static_cast<i128>(a) * a) % m);
        e >>= 1;
    }
    return result;
}

static i64 mod_inverse(i64 a, i64 m) {
    i64 old_r = a, r = m, old_s = 1, s = 0;
    while (r != 0) {
        i64 q = old_r / r;
        i64 next_r = old_r - q * r;
        old_r = r;
        r = next_r;
        i64 next_s = old_s - q * s;
        old_s = s;
        s = next_s;
    }
    if (old_r != 1) {
        std::cerr << "noninvertible residue\n";
        std::exit(2);
    }
    old_s %= m;
    if (old_s < 0) old_s += m;
    return old_s;
}

int main(int argc, char **argv) {
    if (argc != 5) {
        std::cerr << "usage: joint_prime_square_scan PRIME DELTA THREADS OUTPUT_SECONDS\n";
        return 2;
    }
    i64 p = std::stoll(argv[1]);
    i64 delta = std::stoll(argv[2]);
    int threads = std::stoi(argv[3]);
    bool print_seconds = std::stoi(argv[4]) != 0;
    if (p <= 3 || p >= 2000 || delta <= 0 || delta % 2 != 0 || delta % p == 0 || threads <= 0) {
        std::cerr << "invalid parameters\n";
        return 2;
    }
    const auto started = std::chrono::steady_clock::now();
    const i64 m = p * p;
    const i64 offset = 3 * delta / 2;
    const i64 constant = 3 * delta * delta / 4;
    const i64 inv3 = mod_inverse(3, m);
    const i64 inv_delta_cube = mod_inverse(delta * delta * delta, m);
    std::vector<i64> h(m), needs(m), inverse_cubes(m, 0);
    std::vector<unsigned char> squares(m, 0), possible(m, 0);
    for (i64 x = 0; x < m; ++x) squares[x * x % m] = 1;
    for (i64 n = 0; n < m; ++n) {
        h[n] = static_cast<i64>((static_cast<i128>(n) * (n * n - 1) * inv_delta_cube) % m);
    }
#pragma omp parallel for num_threads(threads) schedule(static)
    for (i64 s = 0; s < m; ++s) {
        if (s % p != 0) inverse_cubes[s] = mod_inverse(mod_pow(s, 3, m), m);
    }
#pragma omp parallel for num_threads(threads) schedule(static)
    for (i64 r = 0; r < m; ++r) {
        i64 u = (9 * mod_pow(r, 3, m) + offset) % m;
        needs[r] = (u * u + constant) % m;
    }
#pragma omp parallel num_threads(threads)
    {
        std::vector<unsigned char> local(m, 0);
#pragma omp for schedule(dynamic, 1)
        for (i64 r = 0; r < m; ++r) {
            for (i64 s = 0; s < m; ++s) {
                if (s % p == 0) continue;
                i64 b = static_cast<i64>((static_cast<i128>(needs[r]) * inverse_cubes[s]) % m);
                i64 n = b * inv3 % m;
                if (local[n]) continue;
                i64 test = static_cast<i64>((static_cast<i128>(3) * r * s * h[n]) % m);
                if (squares[test]) local[n] = 1;
            }
        }
#pragma omp for schedule(static)
        for (i64 r = 0; r < m; ++r) {
            if (needs[r] != 0) continue;
            for (i64 t = 0; t < p; ++t) {
                i64 s = p * t;
                for (i64 n = 0; n < m; ++n) {
                    if (local[n]) continue;
                    i64 test = static_cast<i64>((static_cast<i128>(3) * r * s * h[n]) % m);
                    if (squares[test]) local[n] = 1;
                }
            }
        }
#pragma omp critical
        {
            for (i64 n = 0; n < m; ++n) {
                if (local[n]) possible[n] = 1;
            }
        }
    }
    std::vector<i64> obstructions;
    for (i64 n = 0; n < m; ++n) {
        if (!possible[n]) obstructions.push_back(n);
    }
    std::cout << "PRIME " << p << " DELTA " << delta << " MODULUS " << m << " THREADS " << threads << '\n';
    std::cout << "OBSTRUCTION_COUNT " << obstructions.size() << '\n';
    std::cout << "OBSTRUCTION_RESIDUES [";
    for (std::size_t i = 0; i < obstructions.size(); ++i) {
        if (i) std::cout << ", ";
        std::cout << obstructions[i];
    }
    std::cout << "]\n";
    if (print_seconds) {
        double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
        std::cout << "SECONDS " << seconds << '\n';
    }
    return 0;
}

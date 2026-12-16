#include <cstdint>
#include <fstream>
#include <iostream>
#include <limits>
#include <string>
#include <vector>

using u64 = std::uint64_t;
using u128 = unsigned __int128;

struct Row {
    u64 n, k, y;
};

static bool cube(u64 x, u128& result) {
    const u128 value = x;
    result = value * value * value;
    return x == 0 || result / value / value == value;
}

int main(int argc, char** argv) {
    if (argc != 2) {
        return 2;
    }
    std::ifstream input(argv[1]);
    if (!input) {
        return 2;
    }
    std::vector<Row> rows;
    std::string line;
    while (std::getline(input, line)) {
        if (line.empty() || line == "n\tk\ty") {
            continue;
        }
        Row row{};
        try {
            size_t p1 = line.find('\t'), p2 = line.find('\t', p1 + 1);
            if (p1 == std::string::npos || p2 == std::string::npos || p2 == p1 + 1) {
                return 2;
            }
            if (line.find('\t', p2 + 1) != std::string::npos) {
                return 2;
            }
            row.n = std::stoull(line.substr(0, p1));
            row.k = std::stoull(line.substr(p1 + 1, p2 - p1 - 1));
            row.y = std::stoull(line.substr(p2 + 1));
        } catch (...) {
            return 2;
        }
        if (!row.n || !row.k || !row.y || row.n > std::numeric_limits<u64>::max() - row.k) {
            return 2;
        }
        rows.push_back(row);
    }
    std::vector<int> results(rows.size(), 0);
    #pragma omp parallel for schedule(dynamic, 1)
    for (long long i = 0; i < (long long)rows.size(); ++i) {
        const auto [n, k, y] = rows[i];
        u128 expected;
        if (!cube(y, expected)) {
            results[i] = 2;
            continue;
        }
        u128 sum = 0;
        for (u64 j = k; j < k + n; ++j) {
            u128 term;
            if (!cube(j, term) || sum + term < sum) {
                results[i] = 2;
                break;
            }
            sum += term;
        }
        if (results[i] == 0 && sum != expected) {
            results[i] = 1;
        }
    }
    for (size_t i = 0; i < rows.size(); ++i) {
        if (results[i] == 2) {
            return 2;
        }
        if (results[i] == 1) {
            const auto [n, k, y] = rows[i];
            std::cerr << "mismatch n=" << n << " k=" << k << " y=" << y << '\n';
            return 1;
        }
    }
    std::cout << "WITNESSES_OK " << rows.size() << '\n';
    return 0;
}

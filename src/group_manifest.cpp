#include <algorithm>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>

using u64 = std::uint64_t;

static u64 cube(u64 x) {
    return x * x * x;
}

static void check_parent(const std::filesystem::path& path) {
    if (!path.parent_path().empty()) {
        std::filesystem::create_directories(path.parent_path());
    }
}

int main(int argc, char** argv) {
    try {
        if (argc < 3 || argc > 5) {
            throw std::invalid_argument("usage: group_manifest LIMIT OUTPUT.tsv [GROUP_SIZE=8] [STATS.json]");
        }
        const u64 limit = std::stoull(argv[1]);
        const u64 group_size = argc >= 4 ? std::stoull(argv[3]) : 8;
        if (limit < 1 || limit > 100000000 || group_size < 1 || group_size > 64) {
            throw std::invalid_argument("require 1 <= LIMIT <= 100000000 and 1 <= GROUP_SIZE <= 64");
        }
        std::vector<bool> cube_free(limit + 1, true), seen(limit + 1, false);
        for (u64 p = 2; cube(p) <= limit; ++p) {
            const u64 step = cube(p);
            for (u64 multiple = step; multiple <= limit; multiple += step) {
                cube_free[multiple] = false;
            }
        }
        const std::filesystem::path output = argv[2];
        check_parent(output);
        std::ofstream out(output);
        if (!out) {
            throw std::runtime_error("cannot open output manifest");
        }
        u64 groups = 0, singleton_groups = 0, shared_groups = 0, shared_n = 0, covered = 0, max_m = 0;
        for (u64 d = 1; d <= limit; ++d) {
            if (!cube_free[d]) {
                continue;
            }
            u64 m_max = 1;
            while (cube(m_max + 1) <= limit / d) {
                ++m_max;
            }
            max_m = std::max(max_m, m_max);
            for (u64 first = 1; first <= m_max; first += group_size) {
                const u64 last = std::min(m_max, first + group_size - 1);
                out << d << ' ' << first << ' ' << last << '\n';
                ++groups;
                if (first == last) {
                    ++singleton_groups;
                } else {
                    ++shared_groups;
                    shared_n += last - first + 1;
                }
                for (u64 m = first; m <= last; ++m) {
                    const u64 n = d * cube(m);
                    if (n > limit || seen[n]) {
                        throw std::runtime_error("invalid or duplicate n in manifest");
                    }
                    seen[n] = true;
                    ++covered;
                }
            }
        }
        out.close();
        if (!out || covered != limit) {
            throw std::runtime_error("manifest output or coverage failed");
        }
        for (u64 n = 1; n <= limit; ++n) {
            if (!seen[n]) {
                throw std::runtime_error("missing n in manifest");
            }
        }
        if (argc == 5) {
            const std::filesystem::path stats_path = argv[4];
            check_parent(stats_path);
            std::ofstream stats(stats_path);
            stats << "{\n"
                  << "  \"status\": \"GROUP_MANIFEST_OK\",\n"
                  << "  \"limit\": " << limit << ",\n"
                  << "  \"group_size\": " << group_size << ",\n"
                  << "  \"groups\": " << groups << ",\n"
                  << "  \"singleton_groups\": " << singleton_groups << ",\n"
                  << "  \"shared_groups\": " << shared_groups << ",\n"
                  << "  \"shared_n\": " << shared_n << ",\n"
                  << "  \"covered_n\": " << covered << ",\n"
                  << "  \"max_m\": " << max_m << "\n"
                  << "}\n";
            if (!stats) {
                throw std::runtime_error("cannot write statistics");
            }
        }
        std::cout << "GROUP_MANIFEST_OK limit=" << limit << " groups=" << groups
                  << " shared_groups=" << shared_groups << " shared_n=" << shared_n
                  << " covered_n=" << covered << " max_m=" << max_m << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "GROUP_MANIFEST_ERROR " << error.what() << '\n';
        return 1;
    }
}

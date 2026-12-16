PYTHON ?= python3
CXX ?= g++
WORKERS ?= 32
OUT ?= work/reprove_showcase

GP_BIN ?= $(shell if [ -x ../pari-2.19.0-gmp/Olinux-x86_64/gp-sta ]; then echo ../pari-2.19.0-gmp/Olinux-x86_64/gp-sta; else command -v gp; fi)

.PHONY: all verify witness-check evidence-check cube-check sample-audit full-audit branch-audit-check branch-audit-partial build-ext figures package-lite reprove-showcase regress-thue build-results docs-check checksums release-check

all: verify

build/cube_scan: src/cube_scan.cpp
	mkdir -p build
	$(CXX) -O2 -std=c++17 -fopenmp $< -o $@

build-ext:
	$(PYTHON) scripts/build_extensions.py $(if $(PARI_DIR),--pari-dir "$(PARI_DIR)",)

figures:
	$(PYTHON) scripts/make_figures.py

package-lite:
	$(PYTHON) scripts/make_lite_package.py

witness-check:
	$(PYTHON) scripts/verify_unified_results.py --workers $(WORKERS) --skip-chain-replay

evidence-check:
	$(PYTHON) scripts/verify_unified_results.py --workers $(WORKERS)

cube-check: build/cube_scan
	$(PYTHON) scripts/check_cube_solutions.py --cube-exe build/cube_scan --mmax 228

sample-audit:
	$(PYTHON) scripts/audit_certificates.py --n 3 4 20 1849 351231 1997568 2249390 9938375 10218313 11476977 11859210 11970685 11995719 --sample 64 --seed 20261215 --workers $(WORKERS)

full-audit:
	$(PYTHON) scripts/audit_certificates.py --full --workers $(WORKERS)

branch-audit-check:
	$(PYTHON) scripts/finalize_branch_audit.py --workers $(WORKERS)

branch-audit-partial:
	$(PYTHON) scripts/finalize_branch_audit.py --partial --workers $(WORKERS)

reprove-showcase:
	$(PYTHON) scripts/reprove_showcase.py --workers 4 --out "$(OUT)"

regress-thue:
	@test -n "$(GP_BIN)" || (echo "gp not found; set GP_BIN=/path/to/gp" && exit 1)
	$(GP_BIN) -q -s 256000000 experiments/regress_fastsolve.gp

build-results:
	$(PYTHON) scripts/build_unified_results.py

docs-check:
	$(PYTHON) scripts/check_docs.py

verify: evidence-check cube-check docs-check

checksums:
	$(PYTHON) scripts/make_checksums.py

release-check: verify sample-audit checksums
	sha256sum -c SHA256SUMS --quiet

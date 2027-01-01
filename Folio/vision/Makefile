CXXFLAGS ?= -O2 -std=c++17 -Wall -Wextra -pedantic
evidence: evidence.cpp
	$(CXX) $(CXXFLAGS) $< -o $@
check: evidence
	python3 -B check.py
.PHONY: check

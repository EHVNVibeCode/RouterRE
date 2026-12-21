// hello.cpp - C++17 smoke test: STL, iostream, exceptions.
#include <cmath>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

static double sum_sqrt(int n)
{
    double acc = 0;
    for (int i = 1; i <= n; i++) acc += std::sqrt((double)i);
    return acc;
}

int main(int argc, char **argv)
{
    std::vector<std::string> v(argv + 1, argv + argc);
    std::map<std::string, int> counts;
    for (auto &s : v) counts[s]++;

    std::cout << "c++ " << __cplusplus << " ok, args=" << v.size()
              << " sum_sqrt(100)=" << sum_sqrt(100) << std::endl;

    try {
        if (v.size() > 5) throw std::runtime_error("too many args");
    } catch (const std::exception &e) {
        std::cout << "caught: " << e.what() << std::endl;
    }

    for (auto &p : counts) std::cout << "  " << p.first << " x" << p.second << "\n";
    return 0;
}

#include "soma.hpp"

#include <numeric>

long long soma(std::span<const int> valores)
{
    return std::accumulate(valores.begin(), valores.end(), 0LL);
}

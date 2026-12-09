#include "soma.hpp"

#include <array>

int main()
{
    const std::array valores{4, -2, 4};
    return soma(valores) == 6 && soma({}) == 0 ? 0 : 1;
}

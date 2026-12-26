// Use the same broad phase and swept-sphere contact code as KilnCore.
// Input is the temporary triangle/probe stream from processing_check.py.
#include "world/Collision.hpp"
#include <cstdint>
#include <fstream>
#include <iostream>

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    std::ifstream in(argv[1], std::ios::binary);
    std::uint32_t n{};
    if (!in.read(reinterpret_cast<char *>(&n), sizeof n) || !n || n > 3000000) return 2;
    kiln::World world;
    world.reserve(n);
    for (std::uint32_t i = 0; i < n; ++i) {
        float a[9];
        if (!in.read(reinterpret_cast<char *>(a), sizeof a)) return 2;
        world.add({a[0],a[1],a[2]}, {a[3],a[4],a[5]}, {a[6],a[7],a[8]});
    }
    if (world.bake() != static_cast<int>(n)) {
        std::cerr << "Degenerate collision mesh\n";
        return 3;
    }
    float p[7];
    while (in.read(reinterpret_cast<char *>(p), sizeof p)) {
        const auto hit = world.cast({p[0],p[1],p[2]}, {p[3],p[4],p[5]}, p[6]);
        std::cout << (hit.valid() ? hit.t : -1.) << '\n';
    }
    return in.eof() && in.gcount() == 0 ? 0 : 2;
}

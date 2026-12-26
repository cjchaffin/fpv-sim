// Render into a dedicated local scratch folder. It will not overwrite a WAV.
// Usage: render.exe <absolute scratch directory> [1..33 milliseconds per physics endpoint]
#include "Sound.hpp"
#include "Pass.hpp"
#include <charconv>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <string_view>

namespace {
constexpr int rate = 48000;
constexpr int frames = bench::Pass::milliseconds * rate / 1000;

void write(std::ostream& file, std::uint32_t value, int bytes = 4) {
    for (int i = 0; i < bytes; ++i) file.put(char(value >> (8 * i)));
}

void header(std::ostream& file) {
    file.write("RIFF", 4); write(file, 36 + 4 * frames);
    file.write("WAVEfmt ", 8); write(file, 16);
    write(file, 1, 2); write(file, 2, 2);
    write(file, rate); write(file, rate * 4); write(file, 4, 2); write(file, 16, 2);
    file.write("data", 4); write(file, frames * 4);
}
} // namespace

int main(int argc, char** argv) {
    if (argc < 2 || argc > 3) return 2;
    int block = 16;
    if (argc == 3) {
        const std::string_view value(argv[2]);
        const auto end = value.data() + value.size();
        const auto parse = std::from_chars(value.data(), end, block);
        if (parse.ec != std::errc{} || parse.ptr != end || block < 1 || block > 33) return 2;
    }
    const std::filesystem::path folder(argv[1]);
    if (!folder.is_absolute() || !std::filesystem::is_directory(folder)) {
        std::cerr << "Pass the absolute path of an existing local scratch directory.\n";
        return 2;
    }
    const auto path = folder / "onboard.wav";
    if (std::filesystem::exists(path)) {
        std::cerr << "Choose a fresh scratch directory. onboard.wav already exists.\n";
        return 2;
    }
    std::ofstream out(path, std::ios::binary);
    if (!out) return 2;
    header(out);
    kiln::Rotors audio;
    bench::Pass pass;
    std::printf("time_ms,front_rpm,rear_rpm,phase_A,speed_mps,wake,pcm_rms,pcm_peak\n");
    for (int ms = 0; ms < bench::Pass::milliseconds; ms += block) {
        const int stop = (std::min)(ms + block, bench::Pass::milliseconds);
        for (int k = ms; k < stop; ++k) {
            pass.advance(k);
            if (k == bench::Pass::hit) audio.strike(7.);
        }
        const int count = (stop - ms) * (rate / 1000);
        double energy = 0., peak = 0.;
        for (int i = 0; i < count; ++i) {
            const auto sample = audio.next(pass.craft, rate, true);
            for (double x : sample) {
                if (!std::isfinite(x) || std::abs(x) > .95) return 3;
                peak = (std::max)(peak, std::abs(x));
                energy += x * x;
                const auto pcm = std::int16_t(std::lround(x * 32767.));
                write(out, std::uint16_t(pcm), 2);
            }
        }
        const auto& s = pass.craft.state;
        std::printf("%d,%.1f,%.1f,%.2f,%.2f,%.4f,%.6f,%.6f\n", stop,
            s.rpm[1], s.rpm[2], s.phaseA[1], s.velocity.length(), s.wash,
            std::sqrt(energy / (2. * count)), peak);
    }
    out.close();
    return out ? 0 : 4;
}

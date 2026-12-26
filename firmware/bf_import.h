#pragma once
#include "bf_flight.h"
#include <array>
#include <string>

struct BfImport {
    std::string script, report;
    int accepted = 0;
    bool battery_valid = true;
};

// Parses the text of a copy. Never passes source lines to the Betaflight CLI.
BfImport bf_parse_copy(const std::string &text, const bf_settings &current,
                       std::array<int, 4> family, bool preview);

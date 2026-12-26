#pragma once
#include "bf_flight.h"
#include <array>
#include <string>

struct BfImport {
    std::string script, report, error;
    int accepted = 0;
    int warning_cv = 0, critical_cv = 0;
};

// Parses the text of a copy. Never passes source lines to the Betaflight CLI.
BfImport bf_parse_copy(const std::string &text, const bf_settings &current,
                       std::array<bf_settings, 4> rates, bool preview, uint32_t capacity);

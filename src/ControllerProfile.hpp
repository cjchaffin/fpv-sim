#pragma once

#include "ControllerProfileSnapshot.hpp"
#include "ControllerProfileWin32.hpp"

namespace kiln {

using ControllerProfile = ControllerProfileSnapshot<ControllerProfileWin32>;

} // namespace kiln

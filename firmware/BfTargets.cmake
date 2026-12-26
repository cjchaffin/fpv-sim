# Included at the end of the pinned libfpv scratch checkout by Build-Firmware.ps1.
# The upstream no-overlay configuration omits a constructor used by its stub.
if(NOT LIBFPV_WITH_OVERLAY)
  file(WRITE "${LIBFPV_GEN_DIR}/overlay_ctor.cpp"
       "#include \"overlay/collision_view.h\"\nnamespace fpv { CollisionView::CollisionView() = default; }\n")
  target_sources(fpv PRIVATE "${LIBFPV_GEN_DIR}/overlay_ctor.cpp")
endif()

if(EXISTS "${CMAKE_CURRENT_LIST_DIR}/bf_flight.cpp")
  # Keep the upstream serial source pristine. A generated copy limits the
  # virtual device to UART1, IPv4 loopback and the official Configurator page.
  set(_uart "${BFEXT_DIR}/src/main/drivers/serial_ws.c")
  file(READ "${_uart}" _ws)
  if(NOT _ws MATCHES "info.iface = \"127.0.0.1\"" OR LWS_IPV6)
    message(FATAL_ERROR "The simulator requires the loopback patch and IPv4-only libwebsockets.")
  endif()
  string(REPLACE "if (!wsEnabled) {" "if (!wsEnabled || id != 0) {" _ws "${_ws}")
  string(REPLACE "case LWS_CALLBACK_PROTOCOL_INIT:" [=[
  case LWS_CALLBACK_FILTER_PROTOCOL_CONNECTION: {
    // Native local clients may omit Origin. Reject unrelated browser pages.
    char origin[160] = {0};
    int lenOrigin = lws_hdr_total_length(wsi, WSI_TOKEN_ORIGIN);
    if (lenOrigin == 0) return 0;
    if (lenOrigin >= (int)sizeof(origin) ||
        lws_hdr_copy(wsi, origin, sizeof(origin), WSI_TOKEN_ORIGIN) != lenOrigin) return 1;
    if (!strcmp(origin, "https://app.betaflight.com") ||
        !strcmp(origin, "http://tauri.localhost") ||
        !strcmp(origin, "https://tauri.localhost") ||
        !strcmp(origin, "tauri://localhost")) return 0;
    const char *loopback[] = {"http://localhost", "http://127.0.0.1"};
    for (size_t n = 0; n < 2; ++n) {
      size_t lenPrefix = strlen(loopback[n]);
      if (strncmp(origin, loopback[n], lenPrefix)) continue;
      const char *suffix = origin + lenPrefix;
      if (!*suffix || (*suffix == ':' && suffix[1] && strspn(suffix+1,"0123456789") == strlen(suffix+1))) return 0;
    }
    return 1;
  }
  case LWS_CALLBACK_PROTOCOL_INIT:]=] _ws "${_ws}")
  if(NOT _ws MATCHES "if .!wsEnabled .+ id != 0" OR NOT _ws MATCHES "lenOrigin")
    message(FATAL_ERROR "Unexpected SimITL serial implementation")
  endif()
  file(CONFIGURE OUTPUT "${LIBFPV_GEN_DIR}/serial_local.c" CONTENT "${_ws}" @ONLY)
  get_target_property(_sources simitl_core SOURCES)
  list(REMOVE_ITEM _sources "${_uart}")
  set_property(TARGET simitl_core PROPERTY SOURCES "${_sources}")
  set_source_files_properties("${LIBFPV_GEN_DIR}/serial_local.c" PROPERTIES
    INCLUDE_DIRECTORIES "${BFEXT_DIR}/src/main/drivers")
  target_sources(simitl_core PRIVATE "${LIBFPV_GEN_DIR}/serial_local.c")

  # C statics normally restart as part of a fresh image on power-up. Two
  # latches instead survive SimITL reinitialization in the same process.
  # Keep both active across ordinary arm-switch cycles, as on the real FC.
  function(sim_replace_source relative generated content)
    set(src "${BF_DIR}/src/main/${relative}")
    get_target_property(sources simitl_core SOURCES)
    list(FIND sources "${src}" pos)
    if(pos LESS 0)
      message(FATAL_ERROR "Missing pinned source ${relative}")
    endif()
    get_filename_component(folder "${src}" DIRECTORY)
    set(dst "${LIBFPV_GEN_DIR}/${generated}")
    file(CONFIGURE OUTPUT "${dst}" CONTENT "${content}" @ONLY)
    set_source_files_properties("${dst}" PROPERTIES INCLUDE_DIRECTORIES "${folder}")
    list(REMOVE_AT sources ${pos})
    list(INSERT sources ${pos} "${dst}")
    set_property(TARGET simitl_core PROPERTY SOURCES "${sources}")
  endfunction()
  file(READ "${BF_DIR}/src/main/flight/pid.c" _pid)
  string(REPLACE [=[static float getTpaFactorClassic(float tpaArgument)
{
    static bool isTpaLowFaded = false;]=] [=[static bool isTpaLowFaded = false;
void sim_reset_tpa_fade(void) { isTpaLowFaded = false; }

static float getTpaFactorClassic(float tpaArgument)
{]=] _pid "${_pid}")
  if(NOT _pid MATCHES "void sim_reset_tpa_fade")
    message(FATAL_ERROR "Unexpected Betaflight TPA implementation")
  endif()
  sim_replace_source("flight/pid.c" "pid_virtual.c" "${_pid}")
  file(READ "${BF_DIR}/src/main/fc/core.c" _fc)
  string(REPLACE "static bool runawayTakeoffCheckDisabled = false;" [=[static bool runawayTakeoffCheckDisabled = false;
void sim_reset_takeoff_guard(void) { runawayTakeoffCheckDisabled = false; }]=] _fc "${_fc}")
  if(NOT _fc MATCHES "void sim_reset_takeoff_guard")
    message(FATAL_ERROR "Unexpected Betaflight takeoff guard implementation")
  endif()
  # Only replace the two level-mode requests in the simulator. Preserve
  # RX scheduling, failsafe, sensor availability and every arming decision.
  string(REPLACE "bool canUseHorizonMode = true;"
    "extern bool sim_level_requested(boxId_e box);\n    bool canUseHorizonMode = true;" _fc "${_fc}")
  if(NOT _fc MATCHES "extern bool sim_level_requested")
    message(FATAL_ERROR "Unexpected Betaflight RX mode implementation")
  endif()
  foreach(_box BOXANGLE BOXHORIZON)
    string(REGEX MATCHALL "IS_RC_MODE_ACTIVE\\(${_box}\\)" _calls "${_fc}")
    list(LENGTH _calls _count)
    if(NOT _count EQUAL 1)
      message(FATAL_ERROR "Unexpected Betaflight ${_box} request sites")
    endif()
    string(REPLACE "IS_RC_MODE_ACTIVE(${_box})" "sim_level_requested(${_box})" _fc "${_fc}")
  endforeach()
  sim_replace_source("fc/core.c" "core_virtual.c" "${_fc}")

  # Compile the register access translation unit with the exact layout, target
  # defines, and include paths Betaflight itself uses. Keep that layout private.
  target_sources(simitl_core PRIVATE "${CMAKE_CURRENT_LIST_DIR}/bf_access.c")
  # libfpv's optional in-process test server can shut down mid-flight. A
  # subsequent init then sees the previous armed state and a delayed stats
  # screen. Match the game controller's explicit disarm on shutdown.
  if(LIBFPV_BUILD_TESTS)
    file(READ "${PROJECT_SOURCE_DIR}/src/server/sim/sim_server.cpp" _server)
    string(REPLACE "if (m_flight.active()) m_flight.despawn();"
      "sim_disarm();\n        if (m_flight.active()) m_flight.despawn();" _server "${_server}")
    file(CONFIGURE OUTPUT "${LIBFPV_GEN_DIR}/server_stop.cpp"
      CONTENT "extern \"C\" void sim_disarm(void);\n${_server}" @ONLY)
    get_target_property(_server_sources fpv_server SOURCES)
    list(REMOVE_ITEM _server_sources "src/server/sim/sim_server.cpp")
    set_property(TARGET fpv_server PROPERTY SOURCES "${_server_sources}")
    target_sources(fpv_server PRIVATE "${LIBFPV_GEN_DIR}/server_stop.cpp")
  endif()
  add_library(bf_flight SHARED
    "${CMAKE_CURRENT_LIST_DIR}/bf_flight.cpp"
    "${CMAKE_CURRENT_LIST_DIR}/bf_import.cpp"
    src/shared/config/bf_config.cpp
    src/shared/util/log.cpp
    src/client/osd/osd.cpp
    "${LIBFPV_GEN_DIR}/embedded_fonts.cpp"
    "${LIBFPV_GEN_DIR}/embedded_hd_font.cpp"
    $<TARGET_OBJECTS:fpv_zstd>)
  target_compile_definitions(bf_flight PRIVATE BF_BUILD FMT_HEADER_ONLY=1 NOMINMAX)
  # Off by default. The terminal operation depends on this target's private,
  # statically linked libstdc++ and the exact pinned MinGW release.
  option(KILN_EXPERIMENTAL_STATIC_CLEANUP "Release the pinned static GNU exception reserve on final unload" OFF)
  if(KILN_EXPERIMENTAL_STATIC_CLEANUP)
    if(NOT MINGW OR NOT CMAKE_CXX_COMPILER_ID STREQUAL "GNU" OR
       NOT CMAKE_CXX_COMPILER_VERSION VERSION_EQUAL "16.2.0" OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
      message(FATAL_ERROR "Experimental cleanup requires the pinned Win64 MinGW toolchain")
    endif()
    target_compile_definitions(bf_flight PRIVATE KILN_EXPERIMENTAL_STATIC_CLEANUP=1)
    # Fix the simulated firmware's build clock to the controller source revision
    # b7a0935. The host still authenticates the full DLL produced by the build.
    set_property(TARGET simitl_core PROPERTY C_COMPILER_LAUNCHER
      "${CMAKE_COMMAND}" "-E" "env" "SOURCE_DATE_EPOCH=1798293171")
    target_link_options(bf_flight PRIVATE -Wl,--no-insert-timestamp)
  endif()
  target_compile_options(bf_flight PRIVATE -mno-ms-bitfields -Wa,-mbig-obj)
  target_include_directories(bf_flight PRIVATE
    include src/server src/shared src/client "${ZSTD_DIR}"
    "${SIMITL_DIR}/src" "${SIMITL_DIR}/lib" "${FMT_DIR}/include")
  target_link_libraries(bf_flight PRIVATE
    "$<LINK_LIBRARY:WHOLE_ARCHIVE,simitl_core>" ${LIBFPV_LWS_LIB}
    ws2_32 wsock32 winmm iphlpapi userenv)
  target_link_options(bf_flight PRIVATE
    "-T${SIMITL_LINKER_SCRIPT}" -static-libgcc -static-libstdc++ -static
    -Wl,--wrap=loadEEPROMFromFile,--wrap=configUnlock,--wrap=configLock
    "-Wl,--output-def,${CMAKE_BINARY_DIR}/bf_flight.def")
  set_target_properties(bf_flight PROPERTIES PREFIX "")
endif()

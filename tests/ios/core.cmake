# Include at the end of a disposable pinned libfpv source copy.
if(NOT APPLE OR NOT CMAKE_OSX_ARCHITECTURES STREQUAL "arm64")
  message(FATAL_ERROR "Use an Apple ARM64 SDK")
endif()
if(NOT TARGET simitl_core OR NOT TARGET fpv_zstd)
  message(FATAL_ERROR "Expected the pinned SimITL and zstd targets")
endif()
if(NOT KILN_STAGE OR NOT KILN_SDK MATCHES "^(macosx|iphonesimulator|iphoneos)$")
  message(FATAL_ERROR "Specify KILN_STAGE and KILN_SDK")
endif()
include("${KILN_STAGE}/patches.cmake")
target_compile_options(simitl_core PRIVATE -ffp-contract=off -fno-fast-math)

# Mach-O already provides pg_registry section start/end symbols. Keep every
# core object so those registrations survive the later static link.
set_property(TARGET simitl_core PROPERTY ARCHIVE_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}")

# The Apple bridge supplies memory-only EEPROM and config lock hooks. Rename
# the disposable SimITL file-backed definitions so the strong bridge symbols win.
set(_kiln_eeprom "${BFEXT_DIR}/src/main/target/simITL/target.c")
file(READ "${_kiln_eeprom}" _kiln_eeprom_src)
string(REPLACE "bool loadEEPROMFromFile(void)" "bool kiln_file_loadEEPROMFromFile(void)" _kiln_eeprom_src "${_kiln_eeprom_src}")
string(REPLACE "void configUnlock(void)" "void kiln_file_configUnlock(void)" _kiln_eeprom_src "${_kiln_eeprom_src}")
string(REPLACE "void configLock(void)" "void kiln_file_configLock(void)" _kiln_eeprom_src "${_kiln_eeprom_src}")
if(NOT _kiln_eeprom_src MATCHES "kiln_file_loadEEPROMFromFile" OR
   NOT _kiln_eeprom_src MATCHES "kiln_file_configUnlock" OR
   NOT _kiln_eeprom_src MATCHES "kiln_file_configLock")
  message(FATAL_ERROR "Could not isolate the disposable EEPROM hooks")
endif()
file(WRITE "${LIBFPV_GEN_DIR}/target_apple.c" "${_kiln_eeprom_src}")
get_target_property(_kiln_sources simitl_core SOURCES)
list(REMOVE_ITEM _kiln_sources "${_kiln_eeprom}")
list(APPEND _kiln_sources "${LIBFPV_GEN_DIR}/target_apple.c")
set_property(TARGET simitl_core PROPERTY SOURCES "${_kiln_sources}")
set_source_files_properties("${LIBFPV_GEN_DIR}/target_apple.c" PROPERTIES
  INCLUDE_DIRECTORIES "${BFEXT_DIR}/src/main/target/simITL")

add_library(kiln_config STATIC
  src/shared/config/bf_config.cpp src/shared/util/log.cpp
  $<TARGET_OBJECTS:fpv_zstd>)
target_compile_features(kiln_config PRIVATE cxx_std_20)
target_compile_definitions(kiln_config PRIVATE FMT_HEADER_ONLY=1)
target_include_directories(kiln_config PRIVATE include src/server src/shared src/client
  "${ZSTD_DIR}" "${SIMITL_DIR}/src" "${SIMITL_DIR}/lib" "${FMT_DIR}/include")
# Archive first. The final link exposes missing Mach-O sections and duplicate hooks.
add_custom_target(kiln_archive
  COMMAND xcrun libtool -static -o "${KILN_STAGE}/${KILN_SDK}-core.a"
    $<TARGET_FILE:simitl_core> $<TARGET_FILE:kiln_config>
  DEPENDS simitl_core kiln_config VERBATIM)

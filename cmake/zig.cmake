# Keep try_compile on the same toolchain as the final link.
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES DOS_ZIG DOS_TARGET)
set(CMAKE_C_COMPILER "${DOS_ZIG}")
set(CMAKE_C_COMPILER_ARG1 "cc -target ${DOS_TARGET}")
set(CMAKE_AR "${DOS_ZIG}")
set(CMAKE_RANLIB ":")
set(CMAKE_RC_COMPILER "${DOS_ZIG}")
if(CMAKE_SYSTEM_NAME STREQUAL "Darwin")
    # Leave headers and system stubs to Zig even when Xcode is installed.
    set(CMAKE_OSX_SYSROOT "" CACHE STRING "" FORCE)
endif()
# Zig drives its own linker and rejects CMake's --dependency-file switch.
set(CMAKE_LINK_DEPENDS_USE_LINKER FALSE)
set(CMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH OFF)
set(CMAKE_FIND_USE_CMAKE_SYSTEM_PATH OFF)

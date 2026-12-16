cmake_minimum_required(VERSION 3.24)
project(DOSDependencies NONE)
get_filename_component(deps "${CMAKE_CURRENT_SOURCE_DIR}/../.work/deps" ABSOLUTE)
set(cpm "${deps}/CPM-0.42.0.cmake")
file(DOWNLOAD https://github.com/cpm-cmake/CPM.cmake/releases/download/v0.42.0/CPM.cmake
    "${cpm}" EXPECTED_HASH SHA256=2020b4fc42dba44817983e06342e682ecfc3d2f484a581f11cc5731fbe4dce8a
    TLS_VERIFY ON)
include("${cpm}")

# Publish complete downloads only. Never let FetchContent replace an existing checkout.
file(LOCK "${deps}/bootstrap.lock" GUARD PROCESS TIMEOUT 300)
function(local_package name dest)
    if(EXISTS "${deps}/${dest}")
        CPMAddPackage(NAME ${name} SOURCE_DIR "${deps}/${dest}" DOWNLOAD_ONLY YES)
    else()
        CPMAddPackage(NAME ${name} DOWNLOAD_ONLY YES NO_CACHE YES ${ARGN})
        file(RENAME "${${name}_SOURCE_DIR}" "${deps}/${dest}")
    endif()
endfunction()

local_package(pcrecomp pcrecomp GITHUB_REPOSITORY sp00nznet/pcrecomp
    GIT_TAG f7aa4db1528c87ef63e4877f619307913e577944)
local_package(SDL3 SDL-3.2.30
    URL https://codeload.github.com/libsdl-org/SDL/tar.gz/refs/tags/release-3.2.30
    URL_HASH SHA256=8bfb8f70a72f216dff66cde64b9d7b863d5e8aa46be7f2fd400d7f1f9baafe76)

if(BOOTSTRAP)
    include(unicorn.cmake)
endif()

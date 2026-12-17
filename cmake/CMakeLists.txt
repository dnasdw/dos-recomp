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

find_package(Git REQUIRED)
set(pc_branch dos-recomp)
file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/pcrecomp.rev" pc_revision LIMIT_COUNT 1)
set(pc_url https://github.com/soarqin/pcrecomp.git)
if(NOT EXISTS "${deps}/pcrecomp" AND EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/../.git")
    # Match an SSH checkout of DOS Ports. Public builds need no SSH key.
    execute_process(COMMAND "${GIT_EXECUTABLE}" remote get-url origin
        WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}/.."
        OUTPUT_VARIABLE origin ERROR_QUIET)
    if(origin MATCHES "^(git@github[.]com:|ssh://git@github[.]com/)")
        set(pc_url git@github.com:soarqin/pcrecomp.git)
    endif()
endif()

# Only the staged clone runs these commands. The branch may have advanced
# since this revision of DOS Ports, so keep its history and build the pin.
local_package(pcrecomp pcrecomp GIT_REPOSITORY "${pc_url}"
    GIT_TAG "${pc_branch}" GIT_SHALLOW FALSE
    PATCH_COMMAND "${GIT_EXECUTABLE}" merge-base --is-ancestor "${pc_revision}" "origin/${pc_branch}"
    COMMAND "${GIT_EXECUTABLE}" checkout -B "${pc_branch}" "${pc_revision}"
    COMMAND "${GIT_EXECUTABLE}" branch --set-upstream-to=origin/${pc_branch})
local_package(SDL3 SDL-3.2.30
    URL https://codeload.github.com/libsdl-org/SDL/tar.gz/refs/tags/release-3.2.30
    URL_HASH SHA256=8bfb8f70a72f216dff66cde64b9d7b863d5e8aa46be7f2fd400d7f1f9baafe76)
local_package(NukedOPL3 Nuked-OPL3-267ec689
    URL https://codeload.github.com/nukeykt/Nuked-OPL3/tar.gz/267ec689abd2792469698a85bec1ebb4d57254ce
    URL_HASH SHA256=718015e55df5be039a6539c49dc2cbe60285009a4c165ed6cdbb220973f295f7)
local_package(FluidLite FluidLite-4a01cf1c
    URL https://codeload.github.com/divideconcept/FluidLite/tar.gz/4a01cf1c67419e71da971d209f2855bbf4f3bab8
    URL_HASH SHA256=857961774ba3522dd3463def14597b69c60466d27f57ba90710488bc99c52f7f)

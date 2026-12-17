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

# Verify the upstream files before making them available to the build.
function(dependency_file name url sha)
    set(path "${deps}/${name}")
    if(EXISTS "${path}")
        file(SHA256 "${path}" actual)
        if(actual STREQUAL sha)
            return()
        endif()
    endif()
    file(DOWNLOAD "${url}" "${path}.part" EXPECTED_HASH SHA256=${sha} TLS_VERIFY ON)
    file(RENAME "${path}.part" "${path}")
endfunction()

if(DOS_CD_AUDIO)
    dependency_file(stb/stb_vorbis.c
        https://raw.githubusercontent.com/nothings/stb/033efa1bcb750136ac98e997d53833b758e0089b/stb_vorbis.c
        97a8febc738e6a29fafc8d8bc557c7f17ad3db7ba6544485f59395cc6008b764)
endif()

# Only these MIT-licensed model files and the 2-op GM bank are needed.
set(models "https://raw.githubusercontent.com/Wohlstand/libADLMIDI/f742a3af174e6e3758d1519d227ae792ae5c6689/src/models")
set(bank "https://raw.githubusercontent.com/Wohlstand/TheFatManOPL/f50ef8e4248b8475a6b2d6bebd85f65e056777e5")
dependency_file(midi/model_ail.c "${models}/model_ail.c"
    2f03fc263549a0e990a03557e52765997150f968267e60735888cfbd00da35d0)
dependency_file(midi/opl_models.h "${models}/opl_models.h"
    ea296dd3a7b3018082c87318db5672250c950db0faf91dc90808a9b5923943df)
dependency_file(midi/models-LICENSE.txt "${models}/LICENSE.txt"
    eb4dfef15d608777eb3882affe675c16d4651e85cf9da04269b8006cd17321a9)
dependency_file(midi/fatman-2op.wopl "${bank}/fatman-2op.wopl"
    74e9a26abb6ec3c1e9c446724775ff999b3077276dcffc27ba04fb3c29e12a45)
dependency_file(midi/bank-LICENSE.txt "${bank}/LICENSE.txt"
    113debfac0bb31c5b65dda0c246ce932ca6870f9528cb7c2efc9c613e97e2b23)

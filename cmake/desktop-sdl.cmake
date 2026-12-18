# Use the same SDL headers as the source builds. Desktop binaries include
# the native display and audio backends without requiring a host SDK.
set(sdl_dir "${CMAKE_SOURCE_DIR}/.work/deps/desktop")
set(sdl_arch "${CMAKE_SYSTEM_PROCESSOR}")
file(MAKE_DIRECTORY "${sdl_dir}")
file(LOCK "${sdl_dir}/bootstrap.lock" TIMEOUT 300)
add_library(SDL3::SDL3 SHARED IMPORTED)
set_target_properties(SDL3::SDL3 PROPERTIES
    INTERFACE_INCLUDE_DIRECTORIES "${CMAKE_SOURCE_DIR}/.work/deps/SDL-3.2.30/include")

function(conda_library package sha member dest)
    get_filename_component(name "${package}" NAME)
    set(archive "${sdl_dir}/${name}.conda")
    file(DOWNLOAD "https://conda.anaconda.org/conda-forge/${package}.conda"
        "${archive}" EXPECTED_HASH SHA256=${sha} TLS_VERIFY ON)
    file(ARCHIVE_EXTRACT INPUT "${archive}" DESTINATION "${sdl_dir}"
        PATTERNS "pkg-${name}.tar.zst")
    # Both architectures use identical library names. Keep the inputs to
    # configure_file distinct so switching targets cannot invalidate a build.
    file(ARCHIVE_EXTRACT INPUT "${sdl_dir}/pkg-${name}.tar.zst" DESTINATION "${sdl_dir}/${name}"
        PATTERNS "lib/${member}")
    configure_file("${sdl_dir}/${name}/lib/${member}" "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${dest}" COPYONLY)
endfunction()

if(WIN32)
    if(sdl_arch STREQUAL "x86_64")
        set(sdl_arch x64)
    else()
        set(sdl_arch arm64)
    endif()
    set(archive "${sdl_dir}/SDL3-devel-3.2.30-VC.zip")
    file(DOWNLOAD "https://github.com/libsdl-org/SDL/releases/download/release-3.2.30/SDL3-devel-3.2.30-VC.zip"
        "${archive}" EXPECTED_HASH SHA256=3a93c2182ddaf64692a8907928e6a54467f0f7c1caddf3019cfa69fbf1dfe3f2
        TLS_VERIFY ON)
    set(lib "SDL3-3.2.30/lib/${sdl_arch}")
    file(ARCHIVE_EXTRACT INPUT "${archive}" DESTINATION "${sdl_dir}"
        PATTERNS "${lib}/SDL3.dll" "${lib}/SDL3.lib")
    set(sdl_name SDL3.dll)
    configure_file("${sdl_dir}/${lib}/SDL3.dll" "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/SDL3.dll" COPYONLY)
    set_target_properties(SDL3::SDL3 PROPERTIES IMPORTED_IMPLIB "${sdl_dir}/${lib}/SDL3.lib")
elseif(APPLE)
    set(sdl_name libSDL3.0.dylib)
    if(sdl_arch STREQUAL "x86_64")
        conda_library(osx-64/sdl3-3.2.30-h59d2431_0
            0cfb0e6feebc9f23a42750347d98ca0058d42acc19cf9d1b185b4af26bdf7c26
            ${sdl_name} ${sdl_name})
    else()
        conda_library(osx-arm64/sdl3-3.2.30-h6fa9c73_0
            06c6f18b5e92eb0fab77066de8dd86c46df5a77b1bef087431eca49693a6e929
            ${sdl_name} ${sdl_name})
    endif()
else()
    set(sdl_name libSDL3.so.0)
    if(sdl_arch STREQUAL "x86_64")
        conda_library(linux-64/sdl3-3.2.30-h3b84278_0
            baff0dc170b83d2633093e25878d51db65a5d68200f1242db894fcd64e73a9f6
            libSDL3.so.0.2.30 ${sdl_name})
        conda_library(linux-64/libiconv-1.18-h0cb94f2_3
            f943117edb9cd4d9c61cc972eee5a34291dc55ea7a6e9e38da104995841cbcb6
            libiconv.so.2.7.0 libiconv.so.2)
    else()
        conda_library(linux-aarch64/sdl3-3.2.30-h3d544e7_0
            64011fb1b88a16bb36bc520acdcf408a8c94a3a6ebf1b3efed16a8f173027e92
            libSDL3.so.0.2.30 ${sdl_name})
        conda_library(linux-aarch64/libiconv-1.18-h1ea5142_3
            d22c666eb887afd2119aac2110e23a0e817e9391bda99293421f7c46dab1564c
            libiconv.so.2.7.0 libiconv.so.2)
    endif()
    set(desktop_libraries "libiconv.so.2\n")
endif()
set_target_properties(SDL3::SDL3 PROPERTIES IMPORTED_LOCATION "${CMAKE_RUNTIME_OUTPUT_DIRECTORY}/${sdl_name}")
string(APPEND desktop_libraries "${sdl_name}\n")
file(LOCK "${sdl_dir}/bootstrap.lock" RELEASE)

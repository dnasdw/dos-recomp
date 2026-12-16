if(ANDROID)
    set(shared ON)
    set(static OFF)
else()
    set(shared OFF)
    set(static ON)
endif()
CPMAddPackage(NAME SDL3 SOURCE_DIR "${CMAKE_SOURCE_DIR}/.work/deps/SDL-3.2.30"
    OPTIONS "SDL_SHARED ${shared}" "SDL_STATIC ${static}" "SDL_TEST_LIBRARY OFF"
            "SDL_TESTS OFF" "SDL_EXAMPLES OFF" "SDL_INSTALL OFF" "SDL_INSTALL_DOCS OFF")

add_library(angel2_core OBJECT src/host.c "${GENERATED}/images.c" "${GENERATED}/notices.c")
foreach(module IN ITEMS 0 1 21 23 25 27 29 33 35 37 44 46)
    target_sources(angel2_core PRIVATE "${GENERATED}/m${module}.c")
endforeach()
target_include_directories(angel2_core PUBLIC src)
target_link_libraries(angel2_core PUBLIC recomp16 opl3 SDL3::SDL3)

if(ANDROID)
    add_library(Angel2 SHARED src/main.c)
    set_target_properties(Angel2 PROPERTIES OUTPUT_NAME main)
else()
    add_executable(Angel2 WIN32 src/main.c)
endif()
target_link_libraries(Angel2 PRIVATE angel2_core)

set(assets "${GENERATED}/assets")
if(EMSCRIPTEN OR IOS OR ANDROID)
    if(NOT EXISTS "${assets}/UN.SWF")
        message(FATAL_ERROR "Stage assets with uv run --locked build.py angel2 --game <directory> --generate-only --package-assets")
    endif()
    file(GLOB resources CONFIGURE_DEPENDS "${assets}/*.SWF" "${assets}/SET.TXT")
endif()
if(EMSCRIPTEN)
    set_target_properties(Angel2 PROPERTIES SUFFIX ".html")
    set(shell "${CMAKE_CURRENT_SOURCE_DIR}/web/shell.html")
    set_property(TARGET Angel2 APPEND PROPERTY LINK_DEPENDS "${shell}" ${resources})
    target_link_options(Angel2 PRIVATE
        "SHELL:--preload-file '${assets}@/'" "SHELL:--shell-file '${shell}'"
        -sALLOW_MEMORY_GROWTH=1 -sSTACK_SIZE=1048576 -lidbfs.js
        -sEXPORTED_RUNTIME_METHODS=FS,IDBFS,addRunDependency,removeRunDependency)
elseif(IOS)
    enable_language(OBJC)
    target_sources(Angel2 PRIVATE ios/SceneDelegate.m ${resources})
    set_source_files_properties(${resources} PROPERTIES MACOSX_PACKAGE_LOCATION Resources)
    set_target_properties(Angel2 PROPERTIES
        MACOSX_BUNDLE_INFO_PLIST "${CMAKE_CURRENT_SOURCE_DIR}/ios/Info.plist.in"
        XCODE_ATTRIBUTE_CLANG_ENABLE_OBJC_ARC YES
        MACOSX_BUNDLE TRUE MACOSX_BUNDLE_GUI_IDENTIFIER "org.dosports.angel2"
        MACOSX_BUNDLE_BUNDLE_VERSION 1 MACOSX_BUNDLE_SHORT_VERSION_STRING "1.0"
        XCODE_ATTRIBUTE_PRODUCT_BUNDLE_IDENTIFIER "org.dosports.angel2"
        XCODE_ATTRIBUTE_TARGETED_DEVICE_FAMILY "1,2")
elseif(NOT ANDROID)
    add_executable(angel2_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(angel2_rules PRIVATE angel2_core)
endif()

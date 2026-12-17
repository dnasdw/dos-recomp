add_dos_port(Ed3Native 0 1 2 3 4 5 6 7 8 9)
add_cd_audio(ed3_core)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(ed3_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(ed3_rules PRIVATE ed3_core)

    # Link the same image objects as the game. An archive lets the test supply
    # the CPU callbacks without pulling in the SDL host and its DOS services.
    add_library(ed3_images STATIC EXCLUDE_FROM_ALL $<TARGET_OBJECTS:ed3_core>)
    add_library(ed3_paths MODULE EXCLUDE_FROM_ALL tests/paths.c)
    target_link_libraries(ed3_paths PRIVATE ed3_images recomp16)
    target_include_directories(ed3_paths PRIVATE "${CMAKE_SOURCE_DIR}/common" src)
    set_target_properties(ed3_paths PROPERTIES PREFIX "" WINDOWS_EXPORT_ALL_SYMBOLS ON)
endif()

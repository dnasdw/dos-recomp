add_dos_port(Ed3Native 0 1 2 3 4 5 6 7 8 9)
add_cd_audio(ed3_core)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(ed3_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(ed3_rules PRIVATE ed3_core)
endif()

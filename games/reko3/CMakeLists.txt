add_dos_port(Reko3Native 0 1 2 3 4 5 6)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(reko3_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(reko3_rules PRIVATE reko3_core)
endif()

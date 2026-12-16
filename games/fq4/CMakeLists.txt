add_dos_port(Fq4Native 0 1 2)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(fq4_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(fq4_rules PRIVATE fq4_core)
endif()

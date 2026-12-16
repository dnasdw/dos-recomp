add_dos_port(SwdaNative 0 1 2 3)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(swda_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(swda_rules PRIVATE swda_core)
endif()

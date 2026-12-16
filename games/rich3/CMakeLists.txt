add_dos_port(Rich3Native 0)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(rich3_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(rich3_rules PRIVATE rich3_core)
endif()

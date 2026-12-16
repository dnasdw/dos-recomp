add_dos_port(Koukai2Native 0 1 2 3 4)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(koukai2_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(koukai2_rules PRIVATE koukai2_core)
endif()

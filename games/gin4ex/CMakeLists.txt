add_dos_port(Gin4exNative 0 1 2 3 4 5 6 7 8 9 10 11)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(gin4ex_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(gin4ex_rules PRIVATE gin4ex_core)
endif()

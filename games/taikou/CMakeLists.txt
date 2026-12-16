add_dos_port(TaikouNative 0 1 2 3 4)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(taikou_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(taikou_rules PRIVATE taikou_core)
endif()

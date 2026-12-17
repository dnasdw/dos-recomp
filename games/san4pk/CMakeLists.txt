add_dos_port(San4pkNative 0 1 2 3 4 5)

if(NOT ANDROID AND NOT IOS AND NOT EMSCRIPTEN)
    add_executable(san4pk_rules EXCLUDE_FROM_ALL tests/rules.c)
    target_link_libraries(san4pk_rules PRIVATE san4pk_core)
endif()

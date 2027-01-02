add_library(astraheal STATIC
    src/astraheal.c
)

target_include_directories(astraheal PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/include
)

target_compile_options(astraheal PRIVATE
    -Wall
    -Wextra
    -Wpedantic
    -Werror
)

add_executable(astraheal_demo
    src/demo.c
)

target_link_libraries(astraheal_demo PRIVATE
    astraheal
)

add_executable(astraheal_tests
    tests/test_astraheal.c
)

target_compile_options(astraheal_tests PRIVATE
    -UNDEBUG
)

target_link_libraries(astraheal_tests PRIVATE
    astraheal
)

add_test(
    NAME embedded_fault_tolerance
    COMMAND astraheal_tests
)

option(
    ASTRAHEAL_FREERTOS
    "Build FreeRTOS POSIX mission"
    OFF
)

if(ASTRAHEAL_FREERTOS)
    add_compile_definitions(_GNU_SOURCE)

    add_library(freertos_config INTERFACE)

    target_include_directories(
        freertos_config SYSTEM INTERFACE
        ${CMAKE_CURRENT_SOURCE_DIR}/config
    )

    set(FREERTOS_PORT GCC_POSIX CACHE STRING "" FORCE)

    add_subdirectory(
        third_party/FreeRTOS-Kernel
    )

    add_executable(astraheal_rtos
        freertos/mission_rtos.c
    )

    target_link_libraries(
        astraheal_rtos PRIVATE
        astraheal
        freertos_kernel
    )

endif()

target_sources(astraheal PRIVATE
    src/secded.c
)

add_executable(astraheal_ecc_tests
    tests/test_secded.c
)

target_compile_options(astraheal_ecc_tests PRIVATE
    -UNDEBUG
)

target_link_libraries(astraheal_ecc_tests PRIVATE
    astraheal
)

add_test(
    NAME embedded_secded
    COMMAND astraheal_ecc_tests
)

target_sources(astraheal PRIVATE
    src/protected_memory.c
)

add_executable(astraheal_memory_tests
    tests/test_memory.c
)

target_compile_options(astraheal_memory_tests PRIVATE
    -UNDEBUG
)

target_link_libraries(astraheal_memory_tests PRIVATE
    astraheal
)

add_test(
    NAME embedded_protected_memory
    COMMAND astraheal_memory_tests
)

target_sources(astraheal PRIVATE
    src/controller.c
    src/mission.c
)

add_executable(astraheal_controller_tests
    tests/test_controller.c
)

target_compile_options(astraheal_controller_tests PRIVATE
    -UNDEBUG
)

target_link_libraries(astraheal_controller_tests PRIVATE
    astraheal
)

add_test(
    NAME embedded_autonomous_controller
    COMMAND astraheal_controller_tests
)

target_sources(astraheal PRIVATE
    src/ahv2_selector.c
)

add_executable(astraheal_v2_selector_tests
    tests/test_ahv2_selector.c
)

target_compile_options(astraheal_v2_selector_tests PRIVATE
    -UNDEBUG
)

target_link_libraries(astraheal_v2_selector_tests PRIVATE
    astraheal
)

add_test(
    NAME embedded_v2_selector
    COMMAND astraheal_v2_selector_tests
)

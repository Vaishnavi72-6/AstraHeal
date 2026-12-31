# CMake generated Testfile for 
# Source directory: /home/vaishnavi/AstraHeal/embedded
# Build directory: /home/vaishnavi/AstraHeal/build-rtos/embedded
# 
# This file includes the relevant testing commands required for 
# testing this directory and lists subdirectories to be tested as well.
add_test(embedded_fault_tolerance "/home/vaishnavi/AstraHeal/build-rtos/embedded/astraheal_tests")
set_tests_properties(embedded_fault_tolerance PROPERTIES  _BACKTRACE_TRIPLES "/home/vaishnavi/AstraHeal/embedded/CMakeLists.txt;36;add_test;/home/vaishnavi/AstraHeal/embedded/CMakeLists.txt;0;")
add_test(embedded_secded "/home/vaishnavi/AstraHeal/build-rtos/embedded/astraheal_ecc_tests")
set_tests_properties(embedded_secded PROPERTIES  _BACKTRACE_TRIPLES "/home/vaishnavi/AstraHeal/embedded/CMakeLists.txt;92;add_test;/home/vaishnavi/AstraHeal/embedded/CMakeLists.txt;0;")
add_test(embedded_protected_memory "/home/vaishnavi/AstraHeal/build-rtos/embedded/astraheal_memory_tests")
set_tests_properties(embedded_protected_memory PROPERTIES  _BACKTRACE_TRIPLES "/home/vaishnavi/AstraHeal/embedded/CMakeLists.txt;113;add_test;/home/vaishnavi/AstraHeal/embedded/CMakeLists.txt;0;")
subdirs("third_party/FreeRTOS-Kernel")

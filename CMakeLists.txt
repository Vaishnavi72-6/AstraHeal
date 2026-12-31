cmake_minimum_required(VERSION 3.16)

project(AstraHeal VERSION 1.0 LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS ON)

enable_testing()

add_subdirectory(embedded)

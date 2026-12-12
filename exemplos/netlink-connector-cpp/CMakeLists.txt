cmake_minimum_required(VERSION 3.20)

project(netlink_connector_cpp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(ucon_cpp ucon_cpp.cpp)
add_executable(proc_events proc_events.cpp)

foreach(target IN ITEMS ucon_cpp proc_events)
    target_compile_options(${target} PRIVATE
        -Wall
        -Wextra
        -Wpedantic
        -Wconversion
        -Wsign-conversion
    )
endforeach()

cmake_minimum_required(VERSION 3.25)
project(ExemploSoma LANGUAGES CXX)

add_library(soma STATIC src/soma.cpp)
target_include_directories(soma PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/include")
target_compile_features(soma PUBLIC cxx_std_20)

add_executable(soma_cli src/main.cpp)
target_link_libraries(soma_cli PRIVATE soma)

option(SOMA_COM_LIBXML2 "Vincular soma_cli à libxml2" OFF)
if(SOMA_COM_LIBXML2)
    find_package(LibXml2 REQUIRED)
    target_link_libraries(soma_cli PRIVATE LibXml2::LibXml2)
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(soma_test tests/soma_test.cpp)
    target_link_libraries(soma_test PRIVATE soma)
    add_test(NAME soma_resultado COMMAND soma_test)
endif()

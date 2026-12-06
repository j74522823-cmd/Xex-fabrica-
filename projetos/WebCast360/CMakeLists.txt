cmake_minimum_required(VERSION 3.25)
project(WebCast360 C)

add_executable(WebCast360 main.c)
set_target_properties(WebCast360 PROPERTIES C_STANDARD 17 C_EXTENSIONS ON)
target_compile_options(WebCast360 PRIVATE -Wall -Wextra)
xsdk_add_xex(WebCast360 NAME "WebCast360")

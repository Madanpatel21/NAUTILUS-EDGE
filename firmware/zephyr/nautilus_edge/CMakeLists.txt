# NAUTILUS EDGE — Zephyr application (native_posix_64 + qemu_cortex_m3).
# Reuses the portable C11 core from firmware/src (same code as POSIX sim and
# the STM32/ESP32 HAL targets), so CI validates it on host and emulated ARM.
cmake_minimum_required(VERSION 3.20.0)

find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(nautilus_edge_zephyr)

option(NAU_DEMO_STALL "Inject the acquisition-stall watchdog demo" ON)

target_include_directories(app PRIVATE ${CMAKE_CURRENT_SOURCE_DIR}/../../include)
target_sources(app PRIVATE
    src/main.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../../src/nautilus_core.c
)

if(NOT NAU_DEMO_STALL)
    target_compile_definitions(app PRIVATE NAU_NO_DEMO_STALL)
endif()

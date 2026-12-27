add_executable(nautilus_rtos_sim rtos_sim.c)
target_link_libraries(nautilus_rtos_sim PRIVATE nautilus_core)
add_test(NAME rtos_normal COMMAND nautilus_rtos_sim normal 2)
add_test(NAME rtos_stall_supervision COMMAND ${CMAKE_COMMAND} -E env sh -c "$<TARGET_FILE:nautilus_rtos_sim> stall 3 | grep -q supervisor_resets=1")

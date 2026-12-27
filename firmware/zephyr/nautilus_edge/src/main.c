/* NAUTILUS EDGE — Zephyr RTOS demo application (Roadmap H1 #8).
 *
 * Same architecture as firmware/rtos_sim (POSIX pthreads model), now on real
 * Zephyr threads so the identical portable core (firmware/src/nautilus_core.c)
 * can be validated on native_posix_64 and emulated ARM (qemu_cortex_m3)
 * before hardware exists:
 *
 *   acquisition thread --(k_msgq)--> processing thread (baseline + health)
 *   supervisor thread: watchdog-style liveness check on the acquisition
 *   thread; a one-time injected stall (~0.9 s in, 1.5 s long) demonstrates
 *   starvation detection exactly as in the POSIX sim.
 *
 * float values are printed scaled (x10) as integers: printk float support
 * is libc-dependent and this keeps output identical on host and ARM/QEMU.
 */
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/printk.h>

#include "nautilus_core.h"

#define ACQ_PERIOD_MS    50
#define SUPERVISOR_PERIOD_MS 200
#define PRINT_EVERY_FRAMES 20

K_MSGQ_DEFINE(frame_q, sizeof(nau_sensor_frame_t), 16, 4);

static atomic_t last_acq_ms;
static atomic_t acquired, processed, faults, resets;
static atomic_t last_health_x10, last_temp_x10, last_vib_x10;
static volatile uint8_t stall_injected;
static volatile uint8_t reset_reported;

static void acquisition_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1); ARG_UNUSED(p2); ARG_UNUSED(p3);
    nau_virtual_sensor_t vs;
    nau_virtual_init(&vs, 42, NAU_MODE_NORMAL);
    uint32_t tick = 0;

    while (1) {
        tick++;
#ifndef NAU_NO_DEMO_STALL
        if (!stall_injected && k_uptime_get_32() >= 900) {
            stall_injected = 1;
            printk("[DEMO] acquisition thread stalled (injected, 1500 ms)\n");
            k_msleep(1500);
            printk("[DEMO] acquisition thread resumed\n");
        }
#endif
        if (tick == 400) { /* ~20 s in: developing fault for longer runs */
            vs.mode = NAU_MODE_FAULT;
            printk("[DEMO] virtual sensor switched to FAULT (degradation ramping)\n");
        }
        nau_sensor_frame_t f;
        nau_virtual_step(&vs, &f);
        if (f.sensor_online) {
            if (k_msgq_put(&frame_q, &f, K_NO_WAIT) == 0) {
                atomic_inc(&acquired);
            }
        }
        atomic_set(&last_acq_ms, (atomic_val_t)k_uptime_get_32());
        k_msleep(ACQ_PERIOD_MS);
    }
}

static void processing_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1); ARG_UNUSED(p2); ARG_UNUSED(p3);
    nau_baseline_t base;
    nau_baseline_init(&base);
    uint32_t n = 0;
    int prev_alarm = 0;

    while (1) {
        nau_sensor_frame_t f;
        if (k_msgq_get(&frame_q, &f, K_FOREVER) != 0) {
            continue;
        }
        nau_baseline_learn(&base, &f);
        nau_health_t h = nau_assess_health(&base, &f);
        n++;
        atomic_inc(&processed);
        atomic_set(&last_health_x10, (atomic_val_t)(h.health_score * 10.0f));
        atomic_set(&last_temp_x10, (atomic_val_t)(f.temperature_c * 10.0f));
        atomic_set(&last_vib_x10, (atomic_val_t)(f.vibration_mm_s * 10.0f));
        int alarm = (h.temp_alarm || h.vib_alarm || h.sensor_fault);
        if (alarm) {
            atomic_inc(&faults);
        }
        if (alarm && !prev_alarm) {
            printk("[ALARM] temp_alarm=%d vib_alarm=%d sensor_fault=%d health_x10=%d\n",
                   h.temp_alarm, h.vib_alarm, h.sensor_fault,
                   (int)(h.health_score * 10.0f));
        }
        prev_alarm = alarm;
        if ((n % PRINT_EVERY_FRAMES) == 0) {
            printk("frame %u temp_x10=%d vib_x10=%d health_x10=%d\n", n,
                   (int)(f.temperature_c * 10.0f), (int)(f.vibration_mm_s * 10.0f),
                   (int)(h.health_score * 10.0f));
        }
    }
}

static void supervisor_thread(void *p1, void *p2, void *p3)
{
    ARG_UNUSED(p1); ARG_UNUSED(p2); ARG_UNUSED(p3);
    uint32_t iter = 0;

    while (1) {
        k_msleep(SUPERVISOR_PERIOD_MS);
        iter++;
        uint32_t now = k_uptime_get_32();
        uint32_t last = (uint32_t)atomic_get(&last_acq_ms);
        if (!reset_reported && atomic_get(&acquired) > 5 &&
            last != 0 && (now - last) > 600) {
            reset_reported = 1;
            atomic_inc(&resets);
            printk("[SUPERVISOR] watchdog: acquisition starved >600ms -> simulated node reset event\n");
        }
        if ((iter % 25) == 0) { /* every ~5 s */
            printk("NAU STATUS acq=%ld proc=%ld faults=%ld resets=%ld "
                   "temp_x10=%ld vib_x10=%ld health_x10=%ld uptime_ms=%u\n",
                   (long)atomic_get(&acquired), (long)atomic_get(&processed),
                   (long)atomic_get(&faults), (long)atomic_get(&resets),
                   (long)atomic_get(&last_temp_x10), (long)atomic_get(&last_vib_x10),
                   (long)atomic_get(&last_health_x10), now);
        }
    }
}

K_THREAD_STACK_DEFINE(acq_stack, 4096);
K_THREAD_STACK_DEFINE(proc_stack, 4096);
K_THREAD_STACK_DEFINE(sup_stack, 2048);
static struct k_thread acq_thread_data, proc_thread_data, sup_thread_data;

int main(void)
{
    printk("\nNAUTILUS EDGE ZEPHYR DEMO START\n");
    printk("board=%s\n", CONFIG_BOARD);

    k_thread_create(&acq_thread_data, acq_stack, K_THREAD_STACK_SIZEOF(acq_stack),
                    acquisition_thread, NULL, NULL, NULL, 5, 0, K_NO_WAIT);
    k_thread_create(&proc_thread_data, proc_stack, K_THREAD_STACK_SIZEOF(proc_stack),
                    processing_thread, NULL, NULL, NULL, 6, 0, K_NO_WAIT);
    k_thread_create(&sup_thread_data, sup_stack, K_THREAD_STACK_SIZEOF(sup_stack),
                    supervisor_thread, NULL, NULL, NULL, 4, 0, K_NO_WAIT);
    k_thread_name_set(&acq_thread_data, "acquisition");
    k_thread_name_set(&proc_thread_data, "processing");
    k_thread_name_set(&sup_thread_data, "supervisor");
    return 0;
}

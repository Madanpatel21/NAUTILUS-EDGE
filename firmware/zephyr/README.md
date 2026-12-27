# NAUTILUS EDGE — Zephyr RTOS validation (Roadmap H1 #8)

The portable C11 core (`firmware/src/nautilus_core.c`) already runs in three
host contexts (CTest suite, pthread RTOS model, HAL stub compile-checks).
This directory adds the first **pre-hardware RTOS validation**: the same core
compiled into a Zephyr application and run on

- **`native_posix_64`** — Zephyr kernel on the host (host GCC, no SDK needed), and
- **`qemu_cortex_m3`** — ARM Cortex-M3 under QEMU (`lm3s6965evb` machine),

via the “Zephyr (native_posix + QEMU ARM)” GitHub Actions workflow, which
builds both targets and asserts the demo banner, frame output and the
watchdog-supervisor event in the console log.

## Layout

| Path | What |
|---|---|
| `nautilus_edge/src/main.c` | Zephyr app: acquisition / processing / supervisor threads (+ message queue), mirroring `firmware/rtos_sim/` |
| `nautilus_edge/CMakeLists.txt` | Zephyr boilerplate; pulls in `../../src/nautilus_core.c` unchanged |
| `nautilus_edge/prj.conf`, `prj_qemu_cortex_m3.conf` | Board configs (newlib libc on ARM for `sqrtf`/`qsort`/`snprintf`) |
| `../../west.yml` | Workspace manifest (this repo; Zephyr pinned to LTS v3.7.0) |

## Build & run locally

```sh
pip install west
sudo apt-get install -y cmake ninja-build device-tree-compiler   # + gcc-arm-none-eabi qemu-system-arm for ARM

west init -l        # anchor workspace at this repo (creates .west/, zephyr/, modules/)
west update         # fetch Zephyr v3.7.0 + modules per west.yml

# Host (native_posix_64):
west build -b native_posix_64 -d build-native firmware/zephyr/nautilus_edge -- -DZEPHYR_TOOLCHAIN_VARIANT=host
timeout 15 ./build-native/zephyr/zephyr.exe

# Emulated ARM (QEMU):
ZEPHYR_TOOLCHAIN_VARIANT=gnuarmemb GNUARMEMB_TOOLCHAIN_PATH=/usr \
  west build -b qemu_cortex_m3 -d build-qemu firmware/zephyr/nautilus_edge
timeout 20 west qemu -d build-qemu
```

Expected console evidence: `NAUTILUS EDGE ZEPHYR DEMO START`, periodic
`frame N temp_x10=…` lines, `NAU STATUS …` summaries every ~5 s, and — from
the injected acquisition stall — `[SUPERVISOR] watchdog: acquisition starved
>600ms -> simulated node reset event`. After ~20 s the virtual sensor enters
the FAULT ramp and `[ALARM]` lines appear. Floats are printed scaled ×10 as
integers (printk float formatting is libc-dependent).

Disable the stall demo with `-DNAU_DEMO_STALL=OFF`.

## Honest scope

- This validates the **core + thread topology** on a real RTOS kernel and an
  emulated Cortex-M3. It does **not** validate STM32H7 board support,
  drivers, timing on target, or power — those remain B1/B6 hardware gates.
- The Zephyr SDK is avoided in CI (host toolchain for posix; distro
  `gcc-arm-none-eabi` via the `gnuarmemb` variant for ARM).
- Renode could substitute for QEMU later; QEMU is what CI uses today.
- Local validation (Dec 2026, sandbox): native_posix_64 built with the host toolchain and run for real — banner, frames, supervisor watchdog event and FAULT-ramp alarms all confirmed in console output. The qemu_cortex_m3 build/run was not exercisable in the sandbox (no ARM toolchain/QEMU); its first CI run is the remaining proof.
- Zephyr is pinned to v3.7.0 LTS; bumping the pin in `west.yml` is the
  upgrade path (re-run CI after any bump).

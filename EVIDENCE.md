# FlightCheck: verified evidence

All results below were produced on 25 Nov 2026 on a Linux host, using the free QNX Everywhere non-commercial license for QNX SDP 8.0. No claim here is aspirational: every line was run and captured.

## Environment
- QNX SDP 8.0 baseline 8.0.0.00141T202311271501L, installed with QNX Software Center 2.0.4
- Toolchain: qcc, GCC 12.2.0, targets gcc_ntox86_64 (default) and gcc_ntoaarch64le
- QEMU: qemu-system-x86_64, installed on the host

## Unit tests
`python3 -m unittest discover -s tests -v` in this directory: 7 tests, all pass.

## flightcheck doctor
Run against the real SDP install:

```
FlightCheck doctor: QNX SDP 8.0 host report

[PASS] QNX_HOST
[PASS] QNX_TARGET
[PASS] qcc
[PASS] qemu-system-x86_64
[PASS] make
[PASS] python3
[PASS] qnx-license

Summary: 0 fail, 0 warn, 7 pass.
You are ready to build for QNX 8.0 in QEMU.
```

## qcc build
The scaffold from `flightcheck init heartbeat_server` compiled clean with the real qcc into an ELF 64-bit QNX binary (interpreter /usr/lib/ldqnx-64.so.2, 13,736 bytes).

## Client roundtrip (11 Dec 2026)
The scaffold now also generates `heartbeat_client.c`. On 11 Dec 2026 the fresh scaffold was rebuilt with the real qcc into two ELF 64-bit QNX binaries (interpreter /usr/lib/ldqnx-64.so.2): `heartbeat_server`, 13,728 bytes, and `heartbeat_client`, 9,568 bytes. `flightcheck check` reports no findings on either file. A fresh mkqnximage QEMU image carrying both binaries was booted with qemu-system-x86_64, using the IFS file as the QEMU kernel. Console output:

```
FLIGHTCHECK-DEMO-LAUNCH: starting /data/heartbeat_server
heartbeat_server ready on channel 1 at priority 21
FLIGHTCHECK-DEMO-LAUNCH: starting /data/heartbeat_client
FLIGHTCHECK-CLIENT: sent ping, got ok
Startup complete
QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64
```

The client opened the server by name with `name_open`, sent `ping` with `MsgSend`, and printed the `ok` reply from `MsgReply`. Message passing is now proven end to end on a live QNX 8.0 system, not only from the server side.

## flightcheck check
`flightcheck check heartbeat_server/main.c` reports no findings. Breaking the scaffold on purpose (busy wait with sleep, deleted error check) is flagged with FC002, FC003, and FC006, as the codelab shows.

## QEMU boot
A mkqnximage QEMU image carrying heartbeat_server on its data partition was booted with qemu-system-x86_64, using the IFS file as the QEMU kernel. Console output:

```
FLIGHTCHECK-DEMO-LAUNCH: starting /data/heartbeat_server
heartbeat_server ready on channel 1 at priority 21
Startup complete
QNX noname 8.0.0 2026/10/30-09:10:05EDT x86pc x86_64
```

The server created its channel, set FIFO priority 21, and blocked in MsgReceive on a live QNX 8.0 system.

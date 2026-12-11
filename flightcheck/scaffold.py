"""Scaffold a real-time QNX 8.0 C application that builds with qcc and runs in QEMU."""
import os

MAIN_C = r"""/*
 * {name}: a minimal real-time QNX 8.0 server.
 * Demonstrates channel based message passing and priority scheduling.
 */
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
#include <sys/neutrino.h>
#include <sys/dispatch.h>
#include <sys/iofunc.h>
#include <sched.h>

int main(int argc, char *argv[]) {{
    /* name_attach creates the channel and registers it under this name, so
       a client can find it with name_open. Default channel flags keep QNX
       priority inheritance: a client that blocks this server lends it its
       priority, which bounds inversion. */
    name_attach_t *attach = name_attach(0, "{name}", 0);
    if (attach == NULL) {{
        fprintf(stderr, "name_attach failed: %s\n", strerror(errno));
        return EXIT_FAILURE;
    }}
    int chid = attach->chid;

    struct sched_param params;
    params.sched_priority = 21;
    if (sched_setscheduler(0, SCHED_FIFO, &params) == -1) {{
        fprintf(stderr, "sched_setscheduler failed: %s\n", strerror(errno));
        return EXIT_FAILURE;
    }}

    printf("{name} ready on channel %d at priority %d\n", chid, params.sched_priority);
    fflush(stdout);

    char buffer[256];
    int rcvid;
    while (1) {{
        rcvid = MsgReceive(chid, buffer, sizeof(buffer), NULL);
        if (rcvid == -1) {{
            if (errno == EINTR) continue;
            fprintf(stderr, "MsgReceive failed: %s\n", strerror(errno));
            break;
        }}
        if (rcvid == 0) {{
            /* A pulse arrived. Handle _PULSE_CODE_DISCONNECT etc. here. */
            continue;
        }}
        /* TODO: parse the message in buffer, do the work, then MsgReply. */
        if (MsgReply(rcvid, EOK, "ok", 3) == -1) {{
            fprintf(stderr, "MsgReply failed: %s\n", strerror(errno));
        }}
    }}
    name_detach(attach, 0);
    return EXIT_SUCCESS;
}}
"""

CLIENT_C = r"""/*
 * heartbeat_client: a minimal QNX 8.0 client for the FlightCheck scaffold.
 * Opens the server by name, sends one message, and prints the reply.
 */
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <string.h>
#include <sys/neutrino.h>
#include <sys/dispatch.h>

int main(int argc, char *argv[]) {{
    int coid = name_open("{name}", 0);
    if (coid == -1) {{
        fprintf(stderr, "name_open failed: %s\n", strerror(errno));
        return EXIT_FAILURE;
    }}

    char reply[16] = {{0}};
    if (MsgSend(coid, "ping", 5, reply, sizeof(reply)) == -1) {{
        fprintf(stderr, "MsgSend failed: %s\n", strerror(errno));
        ConnectDetach(coid);
        return EXIT_FAILURE;
    }}

    printf("FLIGHTCHECK-CLIENT: sent ping, got %s\n", reply);
    fflush(stdout);
    ConnectDetach(coid);
    return EXIT_SUCCESS;
}}
"""

MAKEFILE = """# QNX 8.0 build. Requires QNX_HOST and QNX_TARGET from qnxsdp-env.sh.
CC = qcc
CFLAGS = -Vgcc_ntox86_64 -Wall -O2
TARGET = {name}
CLIENT = heartbeat_client

all: $(TARGET) $(CLIENT)

$(TARGET): main.c
\t$(CC) $(CFLAGS) -o $@ main.c

$(CLIENT): heartbeat_client.c
\t$(CC) $(CFLAGS) -o $@ heartbeat_client.c

clean:
\trm -f $(TARGET) $(CLIENT)

.PHONY: all clean
"""

RUN_QEMU = """#!/bin/sh
# Boot the scaffolded app with mkqnximage, the image builder in QNX SDP 8.0.
# Add {name} and heartbeat_client to the data partition in
# local/snippets/data_files.custom, launch them from
# local/snippets/post_start.custom, then boot with
# qemu-system-x86_64 -kernel output/ifs.bin. Full commands: codelab step 5.
echo "Build first:  make"
echo "Then follow codelab step 5 to build the QEMU image and run {name}."
"""

README = """# {name}

A real-time QNX 8.0 server scaffolded by FlightCheck, plus a small client
that exercises it end to end.

## Build
1. Install QNX SDP 8.0 via QNX Everywhere (free for non-commercial use).
2. Source the environment: `. $HOME/qnx800/qnxsdp-env.sh` (adjust to your install path).
3. Run `make`. This invokes qcc for the x86_64 QNX target and builds both
   `{name}` and `heartbeat_client`.

## Run
Follow the FlightCheck codelab to build a QEMU system image with mkqnximage
and boot these binaries, or copy them to any QNX 8.0 target and run them
directly. Start `{name}` first, then run `heartbeat_client`: it opens the
server by name, sends `ping` with MsgSend, and prints the `ok` reply.

## What it shows
- name_attach, MsgReceive, and MsgReply message passing, the core QNX IPC pattern
- name_open and MsgSend from a real client, completing the roundtrip
- Fixed priority FIFO scheduling with sched_setscheduler
- Error handling on every QNX API call, checked by `flightcheck check`
"""


def scaffold(base_dir, name):
    target = os.path.join(base_dir, name)
    os.makedirs(target, exist_ok=True)
    # The Makefile TARGET must be a bare binary name, never a path. A reader
    # passing a path such as "apps/heartbeat" used to get TARGET = apps/heartbeat
    # and a failing make. The project directory keeps the full path; the
    # generated files use only the last component.
    app_name = os.path.basename(name.rstrip("/")) or name
    files = {
        "main.c": MAIN_C.format(name=app_name),
        "heartbeat_client.c": CLIENT_C.format(name=app_name),
        "Makefile": MAKEFILE.format(name=app_name),
        "run-qemu.sh": RUN_QEMU.format(name=app_name),
        "README.md": README.format(name=app_name),
    }
    for fname, content in files.items():
        with open(os.path.join(target, fname), "w") as fh:
            fh.write(content)
    os.chmod(os.path.join(target, "run-qemu.sh"), 0o755)
    return target

/* Inspect descriptors inside the actual macOS or Simulator process at replay checkpoints.
 * Local Unix-domain descriptors are permitted. This does not open a test socket. */
#pragma once
#include <errno.h>
#include <sys/socket.h>
#include <unistd.h>

static int check_transport(int tick) {
    if (tick != 0 && tick != 1000 && tick != 1850) return 1;
    const int saved = errno;
    const long limit = sysconf(_SC_OPEN_MAX);
    if (limit <= 0) return 0;
    for (int fd = 0; fd < limit; ++fd) {
        struct sockaddr_storage addr;
        socklen_t size = sizeof addr;
        if (getsockname(fd, (struct sockaddr *)&addr, &size) == 0) {
            if (addr.ss_family == AF_INET || addr.ss_family == AF_INET6) return 0;
        } else if (errno != EBADF && errno != ENOTSOCK) {
            return 0;
        }
    }
    errno = saved;
    return 1;
}

/* Inspect descriptors inside the actual macOS or Simulator process at replay checkpoints.
 * Local Unix-domain descriptors are permitted. This does not open a test socket. */
#pragma once
#include <errno.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

static int check_transport(int tick) {
    if (tick != 0 && tick != 1000 && tick != 1850) return 1;
    const int saved = errno;
    struct rlimit limit;
    if (getrlimit(RLIMIT_NOFILE, &limit) != 0 || limit.rlim_cur == 0 ||
        limit.rlim_cur > 1048576) {
        fprintf(stderr, "Cannot bound descriptor scan at tick %d\n", tick);
        return 0;
    }
    for (int fd = 0; fd < (int)limit.rlim_cur; ++fd) {
        struct stat info;
        if (fstat(fd, &info) != 0) {
            if (errno == EBADF) continue;
            fprintf(stderr, "fstat tick=%d fd=%d errno=%d\n", tick, fd, errno);
            return 0;
        }
        if (!S_ISSOCK(info.st_mode)) continue;
        struct sockaddr_storage addr;
        socklen_t size = sizeof addr;
        if (getsockname(fd, (struct sockaddr *)&addr, &size) != 0) {
            fprintf(stderr, "getsockname tick=%d fd=%d errno=%d\n", tick, fd, errno);
            return 0;
        }
        if (addr.ss_family == AF_INET || addr.ss_family == AF_INET6) {
            fprintf(stderr, "Internet socket tick=%d fd=%d family=%d\n", tick, fd, addr.ss_family);
            return 0;
        }
    }
    if (!tick) fprintf(stderr, "Scanning %d descriptor slots per checkpoint\n", (int)limit.rlim_cur);
    errno = saved;
    return 1;
}

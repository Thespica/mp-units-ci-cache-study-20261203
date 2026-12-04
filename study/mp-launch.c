#include <limits.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    const char *dir = getenv("STUDY_ALLOW");
    for (int i = 1; dir && i + 1 < argc; ++i) {
        if (strcmp(argv[i], "-o") == 0) {
            char path[PATH_MAX];
            int n = snprintf(path, sizeof(path), "%s/%s", dir, argv[i+1]);
            if (n < 0 || n >= (int)sizeof(path) || access(path,F_OK) != 0)
                setenv("CCACHE_READONLY", "true", 1);
            break;
        }
    }
    execv("/usr/bin/ccache",argv);
    perror("ccache");
    return 127;
}


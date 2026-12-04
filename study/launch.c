#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <limits.h>

/* Choose admission only. ccache computes and validates the actual compiler key. */
int main(int argc, char **argv) {
    const char *directory = getenv("STUDY_ALLOW");
    for (int i = 1; i + 1 < argc; ++i) {
        if (strcmp(argv[i], "-o") == 0 && directory) {
            const char *name = strrchr(argv[i + 1], '/');
            name = name ? name + 1 : argv[i + 1];
            char path[PATH_MAX];
            int n = snprintf(path, sizeof(path), "%s/%s", directory, name);
            if (n < 0 || n >= (int)sizeof(path) || access(path, F_OK) != 0)
                setenv("CCACHE_READONLY", "true", 1);
            break;
        }
    }
    argv[0] = "ccache";
    execvp("ccache", argv);
    perror("ccache");
    return 127;
}


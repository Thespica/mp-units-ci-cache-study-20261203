# Whole-batch results

All 45 Linux configurations completed in each measured run and passed 5,808 CTest cases in total per run. Each compiler cache kept the upstream `50M` limit. Elapsed time includes queueing, runner setup, dependencies, package creation, tests and cache actions. The matrix used up to 16 concurrent jobs.

| Initial state | Stock ccache | Finite-batch admission | Elapsed difference | Hits / misses in each arm |
| --- | ---: | ---: | ---: | ---: |
| Cold, stock first | [28m 10s](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46951814943) | [26m 34s](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46957389943) | 96s faster (5.68%) | 0 / 13,177 |
| Warm, admission first | [25m 01s](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46946273685) | [25m 24s](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46941917405) | 23s slower (1.53%) | 548 / 12,629 |
| Warm, stock first | [24m 54s](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46962484021) | [24m 35s](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46967218612) | 19s faster (1.27%) | 548 / 12,629 |

Warm mean elapsed time was 1,497.5s with stock ccache and 1,499.5s with finite-batch admission. Per-configuration hit and miss counts agreed across strategies. Only five configurations produced hits on warm runs. Five others used compiler options ccache could not handle, recorded 98 such calls apiece and had empty seed caches. The two warm comparisons gave opposite signs for elapsed time. The cold result comes from one pair.

| Additional measurement | Cold stock | Cold admission | Warm stock mean | Warm admission mean |
| --- | ---: | ---: | ---: | ---: |
| Summed build-job seconds | 20,124 | 19,598 | 17,294.5 | 17,292.5 |
| Summed Conan create seconds | 15,421.4 | 14,916.5 | 14,169.8 | 14,305.1 |
| Local cache writes in the 43 jobs with that counter | 24,778 | 5,316 | 23,682 | 5,120 |
| Cache cleanups in all 45 jobs | 1,510 | 0 | 5,592.5 | 810.5 |

Each warm workflow restored 45 dependency archives and 40 compiler archives. Seven to nine compiler restores per warm batch came from a completed job sharing that key in the same workflow. Both cold workflows restored nine such sibling archives and obtained zero compiler hits. The method let the first configuration of each two-configuration family write, and made the 36 terminal configurations read-only. Native cache lookups remained enabled. Warm local writes fell by 78.38% in the 43 configurations running ccache 4.9.1. The two Ubuntu 22.04 jobs used ccache 4.5.1 and lacked this write counter.

GitHub assigned multiple weekly runner image revisions during the study. The summed Conan create timing uses the command's start marker and the following statistics step's start marker. An end-to-end difference includes setup, scheduling and hardware variation. The experiment measures the finite-batch admission component under independent cache families. It does not evaluate all components of a shared-cache scheduler or the value of saving objects for future commits.

The separate [seed run](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46935731400) took 27m 33s, recorded 13,177 misses and 290 cleanups in 12 jobs, and uploaded the dependency seeds. Its elapsed time is excluded from the paired timing table.


## What the compiler could reuse

In a separate [stock diagnostic replay](https://github.com/Thespica/mp-units-ci-cache-study-20261203/actions/runs/46971728375), each job recorded the result files present immediately after restoring its frozen seed. Compiler logs identified result keys for 13,176 of the 13,177 cacheable requests. Across those identified requests there were zero repeats within a job and zero common keys across each of the nine sibling pairs. All nine pairs differ in their C++ modules setting.

Of the identified requests, 547 result keys were already present in the appropriate seed. One direct hit in a singleton job lacked an identifiable result key. That job hit on all 127 of its cacheable calls. Counting the unidentified request as a possible extra hit gives a ceiling of 548 hits for the observed trace, even with free retention and any ordering inside each family. Stock ccache attained all 548. Under these inputs the finite-batch admission rule could reduce cache maintenance, with no additional compilations available to eliminate by moving jobs or keeping results longer.

The diagnostic timing is excluded from the comparisons. To independently check the ceiling, download the diagnostic workflow log ZIP and run `python3 audit_trace.py path/to/logs.zip`. The script checks native counters against the identified requests and includes gaps in its upper bound.

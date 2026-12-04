# mp-units compiler-cache experiment

This repository replays all 45 Linux configurations of [mpusz/mp-units Conan CI run 46895172595](https://github.com/mpusz/mp-units/actions/runs/46895172595). The build uses the upstream source at `e452b02bbc351c2bf9e965ab666ff55f44f60522`, upstream Conan build and test arguments, GitHub-hosted Ubuntu runners, native ccache and the upstream `50M` setting. The 45 configurations map to 36 distinct compiler cache keys. Nine keys each have two configurations.

The rolling experiment keeps those key boundaries. A new job can restore a completed sibling archive under the same key. On a warm replay, the next lookup uses the designated archive from an earlier cold stock run on the same revision. The dependency package cache uses the same frozen donor for both warm policies. Cold runs start with empty dependency caches. Every job uses its own runner directory. Each workflow allows 16 concurrent build jobs.

* **stock** uses the normal ccache read/write and eviction behavior.
* **finish** applies a finite-batch admission rule. A configuration with a later sibling in the submitted matrix can write normally. The last configuration for a key uses native ccache read-only mode, including lookups. Parallel jobs can finish in a different order. The experiment includes compilation, checks, and cache action overhead. This rule optimizes for a finite horizon. It does not implement the paper's full planner or account for the value of newly compiled objects to future workflows.

The initial cold stock run produces the frozen input archives and performs additional dependency uploads. Use separate rolling stock and finish runs for the elapsed-time comparison. Elapsed time runs from workflow creation to final job completion. Summed runner time and the summed Conan create step measure different quantities. Upstream build steps carry the MIT notice at the top of the workflow. No package publication step is run.

[Measured results and compiler key audit](RESULTS.md)

[December 4 hosted CI attribution study and results](STUDY-2026-12-04.md)

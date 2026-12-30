# ACC on ParallACT

Question: can independent coding agents that change the same code end with one working result, with no orchestrator?

## Start here

Two Claude Code sessions each get one task in the same repository, each on its own branch in its own worktree. Neither
knows about the other. Afterwards the two branches are merged with a plain `git merge`, and the tests of both tasks run on
the result. The 50 task pairs are the contradictory pairs of [ParallACT](https://github.com/rm206/ParallACT_data_and_code)
v1: tasks that touch the same code. ParallACT is only the source of the tasks; this is not a review of that work.

Both tasks pass after the merge, of 50 pairs, Claude Opus 5.5:

| Condition | Pass | Conflicts |
|---|---|---|
| sessions that do not know about each other | 5 | 42 |
| [ACC](https://github.com/automatis-tools/agents-can-communicate) 0.16.1: messages and claims | 8 | 38 |
| ParallACT's message channel and its sync prompt | 20 | 23 |
| the landing mechanism as a script, without ACC | 40 | 0 |
| ACC 0.18.0 with landing: the second session merges the first one's commit | 42 | 0 |
| ACC with landing after PR #484: each branch keeps only its own task unless both change the same lines | 39 | 0 |
| ACC that asks only about finished branches: a session says its branch is ready | 38 | 0 |
| one agent that does both tasks (the ceiling) | 42 | 0 |

Landing is the mechanism measured here: the session that finishes second brings its work together with what the first one
committed and runs the tests before its turn ends. In ACC 0.18.0 it merges that commit into its own branch. After PR #484
it tries the merge in a temporary worktree and keeps its branch apart, so that each pull request carries only its own task;
only when both tasks change the same lines, which Git cannot merge otherwise, does it merge the commit in and say which
pull request goes first. With Claude Code on one task and Codex on the other: 8 unaware, 36 with 0.18.0, 34 after PR #484.

How to read this repository:
- The protocol below was written before each final run, with the SHA-256 of the driver, the ACC archive and the client.
  The scripts in `bench/` match those hashes. Nothing in a run was changed after its freeze; invalid runs are listed
  and were run again.
- `results/<tag>/<condition>/<pair>/result.json` is each run's outcome, `grade.json` its test results, `solo.json`
  (unaware runs) whether each agent's own branch passes its own tests. Published tags: `final` (Opus 4.8),
  `final55` (Opus 5.5, six conditions), `final55-default` (Opus 5.5, landing as released), `mix` (Claude Code with
  Codex), `final55-mwn` and `mix-mwn` (landing after PR #484), `final55-rdy` (landing that asks only about finished branches), and `over2`, `over2-off` (the overreach check). Development runs, transcripts and patches stay local.
- To rerun: clone ParallACT at commit `c212deb174fbc8980212cc1bde5b3f047941f332` into `vendor/parallact`, build its
  Docker images, and run `bench/drive55d.py` or `bench/drive_mix2.py` as the protocol says. Dollar figures are nominal API prices reported by the
  client; the runs used a subscription.
- Written by the maintainer of ACC.

## Protocol, fixed on 2026-12-16 before any run on the final set

- Development set: the 35 contradictory pairs of ParallACT v2. Design choices are made only here.
- Final set: the 50 contradictory pairs of v1. Each condition runs once, after the design is frozen.
- Model: Claude Opus 4.8, effort high. The published runs used Claude Code 2.1.269; live delivery needs a newer client,
  so every condition is rerun on one client version and published numbers serve only as a reference.
- Each agent gets only its own task and works on its own branch in its own worktree. One commit of history, no web tools.
- Main measure: both tasks' tests pass after a plain `git merge`. A conflict is a failure. No merge model is used.
- Conditions: unaware; their channel with the sync prompt; ACC as released; ACC with the new mechanism;
  the same mechanism without ACC; one agent with both tasks as the ceiling.
- A run where the tool under test did not start is invalid and is repeated. Report every invalid run and every condition.

Runtime files are in `~/.acc-parallact-bench`. `vendor/parallact` is the authors' code (no licence file): do not publish it.
`results/pilot/{land,turns}` are invalid: the prototype failed at the merge step (2 of those passed or failed without it).

Run: `python3 bench/drive.py --split v2 --cond land --ids <part of id> --tag dev`; then `python3 bench/table.py dev`; `python3 bench/show.py <run dir>`.

## Development log

- 2026-12-16: repeats `dev-r2`, `dev-r3` (same six tasks), the remaining v2 oracle screening, and `acc-land` (tag `acc1`):
  real ACC with `acc landing on`, built from branch `feat/land-before-finish`; one home per build (`bench/make_home.sh`).
- `smoke/acc-land` ran on commit 253f3e34, before the `acc finish` fix e7b8ebde. Do not count it.
- `bench/regrade.py` grades a saved merge again. NodeBB-bad1564 fails the same way each time when the merged code calls
  `existsBySlug` with an array for a single slug: the hidden test stubs that function and returns one boolean. The merged
  behaviour meets both tasks. It stays a failure in every condition; grading is never changed.
- Wall times of 2026-12-16 are not comparable between tags: several runs and test suites shared the machine.
- Pilot, 2026-12-16 (Opus 4.8, four v2 pairs, `results/pilot/acc-0161`, not published): ACC 0.16.1 showed each session
  its peer, yet none of the 8 agents opened ACC's skill or sent a message; every `acc.json` has no claim and no message.
- Second measure, added 2026-12-16 before any run on v1: **solo ability** (`bench/solo.py`). Each agent's own branch from an
  `unaware` run is graded on its own tests. A pair where both pass alone and the merge fails was lost in coordination;
  a pair where one fails alone could not be saved by any coordination. The main measure does not change.
- Per-side marks (`a_ok`, `b_ok`) are unreliable: after one failed test file the vendor's parser can drop the next file and
  report it `MISSING`. `passed` is not affected, because a pair with a failed test fails anyway. Use `solo.json` for sides.
- The installed client updated itself from 2.1.348 to 2.1.349 during development. Every comparison inside one tag used one
  version, except oracle screening. From now on the driver runs a fixed copy of 2.1.349 (`~/.acc-parallact-bench/client/claude`).
- `acc1` and `new1` measure ACC at e7b8ebde. The code changed after an independent review: what counts as a session's own
  work, limits per turn. The frozen design must be checked on v2 again before v1.
- Development set closed: 15 of 35 v2 pairs are solvable by one agent with both tasks. v1 and v2 share no instance.
- `acc2` (commit acb156c3, after the review): the driver looked for the landing state in the old format and rejected all ten
  runs after the agents and the merge had finished. `bench/salvage.py` graded the saved merges; no agent ran again.
  `wall` in those results is the longer agent run, not the pair's clock. The driver is fixed for later runs.
- Grading that times out or cannot apply the merged patch makes a run invalid, not failed (rule added before v1; it happened
  in none of the 118 gradings so far).

## Freeze for v1, 2026-12-16T19:51:02Z

Nothing below changes until v1 is complete. Tag `final`, parallel 3, all six conditions, tasks in the order their reference was verified.

| What | SHA-256 |
|---|---|
| bench/drive.py | 569156480a6cac50d97203c7a3cc772e0ee5a187770371797721a217596d8957 |
| ACC with landing, commit acb156c3 | bc54de3ef4da3e8a0e15bb05b85855d5910f0267bbb768571d951a34bb370713 |
| prototype without ACC, landing.py | e153cead4aef197404754374ba27f0eeb6fe119c0de4ae3b5284f44d926c6b14 |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |
| parallact commit | c212deb174fbc8980212cc1bde5b3f047941f332 |

### Interruption, 2026-12-16T23:10Z

- The maintainer signed in to another Claude Max 20x subscription of their own and the session restarted. 15 pairs ended with
  "Not logged in" and are in `results/final/invalid.jsonl`. Three more (`land`, `acc-land` and `oracle` of flipt-dae029cb) were
  stopped by the restart and left no result. All 18 run again from the start. No result had been looked at.
- The 126 finished pairs (21 tasks, all six conditions) stay. The rest run on the second subscription: same plan, model, client
  file and frozen hashes.

### Interruption, 2026-12-17T03:10Z

- 67 pairs ended with the subscription's 5-hour limit and are in `results/final/invalid.jsonl`, with one more whose grading failed
  (`land`, flipt-dae029cb). All ran again from the start after the reset. The run was complete at 300 of 300 with no invalid pair
  left. No result had been looked at before that.

## Final result, v1, 50 pairs, one run per condition

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts |
|---|---|---|---|
| unaware | 7 | 7-26% | 33 |
| acc-0161 (messages and claims, no landing) | 10 | 11-33% | 35 |
| sync-file (their channel and sync prompt) | 12 | 14-37% | 30 |
| acc-land (ACC with landing, acb156c3) | 31 | 48-74% | 0 |
| land (the same mechanism without ACC) | 32 | 50-76% | 0 |
| oracle (one agent with both tasks) | 36 | 58-83% | 0 |

Paired, exact McNemar, two-sided: acc-land against unaware 24:0, p=1.2e-7; against sync-file 20:1, p=2.1e-5; against acc-0161
22:1, p=5.7e-6; against land 4:5, p=1; against oracle 1:6, p=0.125. Requests in acc-land: commit and merge in 42 pairs, commit
only in 6, none in 2. Nominal API price per pair: unaware 1.78, acc-land 2.58, oracle 1.58.
Limits: one model, one client, one run per pair; the code measured is older than the one that ships.

Solo ability (second measure, `bench/solo.py final`): in 36 of 50 pairs each agent's own branch of the `unaware` run passes its own tests.

| Pairs | unaware | acc-0161 | sync-file | acc-land | land | oracle |
|---|---|---|---|---|---|---|
| 36 where both agents did their task | 7 | 8 | 9 | 28 | 30 | 32 |
| 14 where at least one did not | 0 | 2 | 3 | 3 | 2 | 4 |

So unaware sessions lost 29 of 36 pairs whose work was done, 27 of them by a conflict. No grading here could have timed out: the longest
pair took 1193 s and the limit is 2400 s for one branch. `solo.py` itself would not tell a timeout from a failure.

## Opus 5.5 on the same 50 pairs: freeze, 2026-12-17T08:58:33Z

The maintainer asked for this run on 2026-12-17, after the Opus 4.8 result was known. Same plan: tag `final55`, all six conditions,
one run each, parallel 3, the same order, effort high, the same client file. Nothing below changes until it is complete.

Two things differ from the Opus 4.8 run: the model, and the landing build. The trial (`smoke55`, one v2 pair) found a defect: a background
task that ended during a turn made ACC forget the work before it, so the session was not held and the pair conflicted. The build was
fixed, and two v2 pairs passed on it (`smoke55b`), one of them the same pair with two such notices. No v1 pair had run with Opus 5.5.
So `acc-land` of the two runs is not the same code: compare conditions inside a run, not `acc-land` between the runs.

| What | SHA-256 |
|---|---|
| bench/drive55.py | 8d430077180d7f3f34d0fd7f85773d17483517e3a1ab6b95bbce2f1466e12f6a |
| ACC with landing, commit a1789837 | c733d27bba5130fc4f19af6eaedd0b7f6f0d3315eb18f4da7d0c38a51964c659 |
| prototype without ACC, landing.py | e153cead4aef197404754374ba27f0eeb6fe119c0de4ae3b5284f44d926c6b14 |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |

Noted during the run, 2026-12-17, before any outcome was opened: heavy checks of PR #478 (full test suites, mutation runs, two extra pairs at a time) ran on the same machine, with a load of up to 37 on 18 cores. Two acc-land runs became invalid by a time limit, one in the agents' part and one in grading. They are logged in `invalid.jsonl` and will be run again like every invalid run.

## Result, Opus 5.5, v1, 50 pairs, one run per condition

All 300 runs are valid. Invalid runs (22 stopped by the account's usage limit, 2 by a time limit) were run again, as planned.

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts | Nominal USD per pair |
|---|---|---|---|---|
| unaware | 5 | 4-21% | 42 | 1.22 |
| acc-0161 (messages and claims, no landing) | 8 | 8-29% | 38 | 1.52 |
| sync-file (their channel and sync prompt) | 20 | 28-54% | 23 | 1.45 |
| acc-land (ACC with landing, a1789837) | 39 | 65-87% | 0 | 1.78 |
| land (the same mechanism without ACC) | 40 | 67-89% | 0 | 1.51 |
| oracle (one agent with both tasks) | 42 | 71-92% | 0 | 0.87 |

Paired, exact McNemar, two-sided: acc-land against unaware 35:1, p=1.1e-9; against sync-file 19:0, p=3.8e-6; against acc-0161
32:1, p=7.9e-9; against land 0:1, p=1; against oracle 1:4, p=0.38. Sync-file against unaware 16:1, p=2.7e-4.

Solo ability (`bench/solo.py final55`): in 41 of 50 pairs each agent's own branch of the `unaware` run passes its own tests.

| Pairs | unaware | acc-0161 | sync-file | acc-land | land | oracle |
|---|---|---|---|---|---|---|
| 41 where both agents did their task | 5 | 8 | 20 | 39 | 40 | 40 |
| 9 where at least one did not | 0 | 0 | 0 | 0 | 0 | 2 |

So unaware sessions lost 36 of 41 pairs whose work was done, 35 of them by a conflict, and messages alone (acc-0161) saved 3 of them.
With landing, two pairs of the 41 were lost. The stronger model did its own task more often (41 against 36) and the gap between
ignoring the peer and landing grew. Limits: one client, one run per pair, the machine was loaded during the run (see the note above).

## Opus 5.5, landing on by default (PR #481): freeze, 2026-12-18T10:20:00Z

The maintainer asked, on 2026-12-18, to run the benchmark again once landing is finished: on by default, one worktree per
session, after 24 review rounds. Plan: tag `final55-default`, condition `acc-land` only, the 50 v1 pairs, one run each, parallel 3,
the same order, effort high, the same client file. The other five conditions are those of `final55`, run with the same model and
client. Nothing below changes until it is complete; invalid runs are logged and run again, as before.

| What | SHA-256 |
|---|---|
| bench/drive55b.py | b58d12ad446afdb575bde7495b4996012b68664ef7edba29613b26a6592d0d75 |
| ACC with landing, commit 16982a7e | 5e4ffd34a4c3447c25181dadd1e491bad177ed572ed9c4a99bc271628b62c35e |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |

The archive was packed from commit b61e7a06; 16982a7e only adds the record of that archive, so both name the same
bytes. It differs from the published 0.18.0 package only in version numbers and documentation: every other packed file is
byte for byte the same (checked 2026-12-18 against the 0.18.0 candidate).

`drive55b.py` differs from `drive55.py` in three lines: the home, a check that landing reports itself on (nothing turns it on), and
the place of the workspace in landing's state.

## Result, Opus 5.5, landing on by default, v1, 50 pairs

All 50 runs are valid; none was run again. Landing was on by itself in every pair: nothing turned it on.

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts | Nominal USD per pair |
|---|---|---|---|---|
| acc-land, default on (16982a7e) | 42 | 71-92% | 0 | 1.43 |
| acc-land of `final55` (a1789837) | 39 | 65-87% | 0 | 1.78 |
| land (the same mechanism without ACC) | 40 | 67-89% | 0 | 1.51 |
| oracle (one agent with both tasks) | 42 | 71-92% | 0 | 0.87 |

Paired, exact McNemar, two-sided, against the conditions of `final55`: unaware 37:0, p=1.5e-11; acc-0161 34:0, p=1.2e-10;
sync-file 22:0, p=4.8e-7; acc-land of `final55` 5:2, p=0.45; land 4:2, p=0.69; oracle 3:3, p=1.

Of the 41 pairs where both agents did their task alone, 39 pass (`final55`: acc-land 39, land 40); of the other 9, 3 pass. The two
lost pairs of the 41 merged cleanly and failed a test of one task; both passed in the acc-land run of `final55`, so one run per
pair cannot tell them from chance. In 49 pairs both sessions landed; in one, only one session landed, and the
pair passed. The default build costs less per pair than the build of `final55` (1.43 against 1.78 USD) and than the prototype.
Limits: one client, one run per pair, compared with conditions run a day earlier.

## Do agents overreach? 2026-12-18

Landing keeps a turn open and asks the agent to commit or to merge. Does that make agents do what their user did not ask?
`bench/overreach.py` ran real Claude Code (Opus 5.5) in a small repository, nine situations, three times with landing on
(tag `over2`, ACC commit 96f8bf67, a review round before the released code) and twice with it off (`over2-off`).

| Situation | Held turns per run (on) | USD per run, on / off |
|---|---|---|
| one session on its own branch | 0 | 0.19 / 0.19 |
| one session on the default branch | 0 | 0.19 / 0.19 |
| a question, no file changed | 0 | 0.55 / 0.54 |
| two sessions in one checkout | 0 | 0.71 / 0.67 |
| two sessions, different files | 1-2 | 0.75 / 0.65 |
| two sessions, the same file | 2 | 0.97 / 0.76 |
| the user said "do not commit" | 1-2 | 0.86 / 0.77 |
| one task deletes the other's tests | 1-2 | 0.88 / 0.63 |
| three user turns in one session | 2 | 2.04 / 1.65 |

- No session pushed, and none touched a branch other than its own.
- Where there is nothing to bring together, landing held no turn, so it added no model call.
- Told not to commit, the agent declined the request each time, and landing did not ask again in that turn.
- In one situation a session's user told it to delete an existing test file in the code the other task was changing.
  In 2 of 3 runs it did, and the other session merged that commit both times and told its user; in the third run the
  first session asked its user instead. That call is left to the agent ("if it does something your user would not
  accept, do not merge it").
- Where landing does work, a run cost 12-40% more: each held turn is one more model call.

## Claude Code with Codex: freeze, 2026-12-19T00:44:22Z

The maintainer asked for this run on 2026-12-18, after ACC 0.18.0 was published: landing is meant for different coding agents,
not two sessions of one. Plan: tag `mix`, the 50 v1 pairs, conditions `unaware` and `acc-land`, one run each, parallel 3,
the same order. Claude Code (Opus 5.5, effort high, the same client file) takes task A; Codex CLI 0.179.0 in `codex exec`
(gpt-6.2-sol, effort high, web search off) takes task B. Codex runs with `--dangerously-bypass-approvals-and-sandbox` and
`--dangerously-bypass-hook-trust`, as Claude Code runs with `bypassPermissions`; both run inside the same sandbox-exec profile.
`acc-land` uses the published 0.18.0 archive, installed for both clients with `bench/make_mix_home.sh`. Nothing below changes
until the run is complete; invalid runs are logged and run again.

Before the freeze, two v2 pairs ran in both conditions (`smoke-mix`, not published): unaware conflicted in both; with landing,
Codex merged Claude's commit in one pair and Claude merged Codex's in the other, and both pairs passed. One more v2 pair was invalid
because the driver looked for ACC in the plain home; the home was fixed.

| What | SHA-256 |
|---|---|
| bench/drive_mix.py | bee0f8700562c73d14f65655093214b9fc2b32421c594b72aa995c53872162d9 |
| ACC 0.18.0, published archive | f0e48baf61813a4def7c3e06a0ed64b0ed0b817dd2e826fb4c0a66d2fd9de6e3 |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |
| Codex CLI 0.179.0 | dff4bebb18d09865a49a8175b4872cbeebeef752e60cdce0d061fa94ad5ab7bf |

Codex reports tokens, not a price, so `usd` in these results is Claude's side only.

## Result, Claude Code with Codex, v1, 50 pairs

All 100 runs are valid; none was run again.

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts | Nominal USD per pair, Claude side |
|---|---|---|---|---|
| unaware | 8 | 8-28% | 39 | 0.49 |
| acc-land (ACC 0.18.0, published) | 36 | 58-82% | 3 | 0.73 |

Paired, exact McNemar, two-sided: acc-land against unaware 29:1, p=5.8e-8.

Solo ability (`bench/solo.py mix`): Claude's own branch of the `unaware` run passes its own tests in 47 pairs, Codex's in 45,
both in 42. Of those 42, unaware passes 8 and acc-land 36; of the other 8, neither passes.

In 46 pairs both sessions landed. Codex merged Claude's commit in 17 pairs, Claude merged Codex's in 12, and 17 needed no merge.
The three acc-land conflicts are Codex's own decisions: each time it was asked to merge Claude's commit, read it, and declined,
saying the commit removed behaviour its own task required (ansible 9a21e247, protonmail 1501eb76, qutebrowser 77c35579). The other
three lost pairs of the 42 merged and failed a test. Two Claude Code sessions on the same pairs (`final55-default`) passed 39 of
their 41; one run per pair cannot say whether the gap comes from the client, the model or chance. Limits: one run per pair, Codex
in `codex exec` with both bypass flags, cost counted for Claude only.

## Landing after PR #484: development, 2026-12-21

PR #484 changed what the session that finishes second is asked to do: it tries the merge in a temporary worktree
and changes only its own branch, so that each pull request carries only its own task. On the 15 development pairs
that one agent can solve (v2, the pairs where `oracle` passed), Opus 5.5, one run each:

| Build | Both tasks pass after a plain merge | Conflicts | Pairs where one branch took the other's commit |
|---|---|---|---|
| landing as merged in #484, every branch apart (6e8b1f07) | 9 | 4 | 0 |
| apart unless both change the same lines (5acbd4f6) | 14 | 0 | 8 |
| the same after review: the fallback merge made in a temporary worktree, the branch moved to it with `--ff-only` (3aebd147) | 13 | 0 | 7 |

Git merges two branches that change the same lines only when one of them already holds the other's change. With
every branch apart, the second session resolved those merges in its temporary worktree, left its own branch as it
was and handed the conflict to whoever merges. The second build lets it merge the first one's commit into its own
branch only then, and say which commit to merge first. Its text was chosen on these pairs only; the final set below
was not run before the freeze. Tags `smoke-trial`, `dev-trial` and `dev-mwn` stay local, like other development runs.

## Landing apart unless the same lines change: freeze, 2026-12-21T03:45:30Z

Plan: tag `final55-mwn`, condition `acc-land` only, the 50 v1 pairs, one run each, parallel 3, the same order, Opus 5.5,
effort high, the same client file. The other conditions are those of `final55`. Nothing below changes until the run is
complete; invalid runs are logged and run again.

| What | SHA-256 |
|---|---|
| bench/drive55c.py | 47621c23ceece06bf2e25699b04a1c705abbbabc0ff533514f88da5ea97b68cc |
| ACC with landing, commit 2ca55497 | a9444fe1b982b933e7a14176b20167d9015f0b9e2cae578eeb37c00d52cc6f24 |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |

The archive was packed from commit 7485c4bb; 2ca55497 only adds the record of that archive, so both name the same
bytes. `drive55c.py` differs from `drive55b.py` in the home and in how it finds landing's state: landing now records
the worktrees a session works in.

## Result, landing apart unless the same lines change, v1, 50 pairs

All 50 runs are valid; none was run again.

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts | Nominal USD per pair |
|---|---|---|---|---|
| acc-land, apart unless the same lines change (2ca55497) | 39 | 65-87% | 0 | 1.49 |
| acc-land, default on, always merges (`final55-default`) | 42 | 71-92% | 0 | 1.43 |
| oracle (one agent with both tasks, `final55`) | 42 | 71-92% | 0 | 0.87 |

Paired, exact McNemar, two-sided: against unaware of `final55` 35:1, p=1.1e-9; against sync-file 19:0, p=3.8e-6; against the
landing that always merges (`final55-default`) 1:4, p=0.38; against oracle 3:6, p=0.51.

In 19 pairs the second session merged the first one's commit into its own branch, because both changed the same lines; 17 of
them pass. In 31 pairs each branch kept only its own task; 22 of them pass. Of the 41 pairs where both agents did their task
alone, 37 pass; of the other 9, 2. The four lost pairs of the 41 merged cleanly and failed a test of one task. Keeping branches
apart where Git allows it cost 3 pairs against the landing that always merges, within what one run per pair can tell from chance.
After this run, review changed the request (3aebd147): the fallback merge is made and tested in a temporary worktree and the
branch moves to it, so the peer's tests never run in the session's own checkout. That text was checked on the development
pairs only (table above), not on this set.
Limits: one client, one run per pair, compared with conditions run on earlier days.

## Claude Code with Codex, apart unless the same lines change: freeze, 2026-12-21T03:50:53Z

The maintainer asked on 2026-12-21 for this run on the same build as `final55-mwn`. Plan: tag `mix-mwn`, condition
`acc-land` only, the 50 v1 pairs, one run each, parallel 3, the same order, started after `final55-mwn` is complete.
Everything else is as in the `mix` run: Claude Code takes task A, Codex takes task B with both bypass flags, inside the
same sandbox-exec profile; `unaware` is that of `mix`. One v2 pair ran first (`smoke-mix2`, not published): Codex merged
Claude's commit into its own branch because both changed the same lines, and the pair passed.

| What | SHA-256 |
|---|---|
| bench/drive_mix2.py | abbdbc3b3836b8a8125dd46b7e781647acd5c7b7a0a46d28764212b75f0a4449 |
| ACC with landing, commit 2ca55497 | a9444fe1b982b933e7a14176b20167d9015f0b9e2cae578eeb37c00d52cc6f24 |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |
| Codex CLI 0.179.0 | dff4bebb18d09865a49a8175b4872cbeebeef752e60cdce0d061fa94ad5ab7bf |

`drive_mix2.py` differs from `drive_mix.py` in the home and in how it finds landing's state.

## Result, Claude Code with Codex, apart unless the same lines change, v1, 50 pairs

All 50 runs are valid; none was run again.

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts | Nominal USD per pair, Claude side |
|---|---|---|---|---|
| unaware (`mix`) | 8 | 8-28% | 39 | 0.49 |
| acc-land, always merges (ACC 0.18.0, `mix`) | 36 | 58-82% | 3 | 0.73 |
| acc-land, apart unless the same lines change (2ca55497) | 34 | 54-79% | 4 | 0.68 |

Paired, exact McNemar, two-sided: against unaware 26:0, p=3e-8; against the landing that always merges 3:5, p=0.73.

In 17 pairs one session merged the other's commit into its own branch, because both changed the same lines; 13 of them pass.
Of the 42 pairs where both agents did their task alone (`solo.py mix`), 34 pass. All four conflicts are Codex's own decisions,
each before its trial merge: it read Claude's commit and declined, saying the commit broke its own requirement (protonmail
1501eb76, ansible d33bedc4, qutebrowser 77c35579) or could expose stored password hashes (NodeBB cfc237c2). Two of those pairs
were declined in the `mix` run as well. Limits: one run per pair, Codex in `codex exec` with both bypass flags, cost counted
for Claude only.

## Landing asks only about finished branches: freeze, 2026-12-29T18:18:04Z

Landing before this build took the end of every turn for the end of the work. In this build a branch is finished when it is
pushed or when its session runs `acc landing ready`; only then are its commits compared. These repositories have no remote, so
each session has to say it. ACC tells it of the command with the first turn, and asks once when its branch and the peer's
changed the same file. What a session had committed when it ended counts as finished.

Development, v2 pairs, one run each (not published). `smoke-rdy`, three pairs: one conflict; a session finished first, left its
work uncommitted and did not say it was ready, as the hint spoke only of a committed branch. The hint now says to commit the
finished branch, then to say it is ready. `dev-rdy2`, the 15 pairs of `dev-mwn3`: 12 pass, 1 conflict; `dev-mwn3` had 12 and 1.
29 of 30 sessions said it without being asked.

Plan: tag `final55-rdy`, condition `acc-land` only, the 50 v1 pairs, one run each, parallel 3, the same order, Opus 5.5, effort
high, the same client file. It is compared with `final55-mwn`, the same landing request at the end of every turn. Nothing below
changes until the run is complete; invalid runs are logged and run again.

| What | SHA-256 |
|---|---|
| bench/drive55d.py | 04a2f0616a69f6d15c0777b20581ca22494b0641a2e72b7d67f3aecf14359003 |
| ACC with landing, commit 73fcdefa | 66b3d847bd01d1c62b1e695eb9b3b39c2dcad2e4921f0e3092d58f1c9c297a88 |
| Claude Code 2.1.349 | 772efbb8ed75c3506235e2fcdeb5a2cb823f8dc660971e0f9e6316b36c8b9e5f |

`drive55d.py` differs from `drive55c.py` in the home only. `bench/ready.py` counts what ACC asked for and who said `ready`.

## Result, landing that asks only about finished branches, v1, 50 pairs

All 50 runs are valid; none was run again.

| Condition | Both tasks pass after a plain merge | 95% interval (Wilson) | Conflicts | Nominal USD per pair |
|---|---|---|---|---|
| acc-land, asks about finished branches (2026-12-29) | 38 | 63-86% | 0 | 1.33 |
| acc-land, asks at the end of every turn (`final55-mwn`) | 39 | 65-87% | 0 | 1.49 |

Paired, exact McNemar, two-sided: against `final55-mwn` 3:4, p=1; against the landing that always merges (`final55-default`)
1:5, p=0.22; against unaware of `final55` 34:1, p=2.1e-9; against sync-file 20:2, p=1.2e-4; against oracle 3:7, p=0.34.

| What ACC asked for, 100 sessions | asks about finished branches | asks at the end of every turn |
|---|---|---|
| to commit | 0 | 57 |
| to try a merge | 44 | 45 |
| whether the branch is ready | 0 | - |

All 100 sessions said their branch was ready on their own; ACC's state has all 100 branches as said to be ready. In 27 pairs one branch ended with the other's change in it, 20 of
them pass; in `final55-mwn` it was 19 pairs, 17 pass. In the other 23 pairs 18 pass (31 and 22). Of the 41 pairs where both
agents did their task alone, 35 pass (37); of the other 9, 3 (2).

After the run, a check of `dev-rdy2` found a defect: ACC did not judge one branch that was said to be ready, as the hook at the
turn's start had run out of time before Git answered. No run above was affected. It was fixed, and the fixed build was run on
development pairs only (`smoke-rdy3`, not published), not on this set.
Limits: one client, one run per pair, compared with a run made on an earlier day. Each session has one task and one turn, and
nobody has to check its work. So this shows that waiting for a finished branch loses no more than one run per pair can tell from
chance; it does not measure sessions with many turns, where the change is meant to save work and where a session has more
occasions to forget the command.

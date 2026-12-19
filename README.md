# peloton-stacker

Keeps my Peloton stack loaded with this week of my training plan, so I don't have to click through the app.

## Story

I train in blocks of 1-6 weeks. A block starts on a Monday and combines one or more programs, and any day can have more than one workout.

A program is the same classes every week, like Tunde's Bike Bootcamp, a list I rotate through, like Emma's Crush Your Core, or a pool I shuffle, like my weekend yoga. A program can also have supplements, like a 5 min cool down after every bootcamp class. Supplements come from a Peloton filter URL and prefer classes I haven't taken.

Between blocks I'm on an off schedule: Crush Your Core every day, plus rides and weekends as usual, with no end date.

I only take Low Impact & Arms rides when I'm not in a strength program, and I prefer them then.

Peloton's stack holds 25 classes, enough for a whole week, so every Monday the script stacks the week.

```
programs/   one TOML per program
blocks/     one TOML per block, start date + weeks + programs
off.toml    programs for the weeks no block covers
stack/      Peloton client, plan, class picking
runner.py   CLI
```

## Setup

```sh
export PELOTON_USERNAME=...
export PELOTON_PASSWORD=...
pip install requests
```

Python 3.11+.

## Stack classes

The script empties the stack, then adds today's classes and each day after through Sunday. It never rolls into next week, so a block and the off schedule never share a stack. If the rest of the week has more than 25 classes it stops and leaves my stack alone. A class I skip stays until next Monday. It picks every class before emptying the stack, so if anything fails my stack stays as it was.

```sh
./run.sh stack --dry-run   # print what would be stacked, don't touch the stack
./run.sh stack             # empty the stack, then stack from today
./run.sh stack --date 2026-10-26 --dry-run   # stack from another day
```

To see a whole week of the current block or off schedule without touching the stack:

```sh
./run.sh week              # this week
./run.sh week --week 2     # week 2
```

## Other commands

```sh
./run.sh add <class url or id>   # add one class
./run.sh empty                   # empty the stack
./test.sh                        # run tests
```

## Run it on GitHub

`.github/workflows/stack.yml` runs the tests and then `stack` every Sunday at 10:30 PM Pacific. GitHub can drop a scheduled run, so it tries again at 1:30 AM and 4:30 AM, and each retry skips if a run succeeded in the last 24 hours. A scheduled run stacks the coming Monday through Sunday, so it still stacks the right week if GitHub starts it late. It reads `PELOTON_USERNAME` and `PELOTON_PASSWORD` from the repo's Actions secrets, under Settings, Secrets and variables, Actions.

To run it by hand, open Actions, pick Stack classes, and Run workflow. I can fill in a date to stack from or check dry run there. A midweek run stacks from that day through Sunday.

GitHub turns off scheduled workflows after 60 days without a commit, so if a block goes quiet that long I re-enable it from the Actions tab.

## Add a program

Fixed classes every week:

```toml
name = "Tunde Oyeneyin Bike Bootcamp"

[[workouts]]
day = "monday"
title = "Lower Body + Climb Ride"
class = "https://members.onepeloton.com/classes/...?classId=..."

[[supplements]]
title = "5 min cool down"
search = "https://members.onepeloton.com/classes/cycling?..."
```

A workout or supplement can use `search` with a Peloton filter URL instead of a fixed `class`. It picks the newest class I haven't taken, falls back to ones I have, and never picks the same class twice in one stack. Without a `title` it shows the class's own title.

```toml
name = "Weekday Rides"

[[workouts]]
day = "tuesday"
search = "https://members.onepeloton.com/classes/cycling/?..."
```

Programs stack in the order the block lists them, so on Tuesday Classical Slow Flow comes after Crush Your Core.

A program with `strength = true` makes its block a strength block. Mark Bike Bootcamp, Upper Body Strength, Full Body Strength, and the like. A workout can also set `arms_search`. Outside a strength block it tries that search first and falls back to `search`. In a strength block it ignores `arms_search`.

```toml
[[workouts]]
day = "tuesday"
search = "...has_cycling_arms=%5B%22false%22%5D..."
arms_search = "...has_cycling_arms=%5B%22true%22%5D..."
```

Rotating classes, picks up where last week left off and wraps around:

```toml
name = "Emma Lovewell Crush Your Core"
days = ["tuesday", "thursday", "saturday", "sunday"]
off_days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
rotation = [
  "https://members.onepeloton.com/profile/workouts/...",
]
```

`off_days` is optional and replaces `days` on the off schedule.

Shuffled classes, a random class each week from a pool. Each shuffle has its own pool and goes through every class in it before repeating, then reshuffles. The order is fixed per block, so a dry run and the real run pick the same class. A pool is either a list of classes or a search URL:

```toml
name = "Weekday Rides"

[[shuffles]]
day = "thursday"
classes = [
  "https://members.onepeloton.com/classes/...?classId=...",
]

[[shuffles]]
day = "sunday"
search = "https://members.onepeloton.com/classes/yoga?..."
```

A shuffle with `days` instead of `day` shares one pool across those days, so they never repeat each other. `title_contains` keeps only search results with that text in the title, for classes a Peloton filter can't tell apart:

```toml
name = "Aditi Shah Classical Slow Flow"

[[shuffles]]
days = ["tuesday", "saturday"]
search = "https://members.onepeloton.com/classes/yoga?..."
title_contains = "Classical Slow Flow"
```

A search pool only uses classes that aired before the block started, so new releases don't reshuffle the pool halfway through. When the pool runs out, it searches again and adds classes that aired since.

## Start a block

A block is a TOML file in `blocks/`. The file name is the block name the script prints, and `programs` lists file names from `programs/` without `.toml`.

```toml
start = 2026-11-09   # Monday of week 1
weeks = 6            # 1-6
programs = ["tunde_bike_bootcamp", "crush_your_core"]
```

The script counts weeks from `start`, so `start` is the only thing that sets which week I'm in. If I'm already partway into a block, I count back from this Monday. Week 4 this week means `start` is the Monday three weeks ago.

A block ends the Sunday after its last week. The next Monday the next block starts if it's in `blocks/`, otherwise the off schedule does and runs until a block covers the week. Off weeks count from the end of the last block. Before my first block `./run.sh stack` stops with `No block covers the week of ...` and leaves my stack alone. Blocks shouldn't overlap except in another block's break, since the script uses the first one it finds.

Leave out `weeks` for a block that never ends. It runs until I set `weeks` or delete it.

```toml
start = 2026-11-30
programs = ["snowboard_bike_bootcamp", "crush_your_core", "weekday_rides", "weekend"]
```

A block can pause for `breaks`, Mondays of weeks that run the off schedule instead. Breaks don't count toward `weeks`, so the block ends that many weeks later, and the week after a break picks up where the block left off. Rotations keep going through breaks, so Crush Your Core picks up on the next class instead of starting over.

```toml
start = 2026-11-16
weeks = 5
breaks = [2026-11-23, 2026-12-21]
programs = ["tunde_bike_bootcamp", "crush_your_core", "weekday_rides", "weekend"]
```

A break runs another block instead of the off schedule if a block covers that week, like a holiday week:

```toml
start = 2026-12-21
weeks = 1
programs = ["hannah_mobility", "holiday_core", "holiday_rides", "holiday_stretch"]
```

Rotations keep going through a holiday week too. A program in the holiday block with the same `name` as one in the paused block picks up where it left off, and the paused block continues after the holiday classes.

Rotations restart at the first class in every new block and every off stretch. To pick up where the last block left off, reorder `rotation` in the program.

## Credit

Started from [geudrik/peloton-client-library](https://github.com/geudrik/peloton-client-library).

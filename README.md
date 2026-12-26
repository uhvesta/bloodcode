# bloodcode

[CheapHand](https://github.com/uhvesta/CheapHand), a lean coding agent, written again in [Blood](https://github.com/anomalyco/blood) to see how the two languages compare for the same program.

**This is work in progress.** The program for the terminal runs, with its server and its command line, and the desktop app does on Linux; on a Mac nobody has tried that one yet. All of it goes by the Rust app at commit `afe19a6`, and is being brought up to the newest one.

- [docs/checklist.md](docs/checklist.md) has everything the Rust app has, with what is ported, tested and compared.
- [docs/parity.md](docs/parity.md) says how the two were held against each other, and what came of it.
- [docs/differences.md](docs/differences.md) says what is different, and why.

## Build

You need [Blood](https://github.com/anomalyco/blood) 0.0.23.

```sh
blood pkg fetch
blood build cli.main --release -o build/cheaphand
build/cheaphand setup     # fetches the Copilot runtime (about 250 MB) into ~/.cheaphand
blood test                # without `easel`, unless clang and a Vulkan driver are there
```

The desktop app is `blood build window --release -o build/cheaphand-desktop`, on Linux with `BLOOD_CC=$PWD/scripts/cc`.

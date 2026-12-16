# How the port works

[Game README](../README.md) · [Adding another game](../../../docs/adding-a-game.md)

## Input and loader

[`extract.py`](../extract.py) checks the SHA-256 hashes of `PLAY.COM`, `GO.EXE` and `UN.SWF`. Those three files identify the supported code revision. Other SWF resources remain external. A hash mismatch stops generation before any previous output is replaced.

The COM launcher starts GO, which loads ten overlays from UN. At build time Unicorn executes the original unpacking and relocation code. The generator records the relocated images, segment bases and initial stacks. Overlay 21 receives the launcher's interrupt-time patch before decoding.

## Static translation

[`generate.py`](../generate.py) feeds the recovered images through the [shared translator](../../../common/translate.py) to pcrecomp's `decode16` and `lift16`. Entry points, vectors, callbacks and dispatch tables seed basic block discovery. The generator handles writable immediate operands and runtime far-call slots. The generated dispatchers select compiled code by module and CS:IP. An unknown destination produces a diagnostic with the guest address.

The game's CMake object library compiles the launcher, GO, all overlays, image tables, license notices and SDL3 host once per configuration. Both the game and the console comparison driver use that library.

## Cross-platform runtime

[`host.c`](../../../common/host.c) uses the [Angel II hooks](../src/port.h) to switch between generated images and supplies DOS file, memory and interrupt services. The translation uses pcrecomp CPU helpers and its CP437 font. [Video](../../../common/video.h), [audio](../../../common/sound.h) and [window handling](../../../common/window.h) implement planar VGA, OPL synthesis, digital samples, timers and input.

The game reads resources through its non-EMS file path. Hardware timing is approximate. SDL calls the same event and frame handlers from the desktop, browser and mobile event loops. A 640 × 480 logical viewport scales the 640 × 350 pixels to 4:3. The host converts input back to DOS coordinates and streams the mixed audio at the OPL chip rate. Python, Unicorn and the compiler are build and test dependencies.

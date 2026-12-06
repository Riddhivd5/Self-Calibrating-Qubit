# Running the design on the Arty A7-100T

The board runs the classifier (`rtl/discriminator.v`), the syndrome drift monitor (`rtl/fire_rate_detector.v`) and the
label-free boundary re-centring (`rtl/recentre.v`) behind a 1 Mbaud UART (`rtl/board_top.v`). The host program
`board_host.py` sends IQ points and syndromes, decodes with PyMatching and records the logical error rate, the alarms and the
board's clock-cycle timestamps. Every reply of the board is compared byte for byte with the bit-exact model
`rtl/board_model.py`.

Commands are given for Windows (Command Prompt) and Linux (terminal). Run everything from the repo folder.

## What you need

- Arty A7-100T and a micro-USB **data** cable (plug it into the USB port labelled PROG/UART).
- A computer with Vivado (full Vivado, not only Vitis or the Lab Edition for building; the Lab Edition can program).
- Python 3.9 or newer.

## 1. Check the computer

| | Windows | Linux |
|---|---|---|
| Vivado on the path | `where vivado` | `which vivado` |
| Python | `py --version` | `python3 --version` |
| Git | `git --version` | `git --version` |

If Vivado is not found: on Windows open "Vivado *version* Tcl Shell" from the Start menu, or run
`C:\Xilinx\Vivado\<version>\settings64.bat` in the Command Prompt. On Linux run
`source /tools/Xilinx/Vivado/<version>/settings64.sh` (the install may be under `/opt/Xilinx` instead).

## 2. Get the code

```
git clone -b gate2-adaptation https://github.com/Riddhivd5/Self-Calibrating-Qubit.git
```
```
cd Self-Calibrating-Qubit
```
Without Git: download the `gate2-adaptation` branch as a ZIP from GitHub and unpack it.

## 3. Python environment

| | Windows | Linux |
|---|---|---|
| create | `py -m venv .venv` | `python3 -m venv .venv` |
| activate | `.venv\Scripts\activate` | `source .venv/bin/activate` |
| install | `pip install numpy scipy matplotlib scikit-learn stim pymatching pyserial` | same |

Test without the board (about 10 s): `python board_host.py check --sim` must end with `ALL PASS`.

## 4. Build the bitstream (about 10-30 minutes)

```
vivado -mode batch -source rtl/build.tcl
```
The last lines start with `RESULT`. Expected: `timing met: yes` and `bitstream written: ...build/board_100mhz/board_top.bit`.
The numbers are also in `build/board_100mhz/summary.txt`; per-block usage is in `utilization_hierarchical.txt`
(`u_det` drift monitor, `u_rc` re-centring, `u_disc` classifier).

- `timing met: NO`: build the 50 MHz version and use `build/board_50mhz` everywhere below:
  `vivado -mode batch -source rtl/build.tcl -tclargs slow`
- `BUILD ERROR: ... sigmoid table`: the file `rtl/sigmoid_lut.mem` was not read; check it exists and rerun.

## 5. Program the board

Plug in the board (the red power LED lights), then:
```
vivado -mode batch -source rtl/program.tcl
```
(for the 50 MHz build: `vivado -mode batch -source rtl/program.tcl -tclargs build/board_50mhz/board_top.bit`)

Expected: `RESULT programmed xc7a100t_0 ...`, and LED LD4 blinks about 1.5 times a second. The FPGA keeps the design until
the board loses power; after unplugging, program it again.

- `no xc7a100t on the cable; devices found: xc7a35t...`: the board is an Arty A7-35T; the build needs changing.
- No hardware target found on Linux: the cable drivers are missing. An administrator runs
  `<Vivado install>/data/xicom/cable_drivers/lin64/install_script/install_drivers/install_drivers`, then replug the board.

## 6. Find the board and check it

```
python board_host.py find
```
Expected: `board found on COM4` (Windows; the number varies) or `/dev/ttyUSB1` (Linux).
On Linux, `Permission denied` means the user is not allowed to open serial ports; an administrator runs
`sudo usermod -a -G dialout <user>`, then log out and in again.

```
python board_host.py check --out-dir results/board_check
```
Press the button **BTN0** on the board when asked (it resets the design), then Enter. Expected (about 1 minute):
`protocol ... PASS`, `loop-gated ... PASS`, `board clock measured from its timestamp: 100.00 MHz` (50.00 for the
50 MHz build) and `ALL PASS`. LED meanings: LD5 configured, LD6 drift-monitor reference recorded, LD7 last window alarmed.

## 7. Closed loop on the board

First a short run (about 1 minute) to confirm everything works:
```
python board_host.py loop --scenario real_q1 --steps 10 --out-dir results/board_loop/real_q1_short
```
Then the full runs (each roughly 5-15 minutes; the arms run one after another, then the same scenario runs in software):
```
python board_host.py loop --scenario real_q1 --out-dir results/board_loop/real_q1
```
```
python board_host.py loop --scenario step_q1 --out-dir results/board_loop/step_q1
```
Others: `real_q0`, `real_q2`, `slow_q1`, `quiet_q1`, `physical_quiet_q1`, `step_physical_q1`. Default arms: `frozen`,
`periodic_24h`, `fast`, `gated` (also available: `slow`, `periodic_12h`, `periodic_48h`; set with `--arms`).

Detection latency: `--win N` sets the shots per monitor window (default 1500 = 7500 QEC rounds), for example
`python board_host.py loop --scenario step_q1 --arms frozen --win 50 --out-dir results/board_loop/step_q1_win50`
(250 rounds per window; the software comparison is skipped because the software uses 1500-shot windows).

Readout-vs-physical attribution on the board (about 5 minutes): at two readout-error levels the board records 6 healthy
reference windows, then Stim windows of nine drift kinds are streamed in and the board's decisions are compared with the float
classifier:
```
python board_host.py attribution --out-dir results/board_attribution
```

Summary of all runs: `python board_results_report.py` writes `results/board_loop/README.md`.

Each run writes `board_summary.md` (LER per arm with 95% intervals, the software LER on the same Stim outcomes, alarms,
update time in clocks and microseconds), `board_steps.csv` (one row per arm and step, with the board timestamp) and
`run_config.json`. The line `Board replies checked against the bit-exact model: N commands, 0 mismatches` must say 0.

## 7b. Latency test on the board (separate bitstream, about 30 minutes)

This measures on the board what the simulation in `results/classifier_latency/` shows: the classifier takes 3 clocks from input
to result whether or not the re-centring block is computing an update. It is a separate bitstream
(`rtl/latency_test_top.v`, built by `rtl/build_latency.tcl`); the closed-loop design and its results are not touched.
The board offers a new IQ point to the classifier and to the re-centring block on every clock, counts on chip the clocks
from each input to its result (separately for points that enter during an update), and sends back one record.

Build (about 10-30 minutes; Windows or Linux, from the repo root):
```
vivado -mode batch -source rtl/build_latency.tcl
```
The last lines must say `timing met: yes` and `bitstream written`. Program the board with it:
```
vivado -mode batch -source rtl/program.tcl -tclargs build/latency_test_100mhz/latency_test_top.bit
```
Run the test (3 repeats of 4 runs, about 1 minute; press BTN0 first if it does not answer):
```
python latency_host.py --out-dir results/board_latency --bit build/latency_test_100mhz/latency_test_top.bit
```
It prints one line per run and ends with `All pass: True`. The four runs are: a point on every clock, random idle clocks, and the
same two with a control that adds one register behind the classifier outputs (these must be reported late, 4 clocks).
Copy the build reports next to the result (Windows / Linux):
```
mkdir results\board_latency && copy build\latency_test_100mhz\*.txt results\board_latency\
```
```
mkdir -p results/board_latency && cp build/latency_test_100mhz/*.txt results/board_latency/
```
To go back to the closed-loop design, program `build/board_100mhz/board_top.bit` again (or rebuild it with `rtl/build.tcl`).
Rehearsal without a board: `python latency_host.py --out-dir /tmp/rehearsal --sim --repeats 1` (needs Icarus Verilog).

## 8. Keep the results

Copy the Vivado reports next to the other results (Windows / Linux):
```
mkdir results\board_vivado && copy build\board_100mhz\*.txt results\board_vivado\
```
```
mkdir -p results/board_vivado && cp build/board_100mhz/*.txt results/board_vivado/
```
`build/` itself is not committed. Take the `results/board_check`, `results/board_loop` and `results/board_vivado` folders
with you (USB stick or cloud drive) if you commit from another computer.

## Protocol

`rtl/board_top.v` (header) and `rtl/board_model.py` describe every command and reply. Simulation of the whole design
through its serial pins: `python rtl/validate_board.py --out-dir results/<new folder>` (needs Icarus Verilog, about 10
minutes).

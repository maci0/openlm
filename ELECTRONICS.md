# Electronics and first power

For the two-stepper winding fixture, follow the [powered winder wiring, firmware and dry run](POWERED-WINDER.md) before using the axis controller.

The XIAO ESP32S3 runs USB serial, quadrature decoding and three PWM channels. The Mini v2.3 supplies the three half bridges. During commissioning, the controller commands a bounded phase voltage. The bench supply and fuse provide separate limits. This firmware provides a local bench jog. CANopen, Klipper, absolute homing and production current regulation require additional development. [XIAO pin map](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) · [Driver connections](https://docs.simplefoc.com/mini_v23_connect_hardware)

## Driver sourcing

Buy the [assembled SimpleFOCMini](https://www.makerfabs.com/simplefocmini.html) or use the [JLCPCB files](electronics/jlcpcb). For fabrication upload the [Gerber ZIP](electronics/jlcpcb/gerbers.zip), choose two-layer FR4 and top-side assembly, then upload the [assembly BOM](electronics/jlcpcb/bom.csv) and [placement file](electronics/jlcpcb/placements.csv). Match the TI DRV8316CTRGFR and its exposed-pad footprint, inspect the U2 pin-1 and LED polarity overlays and check stock before approving placement. The files cover 18 SMT placements. Hand-solder power leads, phase wires and signal headers. Board source is SimpleFOCMini commit 36469954. Its repository labels the board v2.3 and the schematic title block reads rev 2.2. The fabrication files here come from the same commit. An order and assembled-board test are outstanding. [Original board and schematic](https://github.com/simplefoc/SimpleFOCMini/tree/36469954fa6c82073743aabc020a3f2bc2e57a44) · [JLCPCB](https://jlcpcb.com/)

## Harness

| From | To |
|---|---|
| XIAO D0, D1, D3 (GPIO1, 2, 4) | Mini IN1, IN2, IN3 respectively |
| XIAO D8 (GPIO7) | Mini EN, 10 kΩ to GND |
| XIAO GND | Mini signal ground, supply negative, buffer ground and encoder ground |
| Bench +12 V | 1 A fuse → DC disconnect → Mini VCC. Fit 470 µF across VCC/GND at board, observing polarity |
| Mini M1, M2, M3 | Coil A, B, C |
| USB-C | Power and serial for XIAO. Keep Mini 3.3 V output separate |
| USB-fed XIAO 5V/VBUS | EM1 pin 4, orange. Confirm 4.5–5.5 V at reader under load |
| EM1 pin 1 brown | GND. Pin 2 unused |
| EM1 pin 3 blue, pin 5 yellow | Buffer inputs A1 and A2 |
| XIAO 3V3 | Buffer pins 20 and 1 |
| Buffer B1, B2 | XIAO D4, D5 (GPIO5, 6) respectively |

For the DIP-20 SN74LVC245AN, put 3.3 V on pins 20 (VCC) and 1 (DIR), ground on pins 10 and 19 (/OE), and 100 nF from 20 to 10 beside the chip. A1/A2 are pins 2/3. B1/B2 are pins 18/17. Tie remaining unused A inputs 4–9 to GND and leave their B outputs open. Verify A/B switch between valid logic levels while the axis moves and that the XIAO sees only 3.3 V logic. [TI pinout](https://www.ti.com/lit/ds/symlink/sn74lvc245a.pdf) · [EM1 cable colors](https://www.usdigital.com/products/accessories/cables/5-pin/ca-c5-w4-nc/)

## Flash and test

1. Install [PlatformIO Core](https://docs.platformio.org/en/latest/core/installation/index.html) and connect USB. From electronics run `pio run -e winder -t upload` for the winding counter. Open `pio device monitor -b 115200`. Send z to zero, ? to read, or - to subtract one accidental count. A backward crank crossing also increments the counter, so subtract twice to record a full unwound turn.
2. With the motor supply isolated, disconnect all winding-fixture wiring from the XIAO before connecting the axis harness. Install PlatformIO Core if you have not yet, then upload the axis firmware from electronics with `pio run -e xiao -t upload`. Open `pio device monitor -b 115200`. Leave the motor bus off. Send ? and preload the indicator by 1–2 mm and move the axis 12.70 mm farther into its range. Compare the difference between starting and ending counts with 300 counts in magnitude (allow one count at the endpoints). Return to the zero reading and check the count again. One quadrature count is 42.33 µm. Verify this at both ends of the intended travel.
3. Center the carriage with at least 30 mm free travel each way. The first pull can move it up to half an electrical period plus overshoot. Put the physical disconnect within reach and keep the axis horizontal and unloaded. Set the supply to 12 V, 0.3 A current limit. Apply bus power. The motor should remain disengaged. Send a once. The firmware ramps a stationary field up to 3 V per phase over one second, advances it 4 mm, checks encoder direction and travel, then returns. After each move it shifts the field back and forth in decaying steps so the carriage settles through rail friction. The sequence takes 6.6 seconds. It accepts 3–5 mm measured advance and at most 0.6 mm residual error. On failure it disables the bridge and prints `off:` with the reason. If the carriage sticks or jumps into a stop, cut bus power and check phase order, alignment, open joints and rail drag. Pull the bare carriage with the force gauge: the simulated alignment is dependable up to about 0.5 N of drag, and the first failures appear near 0.75 N. A bench supply measures bus current; use a phase probe or a DC injection test for winding current.
4. Send ? to read mode (0 off, 1 align, 2 sweep, 3 return, 4 hold). The reply also gives the raw count, the jog target and `x_mm`, the position from the alignment point. In hold, + and - request 1 mm increments out to ±5 mm. Let each step settle: a jog that would put the target more than 2.5 mm from the carriage is ignored, and the drive disarms at 3 mm. It also disarms with `off: no encoder movement` when the drive voltage climbs by 1.5 V without a single encoder count: look for a blocked carriage or a lost encoder signal. Send ! to disable immediately. The drive disarms 15 seconds after initial arming. Power-cycle and repeat from several starting positions. Verify travel independently with an indicator. Record following error and direction reversal behavior.
5. To measure motor constant independently of firmware, disconnect the bridge entirely. Restrain the carriage axially through a force gauge mounted to the base. Inject 0.20 A DC between A and B with C open using a current-limited supply. Record force for both polarities, power off and repeat at 16 equally spaced stations across 40 mm, omitting the repeated endpoint. Use one sixteenth of the electrical period between stations. Half the signed difference cancels a steady gauge offset. Peak expected force in the central region is roughly 2.1 N (1.155 × 0.20 A × about 9.3 N/A). Repeat near each end within the available travel. Record actual current, coil temperature, position and gauge resolution.
6. Measure cold line resistance and temperature. For a heating test on the disconnected winding use a known DC current between two phases, record input power I²R and monitor the hottest coil with an insulated thermocouple. Stop the first article at 45 °C. After switching off, measure resistance promptly. Estimate copper rise from ΔR/(0.00393 × cold R) near room temperature. Two-phase DC heating and balanced three-phase operation have different spatial heat distributions. Update the thermal model with the measured resistance and heat path before setting continuous service limits.

[Capture and apply encoder calibration, record the phase sweep and fit measured thrust](electronics/CALIBRATION.md).

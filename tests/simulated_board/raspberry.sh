#!/usr/bin/env bash
# Simulated Raspberry Pi: the GPIO chip is gpio-sim, from the Linux kernel, and
# Fuji drives it through the same path as a real Pi (gpiozero -> lgpio ->
# /dev/gpiochip0). Runs the track example (raspberry-pins.fj) with
# SIMULATED = false, presses the button on GPIO27 through the simulator and checks
# on the chip that the LEDs, the PWM and the servo really moved.
#
# Needs Linux with sudo (GitHub Actions is fine). What this does NOT prove: the
# electrical part (resistor, burnt LED, loose wire) and the Pi's own chip.
#
#   FUJI=/path/to/fuji bash tests/simulated_board/raspberry.sh
set -euo pipefail

FUJI=${FUJI:-fuji}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
OUT=${OUT:-$PWD/board-pi}
rm -rf "$OUT"; mkdir -p "$OUT"
failed=0
error() { echo "::error::$*"; failed=1; }

echo "== Simulated GPIO chip (gpio-sim, 28 lines like the Pi)"
if ! sudo modprobe gpio-sim 2>/dev/null; then
  sudo apt-get install -y -q "linux-modules-extra-$(uname -r)" > /dev/null
  sudo modprobe gpio-sim
fi
mountpoint -q /sys/kernel/config || sudo mount -t configfs none /sys/kernel/config
ls /dev/gpiochip* 2>/dev/null && echo "(chips that already existed, above)" || true
CFG=/sys/kernel/config/gpio-sim/fuji
sudo mkdir "$CFG" "$CFG/gpio-bank0"
echo 28 | sudo tee "$CFG/gpio-bank0/num_lines" > /dev/null
echo 1 | sudo tee "$CFG/live" > /dev/null
DEV=$(cat "$CFG/dev_name"); CHIP=$(cat "$CFG/gpio-bank0/chip_name")
echo "chip: /dev/$CHIP ($DEV)"
if [ "$CHIP" != gpiochip0 ]; then
  echo "::error::the simulated chip became $CHIP, but gpiozero uses gpiochip0"; exit 1
fi
# On the Pi this is the gpio group; here, direct permission for the test user.
sudo chmod 666 "/dev/$CHIP"
SIM=/sys/devices/platform/$DEV/$CHIP

# gpiozero finds out which Pi it is from the "Revision" line of /proc/cpuinfo.
# Here it says Raspberry Pi 4 B (c03111), mounted over the file, only in this test.
{ cat /proc/cpuinfo; printf 'Revision\t: c03111\nModel\t\t: Raspberry Pi 4 Model B (simulated)\n'; } > "$OUT/cpuinfo"
sudo mount --bind "$OUT/cpuinfo" /proc/cpuinfo
trap 'sudo umount /proc/cpuinfo 2>/dev/null || true' EXIT
grep Revision /proc/cpuinfo

echo "== Running the track example with SIMULATED = false"
sed "s#let SIMULATED = true#let SIMULATED = false#" \
  "$ROOT/tracks/robotics/examples/raspberry-pins.fj" > "$OUT/pins.fj"

# Watches the pins of the chip every ~5 ms and writes down each change.
watch_pins() {
  local before="" now v
  while :; do
    now=""
    for p in 17 18 12 27; do read -r v < "$SIM/sim_gpio$p/value"; now+="$v"; done
    [ "$now" != "$before" ] && echo "$EPOCHREALTIME 17=${now:0:1} 18=${now:1:1} 12=${now:2:1} 27=${now:3:1}"
    before=$now
    sleep 0.005
  done
}
watch_pins > "$OUT/pins-chip.txt" &
watcher=$!

"$FUJI" "$OUT/pins.fj" > "$OUT/pins.txt" 2>&1 &
fuji=$!

# The "finger": presses GPIO27 (button wired to GND) when Fuji reaches the button
# step. The chip itself tells when: the servo on GPIO12 got pulses and then stopped
# (arm.release()), and nothing else changed for 0.5 s. (Fuji's output to a file only
# arrives at the end, so waiting for the text doesn't work.)
servo_moved=0; still=0; size=-1
for _ in $(seq 400); do
  kill -0 "$fuji" 2>/dev/null || break
  grep -q " 12=1 " "$OUT/pins-chip.txt" && servo_moved=1
  now=$(stat -c %s "$OUT/pins-chip.txt")
  if [ "$servo_moved" = 1 ] && [ "$now" = "$size" ]; then
    still=$((still + 1)); [ "$still" -ge 10 ] && break
  else
    still=0
  fi
  size=$now
  sleep 0.05
done
[ "$servo_moved" = 1 ] || error "the servo on GPIO12 did not move before the button step"
kill -0 "$fuji" 2>/dev/null || error "Fuji had already ended before the button was pressed"
echo pull-down | sudo tee "$SIM/sim_gpio27/pull" > /dev/null
echo "button on GPIO27 pressed in the simulator (GPIO27 on the chip now: $(cat "$SIM/sim_gpio27/value"))"

st=0
for _ in $(seq 1200); do kill -0 "$fuji" 2>/dev/null || break; sleep 0.05; done
if kill -0 "$fuji" 2>/dev/null; then kill "$fuji"; error "Fuji took more than 60 s"; fi
wait "$fuji" || st=$?
kill "$watcher" 2>/dev/null || true

echo "--- Fuji (exit $st)"; cat "$OUT/pins.txt"
echo "--- changes on the chip: $(wc -l < "$OUT/pins-chip.txt") (first 40)"
head -40 "$OUT/pins-chip.txt"

[ "$st" = 0 ] || error "Fuji ended with $st"
if grep -q "FUJI ERROR\|INTERNAL ERROR\|Traceback" "$OUT/pins.txt"; then
  error "there was an error in Fuji's output"
fi
grep -q "pressed: LED on GPIO17 is on" "$OUT/pins.txt" \
  && echo "ok: Fuji saw the button pressed" || error "Fuji did not see the button on GPIO27"

# How many times each pin went from 0 to 1 on the chip.
rises() {
  awk -v p="$1=" '{ for (i = 2; i <= NF; i++) if (index($i, p) == 1) { v = substr($i, length(p) + 1);
    if (last == "0" && v == "1") n++; last = v } } END { print n + 0 }' "$OUT/pins-chip.txt"
}
s17=$(rises 17); s18=$(rises 18); s12=$(rises 12)
echo "rises on the chip: GPIO17=$s17 GPIO18=$s18 GPIO12=$s12"
[ "$s17" -ge 4 ] && echo "ok: the LED on GPIO17 blinked 3 times and turned on with the button" \
  || error "GPIO17 rose $s17 times; expected 4 (3 blinks + button)"
[ "$s18" -ge 2 ] && echo "ok: the PWM on GPIO18 moved on the chip" \
  || error "GPIO18 (PWM) did not move on the chip"
[ "$s12" -ge 2 ] && echo "ok: the servo on GPIO12 got pulses" \
  || error "GPIO12 (servo) got no pulses"

exit $failed

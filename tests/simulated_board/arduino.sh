#!/usr/bin/env bash
# Simulated Arduino Uno: compiles the real fuji_serial.ino, runs the .elf in
# simavr (arduino_sim.c), and Fuji talks to it over serial, the way it would with
# /dev/ttyACM0. Needs: arduino-cli with the arduino:avr core, simavr
# (libsimavr-dev, libelf-dev) and a C compiler.
#
#   FUJI=/path/to/fuji bash tests/simulated_board/arduino.sh
set -euo pipefail

FUJI=${FUJI:-fuji}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
OUT=${OUT:-$PWD/board-arduino}
MV_A0=600            # 600 mV on A0 = 600 * 1023 / 5000 = 122 in analogRead
rm -rf "$OUT"; mkdir -p "$OUT"
failed=0
error() { echo "::error::$*"; failed=1; }

echo "== Compiling the Arduino Uno sketch"
arduino-cli compile --fqbn arduino:avr:uno --output-dir "$OUT/sketch" \
  "$ROOT/tracks/robotics/arduino/fuji_serial"
ELF="$OUT/sketch/fuji_serial.ino.elf"

echo "== Compiling the simulator (simavr)"
cc -O2 -Wall -o "$OUT/arduino_sim" "$HERE/arduino_sim.c" \
  -I/usr/include/simavr -lsimavr -lelf -lutil

# Turns the simulated Arduino on, runs a Fuji program against it and leaves
# Fuji's output in $OUT/<name>.txt and the LED in $OUT/<name>-led.txt.
run() {
  local name=$1 source=$2
  rm -f "$OUT/port"
  "$OUT/arduino_sim" "$ELF" "$OUT/port" "$OUT/$name-led.txt" "$MV_A0" \
    2> "$OUT/$name-sim.txt" &
  local sim=$!
  for _ in $(seq 50); do [ -s "$OUT/port" ] && break; sleep 0.1; done
  local port; port=$(cat "$OUT/port")
  echo "port of the simulated Arduino: $port"
  sed -e "s#__PORT__#$port#" -e "s#let PORT = \"COM3\"#let PORT = \"$port\"#" \
      -e "s#let SIMULATED = true#let SIMULATED = false#" "$source" > "$OUT/$name.fj"
  local st=0
  timeout 60 "$FUJI" "$OUT/$name.fj" > "$OUT/$name.txt" 2>&1 || st=$?
  wait "$sim" || true
  echo "--- Fuji ($name, exit $st)"; cat "$OUT/$name.txt"
  echo "--- simulator"; cat "$OUT/$name-sim.txt"
  echo "--- LED (pin 13)"; cat "$OUT/$name-led.txt"
  [ "$st" = 0 ] || error "$name: Fuji ended with $st"
}

echo "== 1. Protocol, answer by answer"
run check "$HERE/arduino_check.fj"
if diff -u "$HERE/arduino_expected.txt" "$OUT/check.txt"; then
  echo "ok: the 6 answers of the Arduino match"
else
  error "the answers of the Arduino do not match arduino_expected.txt"
fi
[ "$(tr '\n' ' ' < "$OUT/check-led.txt")" = "LED 1 LED 0 LED 1 " ] \
  && echo "ok: the LED on pin 13 turned on, off and on" \
  || error "the LED on pin 13 did not follow LED 1, LED 0, LED 1"

echo "== 2. The track example (arduino-serial.fj) with SIMULATED = false"
run example "$ROOT/tracks/robotics/examples/arduino-serial.fj"
grep -qx "Arduino: READY" "$OUT/example.txt" \
  && echo "ok: the example got READY" || error "the example did not get READY"
[ "$(grep -cx "light 122 -> LED true" "$OUT/example.txt")" = 3 ] \
  && echo "ok: it read the sensor 3 times and turned the LED on (dark)" \
  || error "the example did not read 'light 122 -> LED true' 3 times"
[ "$(tr '\n' ' ' < "$OUT/example-led.txt")" = "LED 1 LED 0 " ] \
  && echo "ok: the LED turned on in the dark and off at the end" \
  || error "the LED of the example did not follow LED 1, LED 0"
if grep -q "FUJI ERROR\|INTERNAL ERROR\|Traceback" "$OUT"/check.txt "$OUT"/example.txt; then
  error "there was an error in Fuji's output"
fi

exit $failed

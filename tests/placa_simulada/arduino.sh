#!/usr/bin/env bash
# Arduino Uno simulado: compila o fuji_serial.ino de verdade, roda o .elf no
# simavr (arduino_sim.c) e a Fuji conversa com ele pela serial, como faria
# com o /dev/ttyACM0. Precisa de: arduino-cli com o core arduino:avr,
# simavr (libsimavr-dev, libelf-dev) e um compilador C.
#
#   FUJI=/caminho/do/fuji bash tests/placa_simulada/arduino.sh
set -euo pipefail

FUJI=${FUJI:-fuji}
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../.." && pwd)
SAIDA=${SAIDA:-$PWD/placa-arduino}
MV_A0=600            # 600 mV no A0 = 600 * 1023 / 5000 = 122 no analogRead
rm -rf "$SAIDA"; mkdir -p "$SAIDA"
falhou=0
erro() { echo "::error::$*"; falhou=1; }

echo "== Compilando o sketch do Arduino Uno"
arduino-cli compile --fqbn arduino:avr:uno --output-dir "$SAIDA/sketch" \
  "$RAIZ/trilhas/robotica/arduino/fuji_serial"
ELF="$SAIDA/sketch/fuji_serial.ino.elf"

echo "== Compilando o simulador (simavr)"
cc -O2 -Wall -o "$SAIDA/arduino_sim" "$AQUI/arduino_sim.c" \
  -I/usr/include/simavr -lsimavr -lelf -lutil

# Liga o Arduino simulado, roda um programa da Fuji contra ele e devolve
# a saída da Fuji em $SAIDA/<nome>.txt e o LED em $SAIDA/<nome>-led.txt.
rodar() {
  local nome=$1 fonte=$2
  rm -f "$SAIDA/porta"
  "$SAIDA/arduino_sim" "$ELF" "$SAIDA/porta" "$SAIDA/$nome-led.txt" "$MV_A0" \
    2> "$SAIDA/$nome-sim.txt" &
  local sim=$!
  for _ in $(seq 50); do [ -s "$SAIDA/porta" ] && break; sleep 0.1; done
  local porta; porta=$(cat "$SAIDA/porta")
  echo "porta do Arduino simulado: $porta"
  sed -e "s#__PORTA__#$porta#" -e "s#let PORTA = \"COM3\"#let PORTA = \"$porta\"#" \
      -e "s#let SIMULADO = true#let SIMULADO = false#" "$fonte" > "$SAIDA/$nome.fj"
  local st=0
  timeout 60 "$FUJI" "$SAIDA/$nome.fj" > "$SAIDA/$nome.txt" 2>&1 || st=$?
  wait "$sim" || true
  echo "--- Fuji ($nome, saída $st)"; cat "$SAIDA/$nome.txt"
  echo "--- simulador"; cat "$SAIDA/$nome-sim.txt"
  echo "--- LED (pino 13)"; cat "$SAIDA/$nome-led.txt"
  [ "$st" = 0 ] || erro "a Fuji terminou com $st em $nome"
}

echo "== 1. Protocolo, resposta por resposta"
rodar conferir "$AQUI/arduino_conferir.fj"
if diff -u "$AQUI/arduino_esperado.txt" "$SAIDA/conferir.txt"; then
  echo "ok: as 6 respostas do Arduino batem"
else
  erro "as respostas do Arduino não batem com arduino_esperado.txt"
fi
[ "$(tr '\n' ' ' < "$SAIDA/conferir-led.txt")" = "LED 1 LED 0 LED 1 " ] \
  && echo "ok: o LED do pino 13 acendeu, apagou e acendeu" \
  || erro "o LED do pino 13 não seguiu LED 1, LED 0, LED 1"

echo "== 2. O exemplo da trilha (arduino-serial.fj) com SIMULADO = false"
rodar exemplo "$RAIZ/trilhas/robotica/exemplos/arduino-serial.fj"
grep -qx "Arduino: PRONTO" "$SAIDA/exemplo.txt" \
  && echo "ok: o exemplo recebeu o PRONTO" || erro "o exemplo não recebeu o PRONTO"
[ "$(grep -cx "luz 122 -> LED true" "$SAIDA/exemplo.txt")" = 3 ] \
  && echo "ok: leu o sensor 3 vezes e mandou acender (escuro)" \
  || erro "o exemplo não leu 'luz 122 -> LED true' 3 vezes"
[ "$(tr '\n' ' ' < "$SAIDA/exemplo-led.txt")" = "LED 1 LED 0 " ] \
  && echo "ok: o LED acendeu no escuro e apagou no fim" \
  || erro "o LED do exemplo não seguiu LED 1, LED 0"
if grep -q "ERRO FUJI\|ERRO INTERNO\|Traceback" "$SAIDA"/conferir.txt "$SAIDA"/exemplo.txt; then
  erro "apareceu erro na saída da Fuji"
fi

exit $falhou

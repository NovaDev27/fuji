#!/usr/bin/env bash
# Raspberry Pi simulado: o chip de GPIO é o gpio-sim do kernel do Linux, e a
# Fuji mexe nele pelo mesmo caminho do Pi de verdade (gpiozero -> lgpio ->
# /dev/gpiochip0). Roda o exemplo da trilha (pinos-raspberry.fj) com
# SIMULADO = false, aperta o botão do GPIO27 pelo simulador e confere no chip
# que os LEDs, o PWM e o servo mexeram de verdade.
#
# Precisa de Linux com sudo (o GitHub Actions serve). O que isto NÃO prova:
# a parte elétrica (resistor, LED queimado, fio solto) e o chip do Pi em si.
#
#   FUJI=/caminho/do/fuji bash tests/placa_simulada/raspberry.sh
set -euo pipefail

FUJI=${FUJI:-fuji}
AQUI=$(cd "$(dirname "$0")" && pwd)
RAIZ=$(cd "$AQUI/../.." && pwd)
SAIDA=${SAIDA:-$PWD/placa-pi}
rm -rf "$SAIDA"; mkdir -p "$SAIDA"
falhou=0
erro() { echo "::error::$*"; falhou=1; }

echo "== Chip de GPIO simulado (gpio-sim, 28 linhas como o Pi)"
if ! sudo modprobe gpio-sim 2>/dev/null; then
  sudo apt-get install -y -q "linux-modules-extra-$(uname -r)" > /dev/null
  sudo modprobe gpio-sim
fi
mountpoint -q /sys/kernel/config || sudo mount -t configfs none /sys/kernel/config
ls /dev/gpiochip* 2>/dev/null && echo "(chips que já existiam acima)" || true
CFG=/sys/kernel/config/gpio-sim/fuji
sudo mkdir "$CFG" "$CFG/gpio-bank0"
echo 28 | sudo tee "$CFG/gpio-bank0/num_lines" > /dev/null
echo 1 | sudo tee "$CFG/live" > /dev/null
DEV=$(cat "$CFG/dev_name"); CHIP=$(cat "$CFG/gpio-bank0/chip_name")
echo "chip: /dev/$CHIP ($DEV)"
if [ "$CHIP" != gpiochip0 ]; then
  echo "::error::o chip simulado virou $CHIP, mas o gpiozero usa o gpiochip0"; exit 1
fi
# No Pi isso é o grupo gpio; aqui, permissão direta para o usuário do teste.
sudo chmod 666 "/dev/$CHIP"
SIM=/sys/devices/platform/$DEV/$CHIP

# O gpiozero descobre qual Pi é pela linha "Revision" do /proc/cpuinfo.
# Aqui ela diz Raspberry Pi 4 B (c03111), por cima do arquivo, só neste teste.
{ cat /proc/cpuinfo; printf 'Revision\t: c03111\nModel\t\t: Raspberry Pi 4 Model B (simulado)\n'; } > "$SAIDA/cpuinfo"
sudo mount --bind "$SAIDA/cpuinfo" /proc/cpuinfo
trap 'sudo umount /proc/cpuinfo 2>/dev/null || true' EXIT
grep Revision /proc/cpuinfo

echo "== Rodando o exemplo da trilha com SIMULADO = false"
sed "s#let SIMULADO = true#let SIMULADO = false#" \
  "$RAIZ/trilhas/robotica/exemplos/pinos-raspberry.fj" > "$SAIDA/pinos.fj"

# Fica olhando os pinos do chip a cada ~5 ms e anota cada mudança.
olhar() {
  local antes="" agora v
  while :; do
    agora=""
    for p in 17 18 12 27; do read -r v < "$SIM/sim_gpio$p/value"; agora+="$v"; done
    [ "$agora" != "$antes" ] && echo "$EPOCHREALTIME 17=${agora:0:1} 18=${agora:1:1} 12=${agora:2:1} 27=${agora:3:1}"
    antes=$agora
    sleep 0.005
  done
}
olhar > "$SAIDA/pinos-chip.txt" &
olho=$!

"$FUJI" "$SAIDA/pinos.fj" > "$SAIDA/pinos.txt" 2>&1 &
fuji=$!

# O "dedo": aperta o GPIO27 (botão ligado no GND) quando a Fuji chega no passo
# do botão. Quem diz isso é o próprio chip: o servo do GPIO12 recebeu pulsos e
# depois ficou parado (braco.soltar()), e nada mais mudou por 0,5 s. (A saída
# da Fuji num arquivo só chega no fim, então não dá para esperar pelo texto.)
servo_mexeu=0; parado=0; tamanho=-1
for _ in $(seq 400); do
  kill -0 "$fuji" 2>/dev/null || break
  grep -q " 12=1 " "$SAIDA/pinos-chip.txt" && servo_mexeu=1
  agora=$(stat -c %s "$SAIDA/pinos-chip.txt")
  if [ "$servo_mexeu" = 1 ] && [ "$agora" = "$tamanho" ]; then
    parado=$((parado + 1)); [ "$parado" -ge 10 ] && break
  else
    parado=0
  fi
  tamanho=$agora
  sleep 0.05
done
[ "$servo_mexeu" = 1 ] || erro "o servo do GPIO12 não mexeu antes do passo do botão"
kill -0 "$fuji" 2>/dev/null || erro "a Fuji já tinha terminado antes do botão ser apertado"
echo pull-down | sudo tee "$SIM/sim_gpio27/pull" > /dev/null
echo "botão do GPIO27 apertado no simulador (GPIO27 no chip agora: $(cat "$SIM/sim_gpio27/value"))"

st=0
for _ in $(seq 1200); do kill -0 "$fuji" 2>/dev/null || break; sleep 0.05; done
if kill -0 "$fuji" 2>/dev/null; then kill "$fuji"; erro "a Fuji passou de 60 s"; fi
wait "$fuji" || st=$?
kill "$olho" 2>/dev/null || true

echo "--- Fuji (saída $st)"; cat "$SAIDA/pinos.txt"
echo "--- mudanças no chip: $(wc -l < "$SAIDA/pinos-chip.txt") (primeiras 40)"
head -40 "$SAIDA/pinos-chip.txt"

[ "$st" = 0 ] || erro "a Fuji terminou com $st"
if grep -q "ERRO FUJI\|ERRO INTERNO\|Traceback" "$SAIDA/pinos.txt"; then
  erro "apareceu erro na saída da Fuji"
fi
grep -q "apertou: LED do GPIO17 ligado" "$SAIDA/pinos.txt" \
  && echo "ok: a Fuji viu o botão apertado" || erro "a Fuji não viu o botão do GPIO27"

# Quantas vezes cada pino subiu de 0 para 1 no chip.
subidas() {
  awk -v p="$1=" '{ for (i = 2; i <= NF; i++) if (index($i, p) == 1) { v = substr($i, length(p) + 1);
    if (ant == "0" && v == "1") n++; ant = v } } END { print n + 0 }' "$SAIDA/pinos-chip.txt"
}
s17=$(subidas 17); s18=$(subidas 18); s12=$(subidas 12)
echo "subidas no chip: GPIO17=$s17 GPIO18=$s18 GPIO12=$s12"
[ "$s17" -ge 4 ] && echo "ok: o LED do GPIO17 piscou 3 vezes e acendeu com o botão" \
  || erro "o GPIO17 subiu $s17 vezes; esperava 4 (3 piscadas + botão)"
[ "$s18" -ge 2 ] && echo "ok: o PWM do GPIO18 oscilou no chip" \
  || erro "o GPIO18 (PWM) não oscilou no chip"
[ "$s12" -ge 2 ] && echo "ok: o servo do GPIO12 recebeu pulsos" \
  || erro "o GPIO12 (servo) não recebeu pulsos"

exit $falhou

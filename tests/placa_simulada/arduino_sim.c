// arduino_sim.c — um Arduino Uno simulado para testar a Fuji sem placa.
//
// Roda o sketch COMPILADO de verdade (o .elf que a IDE do Arduino gravaria)
// num ATmega328P emulado pelo simavr, e liga a serial dele numa porta (pty)
// que a Fuji abre como se fosse o /dev/ttyACM0.
//
//   arduino_sim <sketch.elf> <arquivo-com-a-porta> <log-do-led> <mV-no-A0>
//
// - Escreve o nome da porta (ex.: /dev/pts/3) em <arquivo-com-a-porta>.
// - Como o Arduino de verdade, só "liga" quando alguém abre a porta.
// - Cada mudança do pino 13 (o LED da placa) vira uma linha "LED 1"/"LED 0"
//   em <log-do-led>, para conferir que o LED acendeu de verdade.
// - O A0 fica com a tensão dada (em milivolts), como um sensor parado.
// - Roda no ritmo do relógio de verdade (16 MHz), e termina quando a porta
//   é fechada ou depois de 120 s.

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <pty.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

#include "sim_avr.h"
#include "sim_elf.h"
#include "avr_uart.h"
#include "avr_ioport.h"
#include "avr_adc.h"

static int mestre = -1;
static int xon = 1;
static FILE *log_led;

static double agora(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static void uart_saida(struct avr_irq_t *irq, uint32_t valor, void *p) {
    (void)irq; (void)p;
    uint8_t c = (uint8_t)valor;
    if (write(mestre, &c, 1) < 0) { /* ninguém lendo: o byte se perde, como no fio */ }
}

static void uart_xon(struct avr_irq_t *irq, uint32_t v, void *p) { (void)irq; (void)v; (void)p; xon = 1; }
static void uart_xoff(struct avr_irq_t *irq, uint32_t v, void *p) { (void)irq; (void)v; (void)p; xon = 0; }

static void led(struct avr_irq_t *irq, uint32_t valor, void *p) {
    (void)irq; (void)p;
    static int ultimo = 0;          // o pino começa em 0 (LED apagado)
    int agora_led = valor ? 1 : 0;
    if (agora_led == ultimo) return; // o pinMode() no setup avisa "0" sem mudar nada
    ultimo = agora_led;
    fprintf(log_led, "LED %d\n", agora_led);
    fflush(log_led);
}

int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "uso: %s <sketch.elf> <arquivo-com-a-porta> <log-do-led> <mV-no-A0>\n", argv[0]);
        return 2;
    }
    elf_firmware_t f;
    memset(&f, 0, sizeof f);
    if (elf_read_firmware(argv[1], &f) != 0) {
        fprintf(stderr, "não consegui ler o sketch %s\n", argv[1]);
        return 1;
    }
    avr_t *avr = avr_make_mcu_by_name("atmega328p");
    if (!avr) {
        fprintf(stderr, "o simavr não tem o atmega328p\n");
        return 1;
    }
    avr_init(avr);
    avr_load_firmware(avr, &f);
    avr->frequency = 16000000;                  // Arduino Uno
    avr->vcc = avr->avcc = avr->aref = 5000;    // 5 V, em mV

    log_led = fopen(argv[3], "w");
    if (!log_led) { perror(argv[3]); return 1; }

    // A porta: o lado "mestre" fica aqui; o "escravo" (/dev/pts/N) é da Fuji.
    int escravo;
    char nome[256];
    if (openpty(&mestre, &escravo, nome, NULL, NULL) < 0) { perror("openpty"); return 1; }
    close(escravo);       // fechado: o mestre vê POLLHUP até a Fuji abrir a porta
    fcntl(mestre, F_SETFL, fcntl(mestre, F_GETFL) | O_NONBLOCK);
    FILE *fp = fopen(argv[2], "w");
    if (!fp) { perror(argv[2]); return 1; }
    fprintf(fp, "%s\n", nome);
    fclose(fp);

    // Serial 0 (pinos 0 e 1, o USB do Uno) ligada na porta.
    uint32_t flags = 0;
    avr_ioctl(avr, AVR_IOCTL_UART_GET_FLAGS('0'), &flags);
    flags &= ~AVR_UART_FLAG_STDIO;              // nada de copiar a serial na tela
    avr_ioctl(avr, AVR_IOCTL_UART_SET_FLAGS('0'), &flags);
    avr_irq_t *entrada = avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_INPUT);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUTPUT), uart_saida, NULL);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUT_XON), uart_xon, NULL);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUT_XOFF), uart_xoff, NULL);

    // Pino 13 do Uno = PB5.
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), 5), led, NULL);

    // A0 com tensão fixa.
    avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0), (uint32_t)atoi(argv[4]));

    // Espera a Fuji abrir a porta (o Arduino de verdade reinicia nessa hora).
    double limite = agora() + 60;
    for (;;) {
        struct pollfd p = { mestre, POLLIN, 0 };
        poll(&p, 1, 20);
        if (!(p.revents & POLLHUP)) break;
        if (agora() > limite) { fprintf(stderr, "ninguém abriu a porta em 60 s\n"); return 1; }
    }
    fprintf(stderr, "porta %s aberta: Arduino ligado\n", nome);

    uint8_t fila[4096];
    ssize_t n_fila = 0, i_fila = 0;
    double t0 = agora();
    uint64_t c0 = avr->cycle;
    limite = t0 + 120;
    for (;;) {
        for (int k = 0; k < 2000; k++) {
            int estado = avr_run(avr);
            if (estado == cpu_Done || estado == cpu_Crashed) {
                fprintf(stderr, "o Arduino parou (estado %d)\n", estado);
                return 1;
            }
        }
        if (i_fila >= n_fila) {
            i_fila = n_fila = 0;
            ssize_t r = read(mestre, fila, sizeof fila);
            if (r > 0) {
                n_fila = r;
            } else if (r < 0 && errno == EIO) {
                fprintf(stderr, "porta fechada: Arduino desligado\n");
                return 0;
            }
        }
        while (xon && i_fila < n_fila)
            avr_raise_irq(entrada, fila[i_fila++]);

        // No ritmo do relógio de verdade: o millis() do sketch bate com o da Fuji.
        double simulado = (double)(avr->cycle - c0) / avr->frequency;
        double real = agora() - t0;
        if (simulado > real + 0.001)
            usleep((useconds_t)((simulado - real) * 1e6));
        if (agora() > limite) {
            fprintf(stderr, "passou de 120 s: desligando\n");
            return 1;
        }
    }
}

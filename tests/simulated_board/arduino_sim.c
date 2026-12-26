// arduino_sim.c — a simulated Arduino Uno to test Fuji without a board.
//
// Runs the real COMPILED sketch (the .elf the Arduino IDE would upload) on an
// ATmega328P emulated by simavr, and connects its serial to a port (pty) that Fuji
// opens as if it were /dev/ttyACM0.
//
//   arduino_sim <sketch.elf> <file-with-the-port> <led-log> <mV-on-A0>
//
// - Writes the name of the port (e.g. /dev/pts/3) to <file-with-the-port>.
// - Like the real Arduino, it only "turns on" when somebody opens the port.
// - Each change of pin 13 (the board LED) becomes a line "LED 1"/"LED 0" in
//   <led-log>, to check that the LED really turned on.
// - A0 stays at the given voltage (in millivolts), like a sensor that doesn't move.
// - Runs at the pace of the real clock (16 MHz), and ends when the port is closed
//   or after 120 s.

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

static int main_side = -1;
static int xon = 1;
static FILE *log_led;

static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec + t.tv_nsec / 1e9;
}

static void uart_output(struct avr_irq_t *irq, uint32_t value, void *p) {
    (void)irq; (void)p;
    uint8_t c = (uint8_t)value;
    if (write(main_side, &c, 1) < 0) { /* nobody reading: the byte is lost, like on a wire */ }
}

static void uart_xon(struct avr_irq_t *irq, uint32_t v, void *p) { (void)irq; (void)v; (void)p; xon = 1; }
static void uart_xoff(struct avr_irq_t *irq, uint32_t v, void *p) { (void)irq; (void)v; (void)p; xon = 0; }

static void led(struct avr_irq_t *irq, uint32_t value, void *p) {
    (void)irq; (void)p;
    static int last = 0;          // the pin starts at 0 (LED off)
    int led_now = value ? 1 : 0;
    if (led_now == last) return; // pinMode() in setup reports "0" without changing anything
    last = led_now;
    fprintf(log_led, "LED %d\n", led_now);
    fflush(log_led);
}

int main(int argc, char **argv) {
    if (argc != 5) {
        fprintf(stderr, "usage: %s <sketch.elf> <file-with-the-port> <led-log> <mV-on-A0>\n", argv[0]);
        return 2;
    }
    elf_firmware_t f;
    memset(&f, 0, sizeof f);
    if (elf_read_firmware(argv[1], &f) != 0) {
        fprintf(stderr, "could not read the sketch %s\n", argv[1]);
        return 1;
    }
    avr_t *avr = avr_make_mcu_by_name("atmega328p");
    if (!avr) {
        fprintf(stderr, "simavr does not have the atmega328p\n");
        return 1;
    }
    avr_init(avr);
    avr_load_firmware(avr, &f);
    avr->frequency = 16000000;                  // Arduino Uno
    avr->vcc = avr->avcc = avr->aref = 5000;    // 5 V, in mV

    log_led = fopen(argv[3], "w");
    if (!log_led) { perror(argv[3]); return 1; }

    // The port: the main side stays here; the other side (/dev/pts/N) is Fuji's.
    int fuji_side;
    char name[256];
    if (openpty(&main_side, &fuji_side, name, NULL, NULL) < 0) { perror("openpty"); return 1; }
    close(fuji_side);       // closed: the main side sees POLLHUP until Fuji opens the port
    fcntl(main_side, F_SETFL, fcntl(main_side, F_GETFL) | O_NONBLOCK);
    FILE *fp = fopen(argv[2], "w");
    if (!fp) { perror(argv[2]); return 1; }
    fprintf(fp, "%s\n", name);
    fclose(fp);

    // Serial 0 (pins 0 and 1, the USB of the Uno) connected to the port.
    uint32_t flags = 0;
    avr_ioctl(avr, AVR_IOCTL_UART_GET_FLAGS('0'), &flags);
    flags &= ~AVR_UART_FLAG_STDIO;              // no copy of the serial on the screen
    avr_ioctl(avr, AVR_IOCTL_UART_SET_FLAGS('0'), &flags);
    avr_irq_t *input = avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_INPUT);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUTPUT), uart_output, NULL);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUT_XON), uart_xon, NULL);
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUT_XOFF), uart_xoff, NULL);

    // Pin 13 of the Uno = PB5.
    avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), 5), led, NULL);

    // A0 with a fixed voltage.
    avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_ADC_GETIRQ, ADC_IRQ_ADC0), (uint32_t)atoi(argv[4]));

    // Wait for Fuji to open the port (the real Arduino restarts at this point).
    double limit = now() + 60;
    for (;;) {
        struct pollfd p = { main_side, POLLIN, 0 };
        poll(&p, 1, 20);
        if (!(p.revents & POLLHUP)) break;
        if (now() > limit) { fprintf(stderr, "nobody opened the port in 60 s\n"); return 1; }
    }
    fprintf(stderr, "port %s open: Arduino on\n", name);

    uint8_t queue[4096];
    ssize_t n_queue = 0, i_queue = 0;
    double t0 = now();
    uint64_t c0 = avr->cycle;
    limit = t0 + 120;
    for (;;) {
        for (int k = 0; k < 2000; k++) {
            int state = avr_run(avr);
            if (state == cpu_Done || state == cpu_Crashed) {
                fprintf(stderr, "the Arduino stopped (state %d)\n", state);
                return 1;
            }
        }
        if (i_queue >= n_queue) {
            i_queue = n_queue = 0;
            ssize_t r = read(main_side, queue, sizeof queue);
            if (r > 0) {
                n_queue = r;
            } else if (r < 0 && errno == EIO) {
                fprintf(stderr, "port closed: Arduino off\n");
                return 0;
            }
        }
        while (xon && i_queue < n_queue)
            avr_raise_irq(input, queue[i_queue++]);

        // At the pace of the real clock: the sketch's millis() matches Fuji's.
        double simulated = (double)(avr->cycle - c0) / avr->frequency;
        double real = now() - t0;
        if (simulated > real + 0.001)
            usleep((useconds_t)((simulated - real) * 1e6));
        if (now() > limit) {
            fprintf(stderr, "more than 120 s: turning off\n");
            return 1;
        }
    }
}

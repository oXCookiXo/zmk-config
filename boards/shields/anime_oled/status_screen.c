/*
 * SPDX-License-Identifier: MIT
 *
 * Portrait status screen for a 128x32 OLED on a split peripheral. The art reacts
 * to this half's own key presses, the only typing a peripheral can see.
 */

#include <stdio.h>
#include <string.h>

#include <zephyr/drivers/gpio.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>
#include <zephyr/sys/util.h>

#include <lvgl.h>

#include <zmk/battery.h>
#include <zmk/display/status_screen.h>
#include <zmk/event_manager.h>
#include <zmk/events/position_state_changed.h>
#include <zmk/events/sensor_event.h>
#include <zmk/split/bluetooth/peripheral.h>

#include "art.h"

#define TICK_MS 100

/* Portrait size. The panel itself is 128 wide and 32 tall. */
#define SCREEN_W 32
#define SCREEN_H 128
#define ART_Y (SCREEN_H - ART_H)

#define STRIDE (SCREEN_H / 8)
#define PALETTE_BYTES 8

static atomic_t presses = ATOMIC_INIT(0);

static uint8_t image[PALETTE_BYTES + STRIDE * SCREEN_W] = {
    /* LVGL white shows as an unlit pixel on this panel, black as a lit one. */
    0xff, 0xff, 0xff, 0xff, 0x00, 0x00, 0x00, 0xff,
};
static uint8_t frame[STRIDE * SCREEN_W];

static const lv_img_dsc_t image_dsc = {
    .header.cf = LV_IMG_CF_INDEXED_1BIT,
    .header.w = SCREEN_H,
    .header.h = SCREEN_W,
    .data_size = sizeof(image),
    .data = image,
};
static lv_obj_t *image_obj;

struct glyph {
    char c;
    uint8_t rows[7];
};

static const struct glyph font[] = {
    {'0', {0x0e, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0e}},
    {'1', {0x04, 0x0c, 0x04, 0x04, 0x04, 0x04, 0x0e}},
    {'2', {0x0e, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1f}},
    {'3', {0x0e, 0x11, 0x01, 0x06, 0x01, 0x11, 0x0e}},
    {'4', {0x02, 0x06, 0x0a, 0x12, 0x1f, 0x02, 0x02}},
    {'5', {0x1f, 0x10, 0x1e, 0x01, 0x01, 0x11, 0x0e}},
    {'6', {0x06, 0x08, 0x10, 0x1e, 0x11, 0x11, 0x0e}},
    {'7', {0x1f, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08}},
    {'8', {0x0e, 0x11, 0x11, 0x0e, 0x11, 0x11, 0x0e}},
    {'9', {0x0e, 0x11, 0x11, 0x0f, 0x01, 0x02, 0x0c}},
    {'%', {0x19, 0x19, 0x02, 0x04, 0x08, 0x13, 0x13}},
    {'A', {0x0e, 0x11, 0x11, 0x1f, 0x11, 0x11, 0x11}},
    {'B', {0x1e, 0x11, 0x11, 0x1e, 0x11, 0x11, 0x1e}},
};

/* Bluetooth rune, and an X for no link to the dongle. */
static const uint8_t icon_linked[7] = {0x04, 0x16, 0x0d, 0x06, 0x0d, 0x16, 0x04};
static const uint8_t icon_unlinked[7] = {0x00, 0x11, 0x0a, 0x04, 0x0a, 0x11, 0x00};

static void set_px(int x, int y, bool lit) {
    if (x < 0 || x >= SCREEN_W || y < 0 || y >= SCREEN_H) {
        return;
    }
    /* The panel is mounted on its side, so the portrait top is its right edge. */
    int col = SCREEN_H - 1 - y;
    WRITE_BIT(frame[x * STRIDE + col / 8], 7 - col % 8, lit);
}

static void draw_rows(const uint8_t rows[7], int x, int y, bool lit) {
    for (int r = 0; r < 7; r++) {
        for (int c = 0; c < 5; c++) {
            if (rows[r] & BIT(4 - c)) {
                set_px(x + c, y + r, lit);
            }
        }
    }
}

static void draw_text(const char *text, int x, int y, bool lit) {
    for (; *text; text++, x += 6) {
        for (size_t i = 0; i < ARRAY_SIZE(font); i++) {
            if (font[i].c == *text) {
                draw_rows(font[i].rows, x, y, lit);
                break;
            }
        }
    }
}

static void draw_art(const uint8_t *art) {
    for (int y = 0; y < ART_H; y++) {
        for (int x = 0; x < SCREEN_W; x++) {
            set_px(x, ART_Y + y, art[y * (SCREEN_W / 8) + x / 8] & BIT(7 - x % 8));
        }
    }
}

static void draw_header(void) {
    char text[5];
    uint8_t battery = MIN(zmk_battery_state_of_charge(), 100);
    int len = snprintf(text, sizeof(text), "%u%%", battery);

    draw_rows(zmk_split_bt_peripheral_is_connected() ? icon_linked : icon_unlinked, 0, 1, true);
    draw_text(text, SCREEN_W + 1 - len * 6, 1, true);
}

#if IS_ENABLED(CONFIG_ANIME_OLED_SHENRON)

/* Key presses on this half to fill one ball. */
#define KEYS_PER_BALL 40
#define HOLD_LOOPS 6

enum phase { COLLECT, FOUND, SUMMON, HOLD, SCATTER };

static void draw_scene(uint32_t pressed, uint32_t tick) {
    static enum phase phase = COLLECT;
    static uint32_t keys;
    static uint32_t ball;
    static uint32_t pos;

    if (phase == COLLECT || phase == FOUND) {
        keys += pressed;
    }
    if (phase == COLLECT && keys >= KEYS_PER_BALL) {
        keys -= KEYS_PER_BALL;
        phase = FOUND;
        pos = 0;
    }

    switch (phase) {
    case COLLECT: {
        uint32_t step = keys * FILL_STEPS / KEYS_PER_BALL;
        draw_art(collect_art[(ball * FILL_STEPS + step) * SHIMMER_FRAMES +
                             tick / 4 % SHIMMER_FRAMES]);
        break;
    }
    case FOUND:
        draw_art(found_art[ball * FOUND_FRAMES + pos]);
        if (++pos == FOUND_FRAMES) {
            pos = 0;
            ball++;
            phase = ball == BALLS ? SUMMON : COLLECT;
        }
        break;
    case SUMMON:
        draw_art(summon_art[pos]);
        if (++pos == ARRAY_SIZE(summon_art)) {
            pos = 0;
            phase = HOLD;
        }
        break;
    case HOLD:
        draw_art(hold_art[pos % ARRAY_SIZE(hold_art)]);
        if (++pos == ARRAY_SIZE(hold_art) * HOLD_LOOPS) {
            pos = 0;
            phase = SCATTER;
        }
        break;
    case SCATTER:
        draw_art(scatter_art[pos]);
        if (++pos == ARRAY_SIZE(scatter_art)) {
            keys = 0;
            ball = 0;
            phase = COLLECT;
        }
        break;
    }
}

#else

/* TEMPORARY knob test: live level of each encoder pin, and how often it went low. */
static const struct gpio_dt_spec knob_pins[] = {
    GPIO_DT_SPEC_GET(DT_NODELABEL(right_encoder), a_gpios),
    GPIO_DT_SPEC_GET(DT_NODELABEL(right_encoder), b_gpios),
};
static atomic_t knob_lows[ARRAY_SIZE(knob_pins)];

static int knob_listener(const zmk_event_t *eh) {
    static int last[ARRAY_SIZE(knob_pins)] = {1, 1};

    for (size_t i = 0; i < ARRAY_SIZE(knob_pins); i++) {
        int level = gpio_pin_get_dt(&knob_pins[i]);

        if (level == 0 && last[i] == 1) {
            atomic_inc(&knob_lows[i]);
        }
        last[i] = level;
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(knob_test, knob_listener);
ZMK_SUBSCRIPTION(knob_test, zmk_sensor_event);

static void draw_knob_test(void) {
    for (int y = ART_Y; y < ART_Y + 48; y++) {
        for (int x = 0; x < SCREEN_W; x++) {
            set_px(x, y, false);
        }
    }
    for (size_t i = 0; i < ARRAY_SIZE(knob_pins); i++) {
        char text[6];
        int y = ART_Y + 4 + i * 22;

        snprintf(text, sizeof(text), "%c %d", (char)('A' + i),
                 gpio_pin_get_dt(&knob_pins[i]) == 1);
        draw_text(text, 1, y, true);
        snprintf(text, sizeof(text), "%u", (unsigned int)atomic_get(&knob_lows[i]) % 10000);
        draw_text(text, 1, y + 9, true);
    }
}

static void draw_scene(uint32_t pressed, uint32_t tick) {
    /* Decaying average of typing speed: 1000 is about 1.2 keys per second. */
    static uint32_t energy;

    energy = MIN(energy + pressed * 256, 30000);
    energy -= DIV_ROUND_UP(energy, 32);

    int level = energy > 1800 ? 2 : energy > 600 ? 1 : 0;

    draw_art(menace_art[level * MENACE_FRAMES + tick % MENACE_FRAMES]);
    draw_knob_test();
}

#endif

static void tick_cb(lv_timer_t *timer) {
    static uint32_t tick;

    memset(frame, 0, sizeof(frame));
    draw_scene((uint32_t)atomic_set(&presses, 0), tick++);
    draw_header();

    /* Skip the I2C transfer when nothing moved. */
    if (memcmp(image + PALETTE_BYTES, frame, sizeof(frame)) != 0) {
        memcpy(image + PALETTE_BYTES, frame, sizeof(frame));
        lv_obj_invalidate(image_obj);
    }
}

static int press_listener(const zmk_event_t *eh) {
    const struct zmk_position_state_changed *ev = as_zmk_position_state_changed(eh);

    if (ev != NULL && ev->state) {
        atomic_inc(&presses);
    }
    return ZMK_EV_EVENT_BUBBLE;
}

ZMK_LISTENER(anime_oled, press_listener);
ZMK_SUBSCRIPTION(anime_oled, zmk_position_state_changed);

lv_obj_t *zmk_display_status_screen() {
    lv_obj_t *screen = lv_obj_create(NULL);

    image_obj = lv_img_create(screen);
    lv_img_set_src(image_obj, &image_dsc);
    lv_obj_align(image_obj, LV_ALIGN_TOP_LEFT, 0, 0);

    lv_timer_create(tick_cb, TICK_MS, NULL);

    return screen;
}

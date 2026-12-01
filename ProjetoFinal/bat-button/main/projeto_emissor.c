#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include "wifi.h"
#include "mqtt.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_timer.h"

#define WIFI_SSID "iPhone"
#define WIFI_PASSWORD "luizalinda"
#define MQTT_ADDRS "mqtt://172.20.10.6:1883"
#define MQTT_TOPIC "gotham/dpgc/lucas&luiza/batsignal"
#define MQTT_STATUS_TOPIC "gotham/dpgc/lucas&luiza/status"
#define HEARTBEAT_INTERVAL_US (30 * 1000000LL) // 30 s em microssegundos
#define PUSH_BUTTON_PIN GPIO_NUM_4
#define TAG "::MAIN::"

volatile bool isPressed = false;
volatile bool isOn = false;

static void button_intr(void*) {
    isPressed = true;
}

void data_callback(const char* data, int data_len)
{
    if (strncmp(data, "BAT_SIGNAL_ON", data_len) == 0) {
        isOn = true;
        ESP_LOGI(TAG, "[ALERTA] Bat-Sinal Ativado! O Cavaleiro das Trevas foi convocado.");
    } 
    else if (strncmp(data, "BAT_SIGNAL_OFF", data_len) == 0) {
        isOn = false;
        ESP_LOGI(TAG, "[INFO] Bat-Sinal Desativado.");
    }
}

// Publica o status e o tempo de atividade do nó
static void publish_heartbeat(void)
{
    char payload[96];
    int64_t uptime_s = esp_timer_get_time() / 1000000; // tempo desde o boot

    snprintf(payload, sizeof(payload),
             "{\"device\": \"bat_button\", \"status\": \"ONLINE\", \"uptime_s\": %" PRId64 "}",
             uptime_s);

    __mqtt_publish_data(MQTT_STATUS_TOPIC, payload);
    ESP_LOGI(TAG, "Heartbeat: %s", payload);
}

void init()
{
    gpio_config_t push_bttn_config = {
        .pin_bit_mask = 1UL << PUSH_BUTTON_PIN,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_NEGEDGE
    };
    gpio_config(&push_bttn_config);

    gpio_install_isr_service(0);
    gpio_isr_handler_add(PUSH_BUTTON_PIN, button_intr, NULL);
}

void app_main(void)
{
    bool mqtt_started = false;

    init();
    __wifi_init();
    __wifi_connect(WIFI_SSID, WIFI_PASSWORD);
    if(__wifi_is_connected())
    {
        __mqtt_set_callback(data_callback);
        __mqtt_set_addrs(MQTT_ADDRS);
        __mqtt_set_topic(MQTT_TOPIC);
        __mqtt_app_start();
        mqtt_started = true;
    }

    int64_t last_heartbeat = esp_timer_get_time();

    while(1)
    {
        if(isPressed)
        {
            isOn = !isOn;
            char* message = (isOn) ? "BAT_SIGNAL_ON" : "BAT_SIGNAL_OFF";
            __mqtt_publish_data(MQTT_TOPIC, message);
            isPressed = false;
        }

        int64_t now = esp_timer_get_time();
        if(mqtt_started && (now - last_heartbeat >= HEARTBEAT_INTERVAL_US))
        {
            publish_heartbeat();
            last_heartbeat = now;
        }

        vTaskDelay(pdMS_TO_TICKS(100));
    }
}
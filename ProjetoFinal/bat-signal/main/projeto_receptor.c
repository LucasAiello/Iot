#include <stdio.h>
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
#define HEARTBEAT_INTERVAL_MS 30000
#define LED_PIN GPIO_NUM_4
#define TAG "::MAIN::"

// Publica o status e o tempo de atividade do nó
static void publish_heartbeat(void)
{
    char payload[96];
    int64_t uptime_s = esp_timer_get_time() / 1000000; // tempo desde o boot

    snprintf(payload, sizeof(payload),
             "{\"device\": \"bat_led\", \"status\": \"ONLINE\", \"uptime_s\": %" PRId64 "}",
             uptime_s);

    __mqtt_publish_data(MQTT_STATUS_TOPIC, payload);
    ESP_LOGI(TAG, "Heartbeat: %s", payload);
}

void init()
{
    gpio_config_t led_config = {
        .pin_bit_mask = 1UL << LED_PIN,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
    };
    gpio_config(&led_config);
}

void app_main(void)
{
    init();
    __wifi_init();
    __wifi_connect(WIFI_SSID, WIFI_PASSWORD);
    if(__wifi_is_connected())
    {
        __mqtt_set_addrs(MQTT_ADDRS);
        __mqtt_set_topic(MQTT_TOPIC);
        __mqtt_app_start();

        while(1)
        {
            vTaskDelay(pdMS_TO_TICKS(HEARTBEAT_INTERVAL_MS));
            publish_heartbeat();
        }
    }
}
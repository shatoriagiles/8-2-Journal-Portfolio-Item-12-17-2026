import time
import board
import busio
import adafruit_ahtx0
import serial

from datetime import datetime
from queue import Queue, Empty
from gpiozero import PWMLED, Button
from statemachine import StateMachine, State
from RPLCD.gpio import CharLCD
from RPi import GPIO

RED_LED_PIN = 18
BLUE_LED_PIN = 23

MODE_BUTTON_PIN = 12
UP_BUTTON_PIN = 25
DOWN_BUTTON_PIN = 24

DEFAULT_TEMPERATURE = 72
UART_PORT = "/dev/serial0"
BAUD_RATE = 115200

red_led = PWMLED(RED_LED_PIN)
blue_led = PWMLED(BLUE_LED_PIN)

mode_button = Button(MODE_BUTTON_PIN, bounce_time=0.2)
up_button = Button(UP_BUTTON_PIN, bounce_time=0.2)
down_button = Button(DOWN_BUTTON_PIN, bounce_time=0.2)

i2c = busio.I2C(board.SCL, board.SDA)
sensor = adafruit_ahtx0.AHTx0(i2c)

lcd = CharLCD(
    numbering_mode=GPIO.BCM,
    cols=16,
    rows=2,
    pin_rs=26,
    pin_e=19,
    pins_data=[13, 6, 5, 11]
)

uart = serial.Serial(
    port=UART_PORT,
    baudrate=BAUD_RATE,
    bytesize=serial.EIGHTBITS,
    parity=serial.PARITY_NONE,
    stopbits=serial.STOPBITS_ONE,
    timeout=1
)

button_events = Queue()


class Thermostat(StateMachine):

    off = State("OFF", initial=True)
    heating = State("HEAT")
    cooling = State("COOL")

    change_mode = (
        off.to(heating)
        | heating.to(cooling)
        | cooling.to(off)
    )


thermostat = Thermostat()

set_temperature = DEFAULT_TEMPERATURE
current_temperature = 0
previous_led_status = None


def get_temperature():
    celsius = sensor.temperature
    fahrenheit = celsius * 9 / 5 + 32
    return round(fahrenheit, 1)


def increase_temperature():
    global set_temperature

    set_temperature = min(85, set_temperature + 1)


def decrease_temperature():
    global set_temperature

    set_temperature = max(50, set_temperature - 1)


def process_buttons():
    while True:
        try:
            event = button_events.get_nowait()

            if event == "MODE":
                thermostat.change_mode()

            elif event == "UP":
                increase_temperature()

            elif event == "DOWN":
                decrease_temperature()

        except Empty:
            break


def update_leds():
    global previous_led_status

    state = thermostat.current_state.id

    if state == "off":
        led_status = "OFF"

    elif state == "heating":
        if current_temperature < set_temperature:
            led_status = "RED_FADE"
        else:
            led_status = "RED_SOLID"

    elif state == "cooling":
        if current_temperature > set_temperature:
            led_status = "BLUE_FADE"
        else:
            led_status = "BLUE_SOLID"

    if led_status == previous_led_status:
        return

    red_led.off()
    blue_led.off()

    if led_status == "RED_FADE":
        red_led.pulse(
            fade_in_time=1,
            fade_out_time=1,
            background=True
        )

    elif led_status == "RED_SOLID":
        red_led.on()

    elif led_status == "BLUE_FADE":
        blue_led.pulse(
            fade_in_time=1,
            fade_out_time=1,
            background=True
        )

    elif led_status == "BLUE_SOLID":
        blue_led.on()

    previous_led_status = led_status


def update_display():
    date_time = datetime.now().strftime("%m/%d/%y %H:%M")

    if int(time.monotonic() / 2) % 2 == 0:
        second_line = f"Temp: {current_temperature:.1f}F"
    else:
        state = thermostat.current_state.name
        second_line = f"{state} Set: {set_temperature}F"

    lcd.cursor_pos = (0, 0)
    lcd.write_string(date_time.ljust(16)[:16])

    lcd.cursor_pos = (1, 0)
    lcd.write_string(second_line.ljust(16)[:16])


def send_uart_data():
    state = thermostat.current_state.name

    data = (
        f"{state},"
        f"{current_temperature:.1f},"
        f"{set_temperature}\r\n"
    )

    uart.write(data.encode("utf-8"))
    print(data.strip())


mode_button.when_pressed = lambda: button_events.put("MODE")
up_button.when_pressed = lambda: button_events.put("UP")
down_button.when_pressed = lambda: button_events.put("DOWN")

last_uart_time = time.monotonic() - 30
last_sensor_time = time.monotonic() - 1
last_display_time = time.monotonic() - 1

try:
    while True:
        current_time = time.monotonic()

        process_buttons()

        if current_time - last_sensor_time >= 1:
            current_temperature = get_temperature()
            last_sensor_time = current_time

        update_leds()

        if current_time - last_display_time >= 1:
            update_display()
            last_display_time = current_time

        if current_time - last_uart_time >= 30:
            send_uart_data()
            last_uart_time = current_time

        time.sleep(0.1)

except KeyboardInterrupt:
    print("Thermostat stopped")

finally:
    mode_button.close()
    up_button.close()
    down_button.close()

    red_led.off()
    blue_led.off()

    red_led.close()
    blue_led.close()

    lcd.clear()
    lcd.close()

    uart.close()
    i2c.deinit()

    GPIO.cleanup()

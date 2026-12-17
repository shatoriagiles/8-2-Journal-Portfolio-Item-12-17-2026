

from time import sleep
from gpiozero import PWMLED

LED_GPIO = 17


def demonstrate_duty_cycle(led):

    print("Testing duty cycles at 100 Hz...")
    led.frequency = 100
    for percent in (0, 25, 50, 75, 100):
        led.value = percent / 100.0
        print(f"Duty cycle: {percent}%")
        sleep(2)
    led.off()
    sleep(1)


def demonstrate_frequency(led):

    print("Testing PWM frequencies at 50% duty cycle...")
    led.value = 0.5
    for frequency in (1, 2, 5, 10, 100):
        led.frequency = frequency
        print(f"Frequency: {frequency} Hz; duty cycle: 50%")
        sleep(4)
    led.off()
    sleep(1)


def fade_led(led, cycles=3):

    print("Fading LED in and out...")
    led.frequency = 100
    for _ in range(cycles):
        for percent in range(0, 101, 5):
            led.value = percent / 100.0
            sleep(0.05)
        for percent in range(100, -1, -5):
            led.value = percent / 100.0
            sleep(0.05)
    led.off()


def main():

    led = PWMLED(LED_GPIO, frequency=100, initial_value=0)
    try:
        demonstrate_duty_cycle(led)
        demonstrate_frequency(led)
        fade_led(led)
        print("PWM demonstration complete.")
    except KeyboardInterrupt:
        print("\nStopped by user.")
    finally:
        led.off()
        led.close()


if __name__ == "__main__":
    main()

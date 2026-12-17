
import serial
import RPi.GPIO as GPIO
from enum import Enum


class State(Enum):
    WAITING = 0
    LED_ON = 1
    LED_OFF = 2
    EXIT = 3


LED_PIN = 18
SERIAL_PORT = "/dev/serial0"
BAUD_RATE = 9600


def main():
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(LED_PIN, GPIO.OUT)
    GPIO.output(LED_PIN, GPIO.LOW)

    connection = None
    state = State.WAITING

    try:
        connection = serial.Serial(
            port=SERIAL_PORT,
            baudrate=BAUD_RATE,
            timeout=1
        )

        print("GPIO UART LED Control Started")
        print("Available commands: ON, OFF, EXIT, QUIT")

        while state != State.EXIT:
            if state == State.WAITING:
                data = connection.readline()
                command = data.decode("utf-8", errors="ignore").strip().upper()

                if not command:
                    continue

                print(f"Received command: {command}")

                if command == "ON":
                    state = State.LED_ON
                elif command == "OFF":
                    state = State.LED_OFF
                elif command in ("EXIT", "QUIT"):
                    state = State.EXIT
                else:
                    print("Invalid command")
                    connection.write(b"Invalid command\r\n")

            elif state == State.LED_ON:
                GPIO.output(LED_PIN, GPIO.HIGH)
                print("LED is ON")
                connection.write(b"LED is ON\r\n")
                state = State.WAITING

            elif state == State.LED_OFF:
                GPIO.output(LED_PIN, GPIO.LOW)
                print("LED is OFF")
                connection.write(b"LED is OFF\r\n")
                state = State.WAITING

        print("Exiting program")

    except KeyboardInterrupt:
        print("Program interrupted")

    except serial.SerialException as error:
        print(f"Serial error: {error}")

    finally:
        GPIO.output(LED_PIN, GPIO.LOW)
        GPIO.cleanup()

        if connection is not None and connection.is_open:
            connection.close()

        print("GPIO and UART cleaned up")


if __name__ == "__main__":
    main()

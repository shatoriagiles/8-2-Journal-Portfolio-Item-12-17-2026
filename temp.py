from gpiozero import LED, Button
from RPLCD.gpio import CharLCD
from RPi import GPIO
from enum import Enum, auto
from threading import Lock
from time import monotonic, sleep

red_led = LED(18)
blue_led = LED(23)
button = Button(24, pull_up=True, bounce_time=0.2)

lcd = CharLCD(
    pin_rs=26,
    pin_e=19,
    pins_data=[13, 6, 5, 11],
    numbering_mode=GPIO.BCM,
    cols=16,
    rows=2
)

DOT_TIME = 0.5
DASH_TIME = 1.5
SYMBOL_GAP = 0.5
LETTER_GAP = 1.5
WORD_GAP = 3.5

messages = ["SOS", "OK"]

morse_code = {
    "S": "...",
    "O": "---",
    "K": "-.-"
}


class State(Enum):
    START_MESSAGE = auto()
    DOT = auto()
    DASH = auto()
    SYMBOL_GAP = auto()
    LETTER_GAP = auto()
    MESSAGE_GAP = auto()


class MorseStateMachine:

    def __init__(self):
        self.current_message = 0
        self.next_message = 0
        self.letter_index = 0
        self.symbol_index = 0
        self.state = State.START_MESSAGE
        self.deadline = monotonic()
        self.lock = Lock()

    def button_pressed(self):
        with self.lock:
            self.next_message = (
                self.next_message + 1
            ) % len(messages)

        print("Message change requested.")

    def update_display(self):
        lcd.clear()
        lcd.write_string("Morse Message:")
        lcd.cursor_pos = (1, 0)
        lcd.write_string(
            messages[self.current_message]
        )

    def leds_off(self):
        red_led.off()
        blue_led.off()

    def set_state(self, state, duration):
        self.state = state
        self.deadline = monotonic() + duration

    def flash_symbol(self):
        message = messages[self.current_message]
        letter = message[self.letter_index]
        symbol = morse_code[letter][self.symbol_index]

        self.leds_off()

        if symbol == ".":
            red_led.on()
            self.set_state(State.DOT, DOT_TIME)

        elif symbol == "-":
            blue_led.on()
            self.set_state(State.DASH, DASH_TIME)

        print(f"Letter: {letter} Symbol: {symbol}")

    def update(self):

        if monotonic() < self.deadline:
            return

        if self.state == State.START_MESSAGE:

            with self.lock:
                self.current_message = self.next_message

            self.letter_index = 0
            self.symbol_index = 0

            self.update_display()
            self.flash_symbol()

        elif self.state in (State.DOT, State.DASH):

            self.leds_off()

            message = messages[self.current_message]
            letter = message[self.letter_index]

            self.symbol_index += 1

            if self.symbol_index < len(morse_code[letter]):
                self.set_state(
                    State.SYMBOL_GAP,
                    SYMBOL_GAP
                )

            else:
                self.symbol_index = 0
                self.letter_index += 1

                if self.letter_index < len(message):
                    self.set_state(
                        State.LETTER_GAP,
                        LETTER_GAP
                    )

                else:
                    self.set_state(
                        State.MESSAGE_GAP,
                        WORD_GAP
                    )

        elif self.state == State.SYMBOL_GAP:
            self.flash_symbol()

        elif self.state == State.LETTER_GAP:
            self.flash_symbol()

        elif self.state == State.MESSAGE_GAP:
            self.set_state(State.START_MESSAGE, 0)


machine = MorseStateMachine()

button.when_pressed = machine.button_pressed

try:
    while True:
        machine.update()
        sleep(0.01)

except KeyboardInterrupt:
    print("Program stopped.")

finally:
    button.when_pressed = None
    machine.leds_off()
    lcd.clear()
    lcd.close()
    button.close()
    red_led.close()
    blue_led.close()
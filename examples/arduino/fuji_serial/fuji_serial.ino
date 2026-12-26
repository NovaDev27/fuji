// fuji_serial.ino — the Arduino side of the conversation with Fuji
//
// Upload this sketch (Arduino IDE: Upload). Then CLOSE the Serial Monitor
// and talk to it from Fuji:
//     let ard = serial.open("COM3", 9600)      // Linux: "/dev/ttyACM0"
//
// One line of text each way, ending in "\n":
//   power on  -> sends "READY"
//   "LED 1"   -> turns the board LED on (pin 13), answers "OK"
//   "LED 0"   -> turns the LED off, answers "OK"
//   "READ"    -> answers "SENSOR 512" (pin A0, 0 to 1023)
//   other     -> answers "ERROR unknown command"
//
// serial.simulated() in Fuji imitates exactly this program.

const int LED_PIN = 13;
const int SENSOR_PIN = A0;

void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
  Serial.println("READY");
}

void loop() {
  if (Serial.available() > 0) {
    String command = Serial.readStringUntil('\n');
    command.trim();

    if (command == "LED 1") {
      digitalWrite(LED_PIN, HIGH);
      Serial.println("OK");
    } else if (command == "LED 0") {
      digitalWrite(LED_PIN, LOW);
      Serial.println("OK");
    } else if (command == "READ") {
      Serial.print("SENSOR ");
      Serial.println(analogRead(SENSOR_PIN));
    } else {
      Serial.println("ERROR unknown command");
    }
  }
}

# Fuji's goals

Fuji is a **first programming language that understands the real world**. The syntax is
small, the error messages explain what to do, and units are part of the number (`2 m/s`,
`500 ms`, `90 deg`). You start with one line of `print` and reach a simulated robot, a
signed message or an exact ledger without changing language.

| Track | Who it is for | What Fuji already does | Where to start |
|---|---|---|---|
| **Robotics** | Anyone who wants to program a robot without owning one yet: students, makers, robotics teachers | A simulated two-wheeled robot with distance sensor, compass, crashes and a target, and an animation in the browser (`fuji.robot`); Raspberry Pi pins (`fuji.pins`) and Arduino over USB (`fuji.serial`), with a simulated mode to practice on a PC | [`tracks/robotics`](../tracks/robotics/README.md) |
| **Engineering** (cars, drones, machines, energy) | Engineering students, technicians, people who work with Arduino/Raspberry Pi | Units written right on the number and checked by the language (with angles and rotation), a PID controller with anti-windup (`fuji.control`), step-by-step physics simulation | [`tracks/engineering`](../tracks/engineering/README.md) |
| **Crypto** (connected systems) | Anyone building a robot, sensor or board that talks by radio or network | Hash (SHA-256) of text and files, signed commands (HMAC), key pair signatures (Ed25519) and signed firmware updates, encrypting and decrypting (AES-256-GCM), passwords stored the right way (PBKDF2), random keys and tokens, Merkle root (`fuji.crypto`) | [`tracks/crypto`](../tracks/crypto/README.md) |
| **Finance** (payments, billing, credit) | Anyone building a system that handles money | Money in exact cents, rates with a period, loan tables, a ledger, and Brazil's CPF, CNPJ, Pix, boleto and bank calendar (`fuji.finance`) | [`tracks/finance`](../tracks/finance/README.md) |

## Why these four

- **Robotics:** almost nobody learns robotics because robots are expensive and break. In
  Fuji you can write the control, watch the robot crash, fix it and watch it arrive, all on
  the computer. And units in the syntax catch the most common mistake before the robot moves.
- **Engineering:** the most expensive mistake in this world is a unit mistake. A NASA probe
  (Mars Climate Orbiter, 1999) was lost because one program sent pound-force seconds and
  the other read newton-seconds. In Fuji, adding meters and seconds stops the program right away, with an
  explanation.
- **Crypto:** connected robots and sensors are easy targets: anyone can listen to the radio
  and anyone can transmit. Fuji brings the right pieces (signature, key pair, encryption,
  hash, password, random secret), built on an audited library and with errors that say what to
  do, plus examples of a robot that refuses a fake command, a repeated command and firmware
  that didn't come from the manufacturer.
- **Finance:** it is the same problem as units. Dollars with euros, a monthly rate with a
  yearly one and a cent that disappears in rounding are mistakes that go unnoticed. In Fuji
  they stop the program and the message explains.

## What Fuji does NOT do (and we say it up front)

**Robotics and engineering**
- The robot in `fuji.robot` is **simulated**, with ideal physics: no slipping, no motor
  inertia and no sensor noise. A control that only works in the clean simulation isn't ready
  for a real robot yet.
- The simulated ultrasound is a single ray (a real one is a cone), and part of the API is the
  **simulation's answer key** (exact position, angle to the target), which a real robot doesn't
  have. The track's README separates the two.
- Fuji runs on a computer (Windows, Mac, Linux, Raspberry Pi), on top of Python. It **doesn't
  run inside a microcontroller** (Arduino, ESP32) or a car's control unit.
- It **isn't real time**: don't use it to control brakes, airbags or anything where a delay
  hurts someone.
- It is good for: learning control, **simulating** before building, testing a robot's logic,
  processing sensor data, and driving a prototype: Raspberry Pi pins (`fuji.pins`: LED, button,
  PWM, servo, motor through a driver) and Arduino over serial (`fuji.serial`).
- The real hardware modules were tested **only without a board**: on Fuji's simulated board,
  with gpiozero's mock board (the library that drives the real pins) and with pyserial's
  loopback. **They haven't been tested on a real Raspberry Pi or Arduino yet.** Until someone
  does, treat it as a prototype: start with an LED, not with a motor.
- **Temperature** has an offset (0 °C isn't "zero heat"), and Fuji handles that: a difference
  comes out in K, and adding two temperatures or multiplying °C is an error with an explanation.

**Finance**
- It is the calculations, the formats and the records. Fuji **doesn't talk to a bank**, doesn't
  send Pix, doesn't register a boleto and doesn't calculate taxes.
- Nobody from outside has audited it. The full list is in the
  [track](../tracks/finance/README.md#what-it-doesnt-do).

**Crypto**
- Encryption (AES-256-GCM) and key pairs (Ed25519) come from the audited `cryptography`
  library, never from a homemade cipher. Encryption is only for text and doesn't stop a recorded
  message from being sent again (that takes a counter, as in the signed command example).
- Fuji has no key vault: keeping the key (and the pair's `private` key) safe is up to whoever
  builds the system.
- It doesn't agree on a key over the network: both ends need to receive the `encrypt` key
  beforehand. Agreeing on a key over a channel someone is listening to (what HTTPS does) isn't
  here.
- MD5 and SHA-1 aren't offered on purpose (they are broken), and every secret comes from the
  operating system's secure generator. Both points are checked by tests
  (`tests/test_crypto.py`).

## The road ahead (next steps of each track)

| Track | Already there | Next | Later |
|---|---|---|---|
| Robotics | Simulated 2D robot, sensors, "go to the target" and "follow the wall" missions, animation; Raspberry Pi pins and Arduino over serial, with a simulated mode (tested without a board) | First test on a real board (Raspberry Pi and Arduino); optional sensor noise and slipping, an encoder per wheel, more missions (maze, parking) | The same control running on the simulated and the real robot; common sensors ready to use (ultrasound, encoder) |
| Engineering | Units in the syntax (with angle, temperature, pressure, voltage and electric current), checked before running, PID, cruise control example | Reading real sensor data (data logger CSV) already with units | Spring constant and torque with names of their own |
| Crypto | Hash, HMAC, PBKDF2, keys and tokens, Merkle, signed command with replay protection, AES-256-GCM encryption, key pairs (Ed25519) and signed firmware updates | Storing the last counter and the installed version in a file (surviving a restart) | Key vault; agreeing on a key over the network (X25519) |
| Finance | Exact money, rates, loan tables, ledger, Brazilian documents, Pix and boleto | An outside review | Calendars and documents of other countries |

Each new step comes with tests and runs in CI, like the rest of the language.

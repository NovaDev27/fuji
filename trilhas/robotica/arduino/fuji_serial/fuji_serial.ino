// fuji_serial.ino — o lado do Arduino da conversa com a Fuji
//
// Grave este sketch no Arduino (IDE do Arduino: Carregar). Depois FECHE o
// Monitor Serial da IDE e rode na Fuji:
//     fuji trilhas/robotica/exemplos/arduino-serial.fj
//
// Protocolo: uma linha de texto em cada sentido, terminando em "\n".
//   ao ligar  -> manda "PRONTO"
//   "LED 1"   -> acende o LED da placa (pino 13), responde "OK"
//   "LED 0"   -> apaga o LED, responde "OK"
//   "LER"     -> responde "SENSOR 512" (leitura do pino A0, de 0 a 1023)
//   outra     -> responde "ERRO comando desconhecido"
//
// O serial.simulado() da Fuji finge exatamente este programa.
// Ligação do sensor (opcional): potenciômetro ou LDR com resistor no A0.
// Sem nada no A0 a leitura fica "flutuando" (número aleatório): é normal.

const int PINO_LED = 13;
const int PINO_SENSOR = A0;

void setup() {
  pinMode(PINO_LED, OUTPUT);
  Serial.begin(9600);            // a mesma velocidade do serial.abrir(..., 9600)
  Serial.println("PRONTO");
}

void loop() {
  if (Serial.available() > 0) {
    String comando = Serial.readStringUntil('\n');
    comando.trim();              // tira o "\r" e espaços das pontas

    if (comando == "LED 1") {
      digitalWrite(PINO_LED, HIGH);
      Serial.println("OK");
    } else if (comando == "LED 0") {
      digitalWrite(PINO_LED, LOW);
      Serial.println("OK");
    } else if (comando == "LER") {
      Serial.print("SENSOR ");
      Serial.println(analogRead(PINO_SENSOR));
    } else {
      Serial.println("ERRO comando desconhecido");
    }
  }
}

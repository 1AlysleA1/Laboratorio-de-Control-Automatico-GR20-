// =====================================================================
//  PRUEBA DEL EJE X - NEMA 17 + A4988 en CNC Shield V3 (Arduino UNO R3)
//  Pines: STEP X = D2 | DIR X = D5 | ENABLE = D8 (activo en LOW)
//  Velocidad: 800 micropasos/s | 1/16 micropaso = 3200 micropasos/vuelta
//
//  Comandos por Monitor Serie (115200 baudios):
//    a : avanza 1 vuelta (8 mm)
//    s : retrocede 1 vuelta (8 mm)
//    o : apaga bobinas (libera el motor)
//    e : enciende bobinas
// =====================================================================

const uint8_t STEP_X = 2;    // Pulsos de paso al driver del eje X
const uint8_t DIR_X  = 5;    // Sentido de giro del motor X
const uint8_t ENABLE = 8;    // Habilita el driver (LOW = habilitado)

const long VUELTA_MICROPASOS = 3200;   // 200 pasos * 16 micropasos
const unsigned int PPS = 800;          // Micropasos por segundo
const unsigned long SEMIPERIODO_US = 500000UL / PPS;

void encender() {
  digitalWrite(ENABLE, LOW);
}

void apagar() {
  digitalWrite(ENABLE, HIGH);
}

void moverEjeX(long pasos) {
  digitalWrite(DIR_X, pasos >= 0 ? HIGH : LOW);
  encender();
  delayMicroseconds(10);   // Tiempo para que el driver lea DIR

  long total = labs(pasos);
  for (long i = 0; i < total; i++) {
    digitalWrite(STEP_X, HIGH);
    delayMicroseconds(SEMIPERIODO_US);
    digitalWrite(STEP_X, LOW);
    delayMicroseconds(SEMIPERIODO_US);
  }
}

void setup() {
  pinMode(STEP_X, OUTPUT);
  pinMode(DIR_X, OUTPUT);
  pinMode(ENABLE, OUTPUT);
  apagar();

  Serial.begin(115200);
  Serial.println(F("PRUEBA EJE X LISTA. Comandos: a, s, o, e"));
}

void loop() {
  if (!Serial.available()) return;

  char c = Serial.read();

  switch (c) {
    case 'a':
      moverEjeX(VUELTA_MICROPASOS);
      Serial.println(F("X: +1 vuelta (8 mm)"));
      break;

    case 's':
      moverEjeX(-VUELTA_MICROPASOS);
      Serial.println(F("X: -1 vuelta (8 mm)"));
      break;

    case 'o':
      apagar();
      Serial.println(F("Bobinas apagadas"));
      break;

    case 'e':
      encender();
      Serial.println(F("Bobinas encendidas"));
      break;
  }
}

// =====================================================================
//  PRUEBA DE MOTORES 28BYJ-48 + ULN2003  (Arduino UNO R3)
//  Mismo cableado que el plano de armado:
//    ULN2003 X: IN1..IN4 -> D4..D7      ULN2003 Y: IN1..IN4 -> D8..D11
//    Final de carrera X -> D2 y GND     Final de carrera Y -> D3 y GND
//    Fuente 5 V a los ULN2003, GND comun con el Arduino.
//
//  Al encender: el motor X gira 1/4 de vuelta adelante y vuelve (prueba rapida).
//  Despues, abrir el Monitor Serie a 115200 baudios y mandar una letra:
//    a / s : eje X adelante / atras 1 vuelta (8 mm de mesa)
//    d / f : eje Y adelante / atras 1 vuelta
//    m     : eje X avanza 10 mm (5120 medios pasos) -> medir con regla
//    + / - : mas o menos velocidad
//    c     : estado de los finales de carrera
//    o     : apagar bobinas
// =====================================================================

const uint8_t PIN_X[4] = {4, 5, 6, 7};
const uint8_t PIN_Y[4] = {8, 9, 10, 11};
const uint8_t FC_X = 2, FC_Y = 3;

const long VUELTA = 4096;          // medios pasos por vuelta del eje de salida
const long MM     = 512;           // medios pasos por mm de mesa (husillo de 8 mm)
unsigned int pps  = 600;           // velocidad en medios pasos por segundo (seguro para arrancar)

// Secuencia de medio paso (IN1, IN2, IN3, IN4)
const uint8_t SEQ[8][4] = {
  {1,0,0,0},{1,1,0,0},{0,1,0,0},{0,1,1,0},
  {0,0,1,0},{0,0,1,1},{0,0,0,1},{1,0,0,1}
};
uint8_t fase[2] = {0, 0};

void escribir(const uint8_t* pin, uint8_t f) {
  for (uint8_t i = 0; i < 4; i++) digitalWrite(pin[i], SEQ[f][i]);
}

void apagar() {
  for (uint8_t i = 0; i < 4; i++) { digitalWrite(PIN_X[i], LOW); digitalWrite(PIN_Y[i], LOW); }
}

// Mueve un eje n medios pasos (n negativo = hacia atras)
void mover(uint8_t eje, long n) {
  const uint8_t* pin = (eje == 0) ? PIN_X : PIN_Y;
  int dir = (n >= 0) ? 1 : -1;
  unsigned long espera = 1000000UL / pps;
  unsigned long t0 = millis();
  for (long i = 0; i < labs(n); i++) {
    fase[eje] = (fase[eje] + (dir > 0 ? 1 : 7)) & 7;
    escribir(pin, fase[eje]);
    delayMicroseconds(espera);
  }
  delay(50);
  apagar();                          // bobinas apagadas en reposo: el motor no se calienta
  Serial.print(eje == 0 ? F("X ") : F("Y "));
  Serial.print(n); Serial.print(F(" medios pasos ("));
  Serial.print(n / (float)MM, 2); Serial.print(F(" mm) en "));
  Serial.print((millis() - t0) / 1000.0, 2); Serial.println(F(" s"));
}

void setup() {
  for (uint8_t i = 0; i < 4; i++) { pinMode(PIN_X[i], OUTPUT); pinMode(PIN_Y[i], OUTPUT); }
  pinMode(FC_X, INPUT_PULLUP); pinMode(FC_Y, INPUT_PULLUP);
  apagar();
  Serial.begin(115200);
  Serial.println(F("Prueba de motores 28BYJ-48"));
  Serial.println(F("a/s = X adelante/atras   d/f = Y adelante/atras   m = X 10 mm"));
  Serial.println(F("+/- = velocidad   c = finales de carrera   o = apagar"));
  delay(1000);
  mover(0, VUELTA / 4);              // prueba automatica al encender
  mover(0, -VUELTA / 4);
}

void loop() {
  if (!Serial.available()) return;
  char c = Serial.read();
  switch (c) {
    case 'a': mover(0,  VUELTA); break;
    case 's': mover(0, -VUELTA); break;
    case 'd': mover(1,  VUELTA); break;
    case 'f': mover(1, -VUELTA); break;
    case 'm': mover(0, 10 * MM); break;
    case '+': pps = min(pps + 100, 1200); Serial.print(F("Velocidad: ")); Serial.print(pps); Serial.println(F(" medios pasos/s")); break;
    case '-': pps = max(pps - 100, 200);  Serial.print(F("Velocidad: ")); Serial.print(pps); Serial.println(F(" medios pasos/s")); break;
    case 'c':
      Serial.print(F("Final X: ")); Serial.print(digitalRead(FC_X) == LOW ? F("APRETADO") : F("libre"));
      Serial.print(F("   Final Y: ")); Serial.println(digitalRead(FC_Y) == LOW ? F("APRETADO") : F("libre"));
      break;
    case 'o': apagar(); Serial.println(F("Bobinas apagadas")); break;
  }
}

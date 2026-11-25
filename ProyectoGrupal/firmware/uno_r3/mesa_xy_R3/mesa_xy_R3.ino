// =====================================================================
//  MESA X-Y  -  Arduino UNO R3  (2 x 28BYJ-48 + ULN2003, husillo T8)
//  El Arduino SOLO mueve los motores. La laptop hace la vision y el
//  control (Kp, saturacion) y le manda ordenes por USB a 115200 baudios.
//
//  Ordenes (una por linea):
//    H            -> homing de los dos ejes (busca los finales de carrera)
//    M dx dy      -> mover relativo, en medios pasos (1 medio paso = 1.953 um)
//    A x y        -> mover a posicion absoluta, en medios pasos
//    P            -> pedir posicion
//    V pps        -> velocidad maxima en medios pasos/s (200..1200)
//    S            -> parar y apagar bobinas
//  Respuestas:  OK ..., POS x y homed, ERR ...
//  Sin librerias externas.
// =====================================================================

// ---------------- Cableado ----------------
// ULN2003 eje X: IN1..IN4 -> D4..D7      ULN2003 eje Y: IN1..IN4 -> D8..D11
// Final de carrera X -> D2 y GND (contacto NA)   Final de carrera Y -> D3 y GND
// Fuente de 5 V externa a los "+" de los ULN2003; GND comun con el Arduino.
const uint8_t PIN_X[4] = {4, 5, 6, 7};
const uint8_t PIN_Y[4] = {8, 9, 10, 11};
const uint8_t FC_X = 2, FC_Y = 3;

// Si un eje se mueve al reves, cambiar su signo a -1
const int8_t SIGNO_X = 1, SIGNO_Y = 1;

// ---------------- Parametros ----------------
const long  PASOS_MM   = 512;      // 4096 medios pasos / 8 mm
const long  LIM_MAX    = 47104;    // limite por software: 92 mm desde el final de carrera
const long  HOME_OFF   = 512;      // tras el homing se aleja 1 mm del interruptor
unsigned int VMAX      = 1000;     // medios pasos/s (~1.95 mm/s)
const unsigned int VMIN  = 400;    // arranque sin perder pasos
const unsigned int RAMPA = 150;    // pasos para acelerar/frenar
const unsigned int VHOME = 500, VHOME_LENTO = 150;
const unsigned long APAGAR_MS = 300; // bobinas se apagan tras 300 ms quieto

// Secuencia de medio paso para el 28BYJ-48 (IN1..IN4)
const uint8_t SEQ[8][4] = {
  {1,0,0,0},{1,1,0,0},{0,1,0,0},{0,1,1,0},
  {0,0,1,0},{0,0,1,1},{0,0,0,1},{1,0,0,1}
};

enum Home { H_NO, H_BUSCA, H_RETRO, H_LENTO, H_SALE, H_LISTO, H_ERR };

struct Eje {
  const uint8_t* pin; uint8_t fc; int8_t signo; char nombre;
  long pos, objetivo, inicio;
  uint8_t fase;
  unsigned long t_ult, t_quieto;
  bool energizado, homed;
  Home home;
  long home_cuenta;
};

Eje ex = {PIN_X, FC_X, SIGNO_X, 'X', 0,0,0, 0, 0,0, false,false, H_NO, 0};
Eje ey = {PIN_Y, FC_Y, SIGNO_Y, 'Y', 0,0,0, 0, 0,0, false,false, H_NO, 0};

bool fc_activo(Eje& e) { return digitalRead(e.fc) == LOW; }

void bobinas(Eje& e, bool on) {
  for (uint8_t i = 0; i < 4; i++)
    digitalWrite(e.pin[i], on ? SEQ[e.fase][i] : LOW);
  e.energizado = on;
}

void un_paso(Eje& e, int dir) {           // dir = +1 / -1 en coordenadas de mesa
  int d = dir * e.signo;
  e.fase = (e.fase + (d > 0 ? 1 : 7)) & 7;
  bobinas(e, true);
  e.pos += dir;
}

unsigned int velocidad(Eje& e) {          // perfil trapezoidal por cuenta de pasos
  long hechos = labs(e.pos - e.inicio);
  long faltan = labs(e.objetivo - e.pos);
  long m = min(hechos, faltan);
  if (m >= (long)RAMPA) return VMAX;
  return VMIN + (unsigned long)(VMAX - VMIN) * m / RAMPA;
}

bool ocupado(Eje& e) {
  return e.pos != e.objetivo || (e.home != H_NO && e.home != H_LISTO && e.home != H_ERR);
}

void fijar_objetivo(Eje& e, long obj) {
  e.inicio = e.pos;
  e.objetivo = obj;
}

// ---- Avanza un eje si ya toca dar el siguiente paso (no bloqueante)
void actualizar(Eje& e) {
  unsigned long ahora = micros();

  // ----- maquina de homing -----
  if (e.home == H_BUSCA || e.home == H_LENTO) {
    unsigned int v = (e.home == H_BUSCA) ? VHOME : VHOME_LENTO;
    if (fc_activo(e)) {
      if (e.home == H_BUSCA) { e.home = H_RETRO; e.pos = 0; fijar_objetivo(e, 2 * PASOS_MM); }
      else { e.pos = 0; e.home = H_SALE; fijar_objetivo(e, HOME_OFF); }
      return;
    }
    if (ahora - e.t_ult >= 1000000UL / v) {
      e.t_ult = ahora; un_paso(e, -1);
      if (++e.home_cuenta > 130L * PASOS_MM) { e.home = H_ERR; bobinas(e, false); }
    }
    return;
  }

  // ----- movimiento normal / retroceso / salida del homing -----
  if (e.pos != e.objetivo) {
    int dir = (e.objetivo > e.pos) ? 1 : -1;
    if (dir < 0 && fc_activo(e) && e.home != H_RETRO) {     // choque con el final de carrera
      e.objetivo = e.pos;
      Serial.print(F("ERR FC ")); Serial.println(e.nombre);
      return;
    }
    if (ahora - e.t_ult >= 1000000UL / velocidad(e)) {
      e.t_ult = ahora; un_paso(e, dir);
      e.t_quieto = millis();
    }
    return;
  }

  // llego al objetivo
  if (e.home == H_RETRO) { e.home = H_LENTO; e.home_cuenta = 0; return; }
  if (e.home == H_SALE)  { e.home = H_LISTO; e.homed = true; return; }

  if (e.energizado && millis() - e.t_quieto > APAGAR_MS) bobinas(e, false);
}

// ---------------- Ordenes por serie ----------------
char linea[40]; uint8_t nlin = 0;
bool esperando_ok = false;   // responder OK cuando terminen los dos ejes
char tipo_ok = ' ';

long limitar(long v) { return constrain(v, 0L, LIM_MAX); }

void procesar(char* s) {
  char c = toupper(s[0]);
  long a = 0, b = 0;
  if (c == 'M' || c == 'A') {
    if (sscanf(s + 1, "%ld %ld", &a, &b) != 2) { Serial.println(F("ERR formato")); return; }
    if (!ex.homed || !ey.homed) { Serial.println(F("ERR sin homing")); return; }
    long ox = (c == 'M') ? ex.objetivo + a : a;
    long oy = (c == 'M') ? ey.objetivo + b : b;
    if (ox != limitar(ox) || oy != limitar(oy)) Serial.println(F("WARN limite"));
    fijar_objetivo(ex, limitar(ox)); fijar_objetivo(ey, limitar(oy));
    esperando_ok = true; tipo_ok = 'M';
  } else if (c == 'H') {
    ex.homed = ey.homed = false;
    ex.home = ey.home = H_BUSCA; ex.home_cuenta = ey.home_cuenta = 0;
    esperando_ok = true; tipo_ok = 'H';
  } else if (c == 'P') {
    Serial.print(F("POS ")); Serial.print(ex.pos); Serial.print(' ');
    Serial.print(ey.pos); Serial.print(' '); Serial.println(ex.homed && ey.homed ? 1 : 0);
  } else if (c == 'V') {
    if (sscanf(s + 1, "%ld", &a) == 1) VMAX = constrain(a, 200, 1200);
    Serial.print(F("OK V ")); Serial.println(VMAX);
  } else if (c == 'S') {
    ex.objetivo = ex.pos; ey.objetivo = ey.pos;
    if (ex.home != H_LISTO) ex.home = H_NO;
    if (ey.home != H_LISTO) ey.home = H_NO;
    bobinas(ex, false); bobinas(ey, false);
    esperando_ok = false; Serial.println(F("OK S"));
  } else if (c == '?') {
    Serial.println(F("H | M dx dy | A x y | P | V pps | S"));
  } else if (c) {
    Serial.println(F("ERR orden"));
  }
}

void leer_serie() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') {
      if (nlin) { linea[nlin] = 0; procesar(linea); nlin = 0; }
    } else if (nlin < sizeof(linea) - 1) linea[nlin++] = ch;
  }
}

void setup() {
  for (uint8_t i = 0; i < 4; i++) { pinMode(PIN_X[i], OUTPUT); pinMode(PIN_Y[i], OUTPUT); }
  pinMode(FC_X, INPUT_PULLUP); pinMode(FC_Y, INPUT_PULLUP);
  bobinas(ex, false); bobinas(ey, false);
  Serial.begin(115200);
  Serial.println(F("LISTO mesa_xy R3"));
}

void loop() {
  leer_serie();
  actualizar(ex);
  actualizar(ey);

  if (esperando_ok && !ocupado(ex) && !ocupado(ey)) {
    esperando_ok = false;
    if (tipo_ok == 'H') {
      if (ex.home == H_ERR || ey.home == H_ERR) Serial.println(F("ERR H no encontro final de carrera"));
      else Serial.println(F("OK H"));
    } else {
      Serial.print(F("OK ")); Serial.print(ex.pos); Serial.print(' '); Serial.println(ey.pos);
    }
  }
}

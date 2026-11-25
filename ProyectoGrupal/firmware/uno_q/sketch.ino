// =====================================================================
//  MESA X-Y  -  Arduino UNO Q, lado MCU (STM32)   -> carpeta sketch/ de App Lab
//  2 x 28BYJ-48 + ULN2003, husillo T8. Este sketch SOLO mueve los motores;
//  la vision y el control (Kp, saturacion) corren en Linux (python/main.py)
//  y llaman a estas funciones por el Bridge:
//     home()            -> inicia el homing
//     mover(dx, dy)     -> movimiento relativo en medios pasos (1 = 1.953 um)
//     absoluto(x, y)    -> movimiento absoluto en medios pasos
//     estado()          -> "x,y,ocupado,homed,error"
//     parar()           -> detiene y apaga bobinas
//     velocidad(pps)    -> velocidad maxima en medios pasos/s
//  Sin librerias externas (solo Arduino_RouterBridge, incluida en App Lab).
// =====================================================================
#include <Arduino_RouterBridge.h>

long absl(long v) { return v < 0 ? -v : v; }
String ultimo_error = "";

// ---------------- Cableado ----------------
// ULN2003 eje X: IN1..IN4 -> D4..D7      ULN2003 eje Y: IN1..IN4 -> D8..D11
// Final de carrera X -> D2 y GND (contacto NA)   Final de carrera Y -> D3 y GND
// Fuente de 5 V externa a los "+" de los ULN2003; GND comun con el UNO Q.
// Los pines del UNO Q son de 3.3 V: el ULN2003 los acepta (corriente de fase ~100 mA).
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
  long hechos = absl(e.pos - e.inicio);
  long faltan = absl(e.objetivo - e.pos);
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
      ultimo_error = String("FC ") + e.nombre;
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

// ---------------- Funciones para Linux (Bridge) ----------------
long limitar(long v) { return constrain(v, 0L, LIM_MAX); }

bool cmd_home() {
  ex.homed = ey.homed = false;
  ex.home = ey.home = H_BUSCA; ex.home_cuenta = ey.home_cuenta = 0;
  ultimo_error = "";
  return true;
}

bool cmd_mover(int dx, int dy) {
  if (!ex.homed || !ey.homed) { ultimo_error = "sin homing"; return false; }
  long ox = ex.objetivo + dx, oy = ey.objetivo + dy;
  if (ox != limitar(ox) || oy != limitar(oy)) ultimo_error = "limite";
  fijar_objetivo(ex, limitar(ox)); fijar_objetivo(ey, limitar(oy));
  return true;
}

bool cmd_absoluto(int x, int y) {
  if (!ex.homed || !ey.homed) { ultimo_error = "sin homing"; return false; }
  fijar_objetivo(ex, limitar(x)); fijar_objetivo(ey, limitar(y));
  return true;
}

String cmd_estado() {
  if (ex.home == H_ERR || ey.home == H_ERR) ultimo_error = "homing: no encontro final de carrera";
  String s = String(ex.pos) + "," + String(ey.pos) + ",";
  s += (ocupado(ex) || ocupado(ey)) ? "1," : "0,";
  s += (ex.homed && ey.homed) ? "1," : "0,";
  s += ultimo_error;
  return s;
}

bool cmd_parar() {
  ex.objetivo = ex.pos; ey.objetivo = ey.pos;
  if (ex.home != H_LISTO) ex.home = H_NO;
  if (ey.home != H_LISTO) ey.home = H_NO;
  bobinas(ex, false); bobinas(ey, false);
  return true;
}

int cmd_velocidad(int pps) {
  VMAX = constrain(pps, 200, 1200);
  return VMAX;
}

void setup() {
  for (uint8_t i = 0; i < 4; i++) { pinMode(PIN_X[i], OUTPUT); pinMode(PIN_Y[i], OUTPUT); }
  pinMode(FC_X, INPUT_PULLUP); pinMode(FC_Y, INPUT_PULLUP);
  bobinas(ex, false); bobinas(ey, false);

  Bridge.begin();
  // provide_safe: se ejecutan entre pasadas de loop(), seguras para digitalWrite
  Bridge.provide_safe("home", cmd_home);
  Bridge.provide_safe("mover", cmd_mover);
  Bridge.provide_safe("absoluto", cmd_absoluto);
  Bridge.provide_safe("estado", cmd_estado);
  Bridge.provide_safe("parar", cmd_parar);
  Bridge.provide_safe("velocidad", cmd_velocidad);
}

void loop() {          // corto y sin delay(): solo da pasos cuando toca
  actualizar(ex);
  actualizar(ey);
}

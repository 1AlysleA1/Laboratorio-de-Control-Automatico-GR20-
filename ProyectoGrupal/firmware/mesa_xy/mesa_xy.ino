// =====================================================================
//  MESA X-Y PARA MICROSCOPIA  -  Grupo 20, EL5409
//  Arduino UNO R3 + CNC Shield V3 + 2 x A4988 (1/16) + 2 x NEMA 17 + husillo T8
//  1 vuelta = 3200 micropasos = 8 mm  ->  400 micropasos/mm (2.5 um)
//  Serie USB a 115200 baudios.  Sin librerias externas.
//
//  v2: parte de la v1 validada por el equipo (mesa_xy_v1_equipo/MotoresNema17-CNC.ino:
//  barrido "col,fila" -> LISTO, teclas manuales, paro de emergencia, 800 pps) y le agrega
//  movimiento no bloqueante con rampa, homing opcional y el protocolo del lazo PD
//  (M/A/P/H/Z) que usa software/laptop_r3/escanear_R3.py. Es compatible con
//  software/supervision_canon/control_microscopio_canon.py sin cambios.
//
//  1) ORDENES DE LINEA (terminar con Enter / '\n'):
//     M dx dy   mover relativo en micropasos          -> OK x y
//     A x y     mover a posicion absoluta (micropasos) -> OK x y
//     P         posicion                               -> POS x y referenciado
//     H         homing con finales de carrera          -> OK H
//     Z         fijar la posicion actual como (0,0)    -> OK Z
//     V pps     velocidad maxima (200..3200 micropasos/s) -> OK V pps
//     S         parar                                  -> OK S
//     E 0|1     deshabilitar / habilitar drivers       -> OK E n
//     col,fila  ir al nodo de la cuadricula (ej. 4,4)  -> LISTO
//  2) TECLAS MANUALES (una letra, Monitor Serie "sin ajuste de linea"):
//     a/s  X +-1 vuelta   d/f  Y +-1 vuelta   m  X +10 mm
//     z  cero aqui   p  posicion   o  apagar bobinas   + / -  velocidad
//  3) PARO DE EMERGENCIA:  'x' en cualquier momento, o barra espaciadora fuera de una orden.
// =====================================================================

// SECCION 1: PINES DEL CNC SHIELD V3 (fijos por la placa)
const uint8_t STEP_X = 2, STEP_Y = 3, DIR_X = 5, DIR_Y = 6, PIN_EN = 8;
const uint8_t FC_X = 9, FC_Y = 10;        // conectores X- e Y- del shield (a GND al presionar)

// SECCION 2: AJUSTES DEL MONTAJE
const bool    HAY_FINALES = false;        // poner true cuando esten instalados los finales (#20)
const int8_t  SIGNO_X = 1, SIGNO_Y = 1;   // -1 si el eje se mueve al reves
const bool    APAGAR_EN_REPOSO = true;    // libera bobinas al terminar (menos calor y vibracion en la foto, como la v1)

// SECCION 3: PARAMETROS MECANICOS Y DE VELOCIDAD
const long  MM         = 400;             // micropasos por mm
const long  VUELTA     = 3200;
const float AREA_X_MM  = 17.0, AREA_Y_MM = 10.0;   // recorrido util validado
const long  LIM_X      = (long)(AREA_X_MM * MM), LIM_Y = (long)(AREA_Y_MM * MM);
unsigned int VMAX      = 800;             // micropasos/s validados (2 mm/s); subir con V o '+'
const unsigned int VMIN  = 200;
const unsigned int RAMPA = 400;           // micropasos para acelerar y frenar (1 mm)
const unsigned int VHOME = 800, VHOME_LENTO = 200;

// SECCION 4: CUADRICULA DE BARRIDO ("col,fila")
const int COLS = 10, FILAS = 10;
const float PASO_X_MM = AREA_X_MM / (COLS - 1), PASO_Y_MM = AREA_Y_MM / (FILAS - 1);

// SECCION 5: ESTADO DE CADA EJE
enum Home { H_NO, H_BUSCA, H_RETRO, H_LENTO, H_SALE, H_LISTO, H_ERR };
struct Eje {
  uint8_t pin_step, pin_dir, fc; int8_t signo; long lim; char nombre;
  long pos, objetivo, inicio;
  int8_t dir_actual;
  unsigned long t_ult;
  Home home; long home_cuenta;
};
Eje ex = {STEP_X, DIR_X, FC_X, SIGNO_X, LIM_X, 'X', 0, 0, 0, 0, 0, H_NO, 0};
Eje ey = {STEP_Y, DIR_Y, FC_Y, SIGNO_Y, LIM_Y, 'Y', 0, 0, 0, 0, 0, H_NO, 0};
bool referenciado = false;                // true tras H o Z
char espera = 0;                          // respuesta pendiente: 'M', 'H', 'G' (LISTO), 'm' (manual)

// SECCION 6: DRIVERS Y PULSOS
void habilitar(bool on) { digitalWrite(PIN_EN, on ? LOW : HIGH); }
bool fc_activo(Eje& e) { return HAY_FINALES && digitalRead(e.fc) == LOW; }

void un_paso(Eje& e, int dir) {
  if (dir != e.dir_actual) {
    digitalWrite(e.pin_dir, (dir * e.signo > 0) ? HIGH : LOW);
    e.dir_actual = dir;
    delayMicroseconds(5);
  }
  digitalWrite(e.pin_step, HIGH); delayMicroseconds(2); digitalWrite(e.pin_step, LOW);
  e.pos += dir;
}

unsigned int velocidad(Eje& e) {          // perfil trapezoidal
  long m = min(labs(e.pos - e.inicio), labs(e.objetivo - e.pos));
  if (m >= (long)RAMPA || VMAX <= VMIN) return VMAX;
  return VMIN + (unsigned long)(VMAX - VMIN) * m / RAMPA;
}

bool ocupado(Eje& e) {
  return e.pos != e.objetivo || (e.home != H_NO && e.home != H_LISTO && e.home != H_ERR);
}

void fijar(Eje& e, long obj, bool limitar) {
  if (limitar) {
    long c = constrain(obj, 0L, e.lim);
    if (c != obj) { Serial.print(F("WARN limite ")); Serial.println(e.nombre); }
    obj = c;
  }
  e.inicio = e.pos; e.objetivo = obj;
}

// SECCION 7: MOVIMIENTO NO BLOQUEANTE (un paso por llamada como maximo)
void actualizar(Eje& e) {
  unsigned long ahora = micros();
  if (e.home == H_BUSCA || e.home == H_LENTO) {
    if (fc_activo(e)) {
      e.pos = 0;
      if (e.home == H_BUSCA) { e.home = H_RETRO; fijar(e, 2 * MM, false); }
      else { e.home = H_SALE; fijar(e, MM / 2, false); }
      return;
    }
    unsigned int v = (e.home == H_BUSCA) ? VHOME : VHOME_LENTO;
    if (ahora - e.t_ult >= 1000000UL / v) {
      e.t_ult = ahora; un_paso(e, -1);
      if (++e.home_cuenta > e.lim + 10 * MM) e.home = H_ERR;   // no encontro el final
    }
    return;
  }
  if (e.pos != e.objetivo) {
    int dir = (e.objetivo > e.pos) ? 1 : -1;
    if (dir < 0 && fc_activo(e) && e.home != H_RETRO) {
      e.objetivo = e.pos; Serial.print(F("ERR FC ")); Serial.println(e.nombre); return;
    }
    if (ahora - e.t_ult >= 1000000UL / velocidad(e)) { e.t_ult = ahora; un_paso(e, dir); }
    return;
  }
  if (e.home == H_RETRO) { e.home = H_LENTO; e.home_cuenta = 0; }
  else if (e.home == H_SALE) { e.home = H_LISTO; e.pos = 0; e.objetivo = 0; }
}

void paro_emergencia() {
  ex.objetivo = ex.pos; ey.objetivo = ey.pos;
  ex.home = ey.home = H_NO;
  habilitar(false); espera = 0;
  Serial.println(F("PARO_EMERGENCIA"));
}

void imprimir_pos() {
  Serial.print(F("Pos -> X: ")); Serial.print(ex.pos / (float)MM, 2);
  Serial.print(F(" mm | Y: ")); Serial.print(ey.pos / (float)MM, 2); Serial.println(F(" mm"));
}

// SECCION 8: ORDENES DE LINEA
void orden_linea(char* s) {
  long a = 0, b = 0;
  if (isDigit(s[0])) {                                    // "col,fila"
    if (sscanf(s, "%ld,%ld", &a, &b) != 2) { Serial.println(F("ERR formato col,fila")); return; }
    habilitar(true);
    fijar(ex, lround(a * PASO_X_MM * MM), true); fijar(ey, lround(b * PASO_Y_MM * MM), true);
    espera = 'G'; return;
  }
  char c = toupper(s[0]);
  if (c == 'M' || c == 'A') {
    if (sscanf(s + 1, "%ld %ld", &a, &b) != 2) { Serial.println(F("ERR formato")); return; }
    if (!referenciado) { Serial.println(F("ERR sin referencia (use H o Z)")); return; }
    habilitar(true);
    fijar(ex, c == 'M' ? ex.objetivo + a : a, true); fijar(ey, c == 'M' ? ey.objetivo + b : b, true);
    espera = 'M';
  } else if (c == 'H') {
    if (!HAY_FINALES) { Serial.println(F("ERR sin finales de carrera (use Z)")); return; }
    habilitar(true); referenciado = false;
    ex.home = ey.home = H_BUSCA; ex.home_cuenta = ey.home_cuenta = 0;
    espera = 'H';
  } else if (c == 'Z') {
    ex.pos = ex.objetivo = ey.pos = ey.objetivo = 0; referenciado = true;
    Serial.println(F("OK Z"));
  } else if (c == 'P') {
    Serial.print(F("POS ")); Serial.print(ex.pos); Serial.print(' ');
    Serial.print(ey.pos); Serial.print(' '); Serial.println(referenciado ? 1 : 0);
  } else if (c == 'V') {
    if (sscanf(s + 1, "%ld", &a) == 1) VMAX = constrain(a, 200, 3200);
    Serial.print(F("OK V ")); Serial.println(VMAX);
  } else if (c == 'S') {
    ex.objetivo = ex.pos; ey.objetivo = ey.pos; ex.home = ey.home = H_NO; espera = 0;
    Serial.println(F("OK S"));
  } else if (c == 'E') {
    a = 1; sscanf(s + 1, "%ld", &a); habilitar(a != 0);
    if (a == 0) referenciado = false;
    Serial.print(F("OK E ")); Serial.println(a ? 1 : 0);
  } else if (c == '?') {
    Serial.println(F("Lineas: M dx dy | A x y | P | H | Z | V pps | S | E 0/1 | col,fila"));
    Serial.println(F("Teclas: a s d f m z p o + -   Paro: x o espacio"));
  } else {
    Serial.println(F("ERR orden"));
  }
}

// SECCION 9: TECLAS MANUALES (una letra)
bool tecla(char c) {
  long d = 0; Eje* e = 0;
  switch (c) {
    case 'a': e = &ex; d = VUELTA; break;
    case 's': e = &ex; d = -VUELTA; break;
    case 'd': e = &ey; d = VUELTA; break;
    case 'f': e = &ey; d = -VUELTA; break;
    case 'm': e = &ex; d = 10 * MM; break;
    case 'z': ex.pos = ex.objetivo = ey.pos = ey.objetivo = 0; referenciado = true; Serial.println(F("CERO_FIJADO")); return true;
    case 'p': imprimir_pos(); return true;
    case 'o': habilitar(false); Serial.println(F("Bobinas apagadas")); return true;
    case '+': VMAX = min(3200, VMAX + 200); Serial.print(F("Velocidad: ")); Serial.println(VMAX); return true;
    case '-': VMAX = max(200, VMAX - 200);  Serial.print(F("Velocidad: ")); Serial.println(VMAX); return true;
    default: return false;
  }
  habilitar(true);
  fijar(*e, e->objetivo + d, referenciado);   // con referencia respeta los limites
  espera = 'm';
  return true;
}

// SECCION 10: LECTURA DEL PUERTO SERIE
char linea[40]; uint8_t nlin = 0;
void leer_serie() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == 'x' || ch == 'X' || (ch == ' ' && nlin == 0)) { nlin = 0; paro_emergencia(); continue; }
    if (ch == '\n' || ch == '\r') {
      if (nlin) { linea[nlin] = 0; orden_linea(linea); nlin = 0; }
      continue;
    }
    if (nlin == 0 && tecla(ch)) continue;                 // minuscula sola = tecla manual
    if (nlin < sizeof(linea) - 1) linea[nlin++] = ch;
  }
}

void setup() {
  pinMode(STEP_X, OUTPUT); pinMode(DIR_X, OUTPUT);
  pinMode(STEP_Y, OUTPUT); pinMode(DIR_Y, OUTPUT);
  pinMode(PIN_EN, OUTPUT); habilitar(true);
  pinMode(FC_X, INPUT_PULLUP); pinMode(FC_Y, INPUT_PULLUP);
  Serial.begin(115200);
  Serial.println(F("LISTO mesa_xy (115200 | 800 pps | ? = ayuda)"));
}

void loop() {
  leer_serie();
  actualizar(ex);
  actualizar(ey);
  if (espera && !ocupado(ex) && !ocupado(ey)) {
    char t = espera; espera = 0;
    if (t == 'H') {
      if (ex.home == H_ERR || ey.home == H_ERR) Serial.println(F("ERR H no encontro final de carrera"));
      else { referenciado = true; Serial.println(F("OK H")); }
    } else if (t == 'G') {
      delay(120); Serial.println(F("LISTO"));              // asentamiento mecanico
    } else if (t == 'M') {
      Serial.print(F("OK ")); Serial.print(ex.pos); Serial.print(' '); Serial.println(ey.pos);
    } else {
      imprimir_pos();
    }
    if (APAGAR_EN_REPOSO) habilitar(false);
  }
}

// =====================================================================
//  CONTROLADOR DE MESA X-Y PARA MICROSCOPÍA (Arduino UNO R3 + CNC Shield)
//  - Motores NEMA 17 (husillos T8 = 8 mm/vuelta, 1/16 micropaso = 400 pasos/mm)
//  - Velocidad calibrada: 800 micropasos/s (2 mm/s) | Baudios: 115200
//  - Compatible con control automático desde Python ("x,y\n" -> "LISTO")
//    y control manual desde Monitor Serie.
//
//  COMANDOS DISPONIBLES:
//    "x,y" : Mueve al cuadro (x,y) de la matriz 10x10 (barrido 17x10 mm)
//            y responde "LISTO" al terminar.
//    a / s : Eje X adelante / atrás 1 vuelta (8 mm)
//    d / f : Eje Y adelante / atrás 1 vuelta (8 mm)
//    z     : Fijar posición actual como CERO (0,0)
//    p     : Consultar posición actual en mm
//    o     : Apagar bobinas (liberar motores)
//    x     : PARO DE EMERGENCIA inmediato (o barra espaciadora)
// =====================================================================


// =====================================================================
// SECCIÓN 1: DEFINICIÓN DE PINES DEL CNC SHIELD V3
// =====================================================================
const uint8_t STEP_X   = 2;        // Pin digital D2: envía pulsos de paso al driver del eje X
const uint8_t STEP_Y   = 3;        // Pin digital D3: envía pulsos de paso al driver del eje Y
const uint8_t DIR_X    = 5;        // Pin digital D5: define el sentido de giro del motor X
const uint8_t DIR_Y    = 6;        // Pin digital D6: define el sentido de giro del motor Y
const uint8_t ENABLE   = 8;        // Pin digital D8: habilita/deshabilita todos los drivers (lógica inversa)


// =====================================================================
// SECCIÓN 2: PARÁMETROS MECÁNICOS Y VELOCIDAD DE LOS MOTORES
// =====================================================================
const long VUELTA      = 3200;     // Micropasos por revolución completa (200 pasos NEMA17 * 16 micropasos)
const long MM          = 400;      // Micropasos por milímetro lineal (3200 pasos / 8 mm de paso del husillo T8)
unsigned int pps       = 800;      // Velocidad de trabajo en micropasos por segundo (800 pps = 2 mm/s)


// =====================================================================
// SECCIÓN 3: GEOMETRÍA DE LA MATRIZ DE BARRIDO (10x10 CUADROS)
// =====================================================================
const float AREA_MM_X  = 17.0;     // Ancho físico total del área a escanear en el eje X (en milímetros)
const float AREA_MM_Y  = 10.0;     // Alto físico total del área a escanear en el eje Y (en milímetros)
const int   COLS       = 10;       // Cantidad de columnas de la cuadrícula (índices de 0 a 9)
const int   FILAS      = 10;       // Cantidad de filas de la cuadrícula (índices de 0 a 9)
const float PASO_MM_X  = AREA_MM_X / (COLS - 1);   // Distancia exacta en mm entre columnas (17.0 / 9 = 1.888 mm)
const float PASO_MM_Y  = AREA_MM_Y / (FILAS - 1);  // Distancia exacta en mm entre filas (10.0 / 9 = 1.111 mm)


// =====================================================================
// SECCIÓN 4: LÍMITES DE SEGURIDAD POR SOFTWARE Y SENTIDO DE GIRO
// =====================================================================
const long LIMITE_MIN   = 0;           // Tope mínimo permitido en ambos ejes (0 pasos = 0.00 mm)
const long LIMITE_MAX_X = 17L * MM;    // Tope máximo seguro en el eje X (17 mm * 400 = 6800 micropasos)
const long LIMITE_MAX_Y = 10L * MM;    // Tope máximo seguro en el eje Y (10 mm * 400 = 4000 micropasos)

const int SIGNO_X      = 1;            // Multiplicador de dirección X (cambiar a -1 si el eje X se mueve al revés)
const int SIGNO_Y      = 1;            // Multiplicador de dirección Y (cambiar a -1 si el eje Y se mueve al revés)


// =====================================================================
// SECCIÓN 5: VARIABLES GLOBALES DE ESTADO DEL SISTEMA
// =====================================================================
long posActual[2]      = {0, 0};       // Almacena la posición actual en micropasos: [0] para X, [1] para Y
bool paroEmergencia    = false;        // Bandera de seguridad: true si se activó el freno de emergencia


// =====================================================================
// SECCIÓN 6: CONTROL DE ENERGÍA DE LOS DRIVERS (ENCENDER / APAGAR)
// =====================================================================
void encender() {
  digitalWrite(ENABLE, LOW);           // Pone D8 en LOW para energizar las bobinas y bloquear los motores
}

void apagar() {
  digitalWrite(ENABLE, HIGH);          // Pone D8 en HIGH para cortar corriente (evita calentamiento en reposo)
}


// =====================================================================
// SECCIÓN 7: GENERACIÓN DE PULSOS Y MOVIMIENTO RELATIVO POR EJE
// =====================================================================
void moverPasos(uint8_t eje, long n, bool silencioso) {
  if (paroEmergencia) return;          // Si hay paro de emergencia activo, aborta cualquier movimiento

  uint8_t pinStep = (eje == 0) ? STEP_X : STEP_Y;              // Selecciona pin STEP según eje (0=X, 1=Y)
  uint8_t pinDir  = (eje == 0) ? DIR_X  : DIR_Y;               // Selecciona pin DIR según eje
  int signo       = (eje == 0) ? SIGNO_X : SIGNO_Y;            // Selecciona inversión de giro según eje
  long limiteMax  = (eje == 0) ? LIMITE_MAX_X : LIMITE_MAX_Y;  // Selecciona tope máximo según eje

  // --- Verificación de límites virtuales para no chocar sin finales físicos ---
  long destino = posActual[eje] + n;                           // Calcula a qué posición en pasos llegaría
  if (destino < LIMITE_MIN) {                                  // Si intenta bajar de 0 mm...
    n = LIMITE_MIN - posActual[eje];                           // ...recorta los pasos para detenerse justo en 0
    if (!silencioso) Serial.println(F("AVISO: Limite minimo (0 mm) alcanzado."));
  } else if (destino > limiteMax) {                            // Si intenta pasar del límite máximo (17 o 10 mm)...
    n = limiteMax - posActual[eje];                            // ...recorta los pasos para detenerse en el tope
    if (!silencioso) Serial.println(F("AVISO: Limite maximo alcanzado."));
  }

  if (n == 0) return;                                          // Si no quedan pasos por dar, sale de la función

  // --- Configuración de dirección y activación del driver ---
  bool dirLogica = (n * signo) >= 0;                           // Determina si el nivel lógico de DIR es HIGH o LOW
  digitalWrite(pinDir, dirLogica ? HIGH : LOW);                // Aplica la dirección al driver
  encender();                                                  // Energiza el driver
  delayMicroseconds(10);                                       // Breve espera para que el driver estabilice DIR

  long pasosTotales = labs(n);                                 // Cantidad absoluta de pulsos a generar
  long pasosDados   = 0;                                       // Contador de pulsos efectivamente ejecutados
  int avanceSigno   = (n >= 0) ? 1 : -1;                       // Signo para sumar o restar a la posición actual
  unsigned long semiPeriodo = 500000UL / pps;                  // Tiempo en microsegundos de cada mitad del pulso

  // --- Bucle de generación de pulsos STEP ---
  for (long i = 0; i < pasosTotales; i++) {
    // Revisa en cada paso si llegó una orden de paro de emergencia ('x' o Espacio)
    if (Serial.available() > 0) {
      char c = Serial.peek();                                  // Inspecciona el carácter sin borrarlo aún
      if (c == 'x' || c == 'X' || c == ' ') {                  // Si es tecla de paro...
        Serial.read();                                         // ...consume el carácter del búfer
        paroEmergencia = true;                                 // ...activa la bandera de emergencia
        apagar();                                              // ...desenergiza los motores al instante
        Serial.println(F("PARO_EMERGENCIA"));                  // ...notifica a Python/Monitor Serie
        break;                                                 // ...sale inmediatamente del bucle de pasos
      }
    }

    digitalWrite(pinStep, HIGH);                               // Flanco de subida: el driver avanza 1 micropaso
    delayMicroseconds(semiPeriodo);                            // Mantiene el pulso en alto
    digitalWrite(pinStep, LOW);                                // Flanco de bajada: prepara el siguiente pulso
    delayMicroseconds(semiPeriodo);                            // Mantiene el pulso en bajo

    pasosDados++;                                              // Registra el paso completado
  }

  posActual[eje] += (pasosDados * avanceSigno);                // Actualiza la coordenada real acumulada

  // Si está en modo manual (no silencioso) y no hubo paro, imprime telemetría
  if (!silencioso && !paroEmergencia) {
    Serial.print(eje == 0 ? F("X ") : F("Y "));
    Serial.print(pasosDados * avanceSigno);
    Serial.print(F(" pasos | Posicion: "));
    Serial.print(posActual[eje] / (float)MM, 2);
    Serial.println(F(" mm"));
  }
}


// =====================================================================
// SECCIÓN 8: POSICIONAMIENTO ABSOLUTO EN COORDENADAS MILIMÉTRICAS (X, Y)
// =====================================================================
void irAPosicionMM(float targetX_mm, float targetY_mm) {
  paroEmergencia = false;                                      // Limpia cualquier estado de paro previo
  long targetPasosX = lround(targetX_mm * MM);                 // Convierte destino X de mm a micropasos enteros
  long targetPasosY = lround(targetY_mm * MM);                 // Convierte destino Y de mm a micropasos enteros

  long deltaX = targetPasosX - posActual[0];                   // Calcula pasos relativos a mover en X
  long deltaY = targetPasosY - posActual[1];                   // Calcula pasos relativos a mover en Y

  if (deltaX != 0) moverPasos(0, deltaX, true);                // Mueve eje X en modo silencioso si hace falta
  if (deltaY != 0 && !paroEmergencia) moverPasos(1, deltaY, true); // Mueve eje Y si no hubo paro en X

  delay(120);                                                  // Espera 120 ms para disipar vibraciones mecánicas
  apagar();                                                    // Apaga bobinas para evitar vibración y calor en la foto
}


// =====================================================================
// SECCIÓN 9: INICIALIZACIÓN DEL MICROCONTROLADOR (SETUP)
// =====================================================================
void setup() {
  pinMode(STEP_X, OUTPUT);                                     // Configura pin STEP X como salida
  pinMode(STEP_Y, OUTPUT);                                     // Configura pin STEP Y como salida
  pinMode(DIR_X, OUTPUT);                                      // Configura pin DIR X como salida
  pinMode(DIR_Y, OUTPUT);                                      // Configura pin DIR Y como salida
  pinMode(ENABLE, OUTPUT);                                     // Configura pin ENABLE como salida

  apagar();                                                    // Arranca con los motores desenergizados por seguridad
  Serial.begin(115200);                                        // Inicia comunicación serie a 115200 baudios
  Serial.println(F("SISTEMA MICROSCOPÍA X-Y LISTO (115200 baudios | 800 pps)"));
}


// =====================================================================
// SECCIÓN 10: BUCLE PRINCIPAL DE COMUNICACIÓN Y CONTROL (LOOP)
// =====================================================================
void loop() {
  if (!Serial.available()) return;                             // Si no hay datos entrantes por USB, no hace nada

  char primerChar = Serial.peek();                             // Observa el primer byte recibido sin extraerlo

  // --- Caso 1: Detección prioritaria de Paro de Emergencia ---
  if (primerChar == 'x' || primerChar == 'X' || primerChar == ' ') {
    Serial.read();                                             // Extrae el carácter del búfer
    paroEmergencia = true;                                     // Activa bandera de paro
    apagar();                                                  // Corta energía a los drivers
    Serial.println(F("PARO_EMERGENCIA"));                      // Confirma el paro al programa en Python
    return;
  }

  // --- Caso 2: Orden automática de cuadrícula desde Python ("col,fila\n") ---
  if (isDigit(primerChar)) {
    int col  = Serial.parseInt();                              // Lee el primer número entero (columna X: 0..9)
    int fila = Serial.parseInt();                              // Lee el segundo número entero (fila Y: 0..9)

    // Limpia comas o saltos de línea residuales en el búfer serie
    while (Serial.available() > 0 && (Serial.peek() == '\n' || Serial.peek() == '\r' || Serial.peek() == ',')) {
      Serial.read();
    }

    float destX = col  * PASO_MM_X;                            // Calcula coordenada destino X en milímetros
    float destY = fila * PASO_MM_Y;                            // Calcula coordenada destino Y en milímetros

    irAPosicionMM(destX, destY);                               // Ejecuta el desplazamiento hacia el cuadro

    if (!paroEmergencia) {
      Serial.println(F("LISTO"));                              // Envía "LISTO" para que Python tome la fotografía
    }
    return;
  }

  // --- Caso 3: Comandos manuales de una sola letra para ajuste ---
  char c = Serial.read();                                      // Extrae el comando de una letra
  paroEmergencia = false;                                      // Restablece estado operativo

  switch (c) {
    case 'a': moverPasos(0,  VUELTA, false); apagar(); break;  // Avanza eje X 1 vuelta (8 mm)
    case 's': moverPasos(0, -VUELTA, false); apagar(); break;  // Retrocede eje X 1 vuelta (-8 mm)
    case 'd': moverPasos(1,  VUELTA, false); apagar(); break;  // Avanza eje Y 1 vuelta (8 mm)
    case 'f': moverPasos(1, -VUELTA, false); apagar(); break;  // Retrocede eje Y 1 vuelta (-8 mm)
    case 'm': moverPasos(0, 10 * MM, false); apagar(); break;  // Avanza eje X 10 mm para calibración con regla

    case '+':
      pps = min(pps + 200, 3200);                              // Aumenta velocidad en 200 pps (máximo 3200)
      Serial.print(F("Velocidad: ")); Serial.print(pps); Serial.println(F(" micropasos/s"));
      break;

    case '-':
      pps = max(pps - 200, 200);                               // Disminuye velocidad en 200 pps (mínimo 200)
      Serial.print(F("Velocidad: ")); Serial.print(pps); Serial.println(F(" micropasos/s"));
      break;

    case 'z':
      posActual[0] = 0;                                        // Reinicia el contador de pasos de X a cero
      posActual[1] = 0;                                        // Reinicia el contador de pasos de Y a cero
      Serial.println(F("CERO_FIJADO"));                        // Confirma que el origen (0,0) quedó establecido
      break;

    case 'p':
      Serial.print(F("Pos -> X: ")); Serial.print(posActual[0] / (float)MM, 2);
      Serial.print(F(" mm | Y: ")); Serial.print(posActual[1] / (float)MM, 2);
      Serial.println(F(" mm"));                                // Muestra las coordenadas actuales en milímetros
      break;

    case 'o':
      apagar();                                                // Desenergiza las bobinas para mover carros a mano
      Serial.println(F("Bobinas apagadas"));
      break;
  }
}

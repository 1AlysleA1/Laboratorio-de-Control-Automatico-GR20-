// ===== UNO Q - Lado MCU (STM32): control de motores X/Y =====
// Librerías: Arduino_RouterBridge (incluida en App Lab) + AccelStepper
#include <Arduino_RouterBridge.h>
#include <AccelStepper.h>

// ---- Pines según CNC Shield v3 + DRV8825 (montada sobre la UNO Q) ----
const int STEP_X = 2, DIR_X = 5;
const int STEP_Y = 3, DIR_Y = 6;
const int EN_PIN = 8;           // enable común de los drivers (LOW = activo)
const int FC_X = 9, FC_Y = 10;  // finales de carrera X-/Y- del shield (a GND, INPUT_PULLUP)

AccelStepper mx(AccelStepper::DRIVER, STEP_X, DIR_X);
AccelStepper my(AccelStepper::DRIVER, STEP_Y, DIR_Y);

const float VEL_MAX = 800;     // pasos/s
const float ACEL    = 1500;    // pasos/s^2
const float VEL_HOME = 300;

volatile bool homingX = false, homingY = false;

// ---- Funciones expuestas a Python ----
void mover(int dx, int dy) {   // movimiento relativo en pasos
  mx.move(dx);
  my.move(dy);
}

bool ocupado() {
  return homingX || homingY || mx.distanceToGo() != 0 || my.distanceToGo() != 0;
}

void home() {
  homingX = homingY = true;
  mx.setSpeed(-VEL_HOME);
  my.setSpeed(-VEL_HOME);
}

long posX() { return mx.currentPosition(); }
long posY() { return my.currentPosition(); }

void setup() {
  pinMode(EN_PIN, OUTPUT);
  digitalWrite(EN_PIN, LOW);
  pinMode(FC_X, INPUT_PULLUP);
  pinMode(FC_Y, INPUT_PULLUP);

  mx.setMaxSpeed(VEL_MAX); mx.setAcceleration(ACEL);
  my.setMaxSpeed(VEL_MAX); my.setAcceleration(ACEL);

  Bridge.begin();
  // provide_safe: se ejecuta en el contexto del loop (seguro con AccelStepper)
  Bridge.provide_safe("mover", mover);
  Bridge.provide_safe("ocupado", ocupado);
  Bridge.provide_safe("home", home);
  Bridge.provide_safe("pos_x", posX);
  Bridge.provide_safe("pos_y", posY);
}

void loop() {
  // Homing no bloqueante
  if (homingX) {
    if (digitalRead(FC_X) == LOW) { mx.setCurrentPosition(0); homingX = false; }
    else mx.runSpeed();
  }
  if (homingY) {
    if (digitalRead(FC_Y) == LOW) { my.setCurrentPosition(0); homingY = false; }
    else my.runSpeed();
  }
  // Movimiento normal
  if (!homingX) mx.run();
  if (!homingY) my.run();
}

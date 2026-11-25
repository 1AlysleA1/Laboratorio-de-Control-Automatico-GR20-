// Prueba del firmware del R3 en la PC (sin placa): simula pines, finales de carrera y reloj.
// Compilar:  g++ -std=c++14 -w test_r3.cpp -o test_r3 && ./test_r3
#include "mock.h"
#include "../../firmware/uno_r3/mesa_xy_R3/mesa_xy_R3.ino"
int main() {
  setup();
  auto run = [&](const char* cmd, double s) { Serial.in = cmd; unsigned long e = T_US + (unsigned long)(s * 1e6);
                                              while (T_US < e) { loop(); T_US += 50; } };
  run("H\n", 120);          printf("motor real tras homing: %ld %ld\n", real[0], real[1]);
  run("M 4608 -256\n", 10); run("P\n", 0.01);
  run("M -100000 0\n", 120); run("A 512 512\n", 120); run("P\n", 0.01);
}

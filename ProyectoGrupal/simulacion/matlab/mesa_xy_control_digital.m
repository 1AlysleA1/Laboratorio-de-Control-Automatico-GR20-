%% =====================================================================
%  CONTROL DIGITAL POR VISIÓN DE LA MESA X-Y (un eje)
%  EL5408 Control Automático - Evaluación 1 - II Semestre 2026
%  López Valles, Bolaños Solis, Muñoz Soto
%
%  Planta: motor 28BYJ-48 (reductor 1/64) + ULN2003 + husillo T8 (8 mm/rev)
%          Arduino UNO R3 genera los pasos; la laptop mide la posición con
%          la webcam (correlación de fase) cada T y calcula el control.
%
%  Cómo usarlo:  correr sección por sección (Ctrl+Enter en cada %%) y leer
%  los comentarios. Todo lo que está en el artículo sale de aquí.
%  Requiere: Control System Toolbox (MATLAB) o el paquete "control" (Octave).
%  ====================================================================
clear; clc; close all;
if exist('OCTAVE_VERSION', 'builtin'), pkg load control; end

%% 0) PARÁMETROS FÍSICOS  (de dónde sale cada número)
p     = 8e-3;        % avance del husillo T8 [m/rev]  (una vuelta = 8 mm)
Ng    = 64;          % reducción interna del 28BYJ-48 (hoja de datos: 1/64)
Nhs   = 4096;        % medios pasos por vuelta del eje de salida (64 x 64)
TH    = 34.3e-3;     % par de autoposicionamiento en la salida [N*m] (hoja de datos)
Ne    = Nhs/8;       % ciclos eléctricos por vuelta de salida (8 medios pasos/ciclo) = 512
Ks    = Ne*TH;       % rigidez magnética linealizada: Tm ~ Ks*(thc - th) [N*m/rad]

Jr    = 2e-8;        % inercia del rotor [kg*m^2]  (ESTIMADA: imán ~8.5 mm x 8 mm)
mh    = 7850*pi*(4e-3)^2*0.2;   % masa del husillo de acero d=8 mm, L=200 mm [kg]
Jh    = 0.5*mh*(4e-3)^2;        % inercia del husillo (cilindro macizo)
m     = 0.8;         % masa que mueve el eje X [kg] (ESTIMADA: carro, placa, eje Y, camilla)
Jc    = m*(p/(2*pi))^2;         % inercia equivalente del carro vista desde el husillo
J     = Jr*Ng^2 + Jh + Jc;      % inercia total referida al eje de salida
zeta  = 0.3;         % amortiguamiento SUPUESTO (fricción del reductor)

wn    = sqrt(Ks/J);             % frecuencia natural [rad/s]
sigma = zeta*wn;                % parte real de los polos (rapidez de decaimiento)
wd    = wn*sqrt(1-zeta^2);      % frecuencia amortiguada

T     = 0.1;         % periodo de muestreo = una medición de la cámara [s]
delta = p/Nhs*1e3;   % resolución: mm por medio paso (1.95 um)
vmax  = 1000/Nhs*p*1e3;         % 1000 medios pasos/s -> velocidad máxima [mm/s]
umax  = vmax*T;      % avance máximo por periodo (saturación) [mm]
Kp    = 0.25;        % ganancia proporcional elegida (polo doble en z = 0.5)

fprintf('Ks = %.2f N*m/rad,  J = %.3e kg*m^2  (rotor reflejado = %.1f %%)\n', Ks, J, 100*Jr*Ng^2/J);
fprintf('wn = %.1f rad/s (%.1f Hz),  sigma = %.1f 1/s,  asentamiento 4/sigma = %.1f ms\n', wn, wn/2/pi, sigma, 4/sigma*1e3);
fprintf('delta = %.3f um,  vmax = %.2f mm/s,  umax = %.3f mm por periodo\n\n', delta*1e3, vmax, umax);

%% 1) MODELO CONTINUO DEL MOTOR:  Gm(s) = wn^2 / (s^2 + 2 zeta wn s + wn^2)
%  Viene de  J th'' + B th' = Ks (thc - th) - TL   ->   Laplace con TL = 0.
%  Como x = (p/2pi) th, la misma Gm(s) relaciona x(t) con la posición comandada xc.
s  = tf('s');
Gm_s = wn^2/(s^2 + 2*zeta*wn*s + wn^2);
figure('Name','1 - Motor continuo');
step(Gm_s, 0.06); grid on;
title('Respuesta del motor a un escalón de posición comandada');
xlabel('t'); ylabel('x / x_c');
% -> se asienta en ~30 ms: mucho menos que T = 100 ms.

%% 2) DISCRETIZACIÓN CON RETENEDOR DE ORDEN CERO (ZOH)
%  Gm(z) = (1 - z^-1) Z{ Gm(s)/s }.  Fórmulas cerradas (Ogata):
E  = exp(-sigma*T);
a1 = -2*E*cos(wd*T);          a0 = E^2;
b1 = 1 - E*(cos(wd*T) + sigma/wd*sin(wd*T));
b0 = E^2 + E*(sigma/wd*sin(wd*T) - cos(wd*T));
Gm_z_manual = tf([b1 b0], [1 a1 a0], T);
Gm_z = c2d(Gm_s, T, 'zoh');                 % lo mismo con c2d (comprobación)
fprintf('Gm(z) manual: num = [%.6f %.3e], den = [1 %.3e %.3e]\n', b1, b0, a1, a0);
disp('Gm(z) con c2d:'); Gm_z

%  Acumulador de pasos: el Arduino suma lo que se le pide -> xc[k] = xc[k-1] + u[k]
Acum = tf([1 0], [1 -1], T);                % z/(z-1)
%  Latencia de la cámara: la foto que se procesa en k es la del instante k-1
Ret  = tf(1, [1 0], T);                     % z^-1
G    = minreal(Ret*Acum*Gm_z, 1e-9);        % planta pulso Y(z)/U(z) = Gm(z)/(z-1)
Gx   = minreal(Acum*Gm_z, 1e-9);            % posición real X(z)/U(z) (sin la latencia)
disp('Planta pulso G(z) = Y(z)/U(z):'); G
%  Aproximación: Gm(z) ~ 1/z  ->  G(z) ~ 1/(z(z-1))  (integrador + retardo)

%% 3) ECUACIÓN CARACTERÍSTICA Y CRITERIO DE JURY
%  Lazo: u = Kp (r - y)  ->  1 + Kp G(z) = 0  ->  P(z) = (z-1) Dm(z) + Kp Nm(z)
[Nm, Dm] = tfdata(Gm_z, 'v');
Nm = Nm(find(abs(Nm) > 0, 1):end);          % quita ceros a la izquierda
Pz = conv([1 -1], Dm) + Kp*[zeros(1, 4-numel(Nm)) Nm];
fprintf('\nP(z) = %s\n', mat2str(Pz, 7));
fprintf('Raíces de P(z): %s   |z| = %s\n', mat2str(roots(Pz).', 5), mat2str(abs(roots(Pz)).', 5));

%  --- Tabla de Jury (convención de Ogata: P(z) = a0 z^n + ... + an, a0 > 0)
a  = Pz/Pz(1);  n = numel(a) - 1;
ok = true;
c1 = abs(a(end)) < a(1);                    fprintf('Jury: |a_n| = %.3e < a_0 = %.1f  -> %d\n', abs(a(end)), a(1), c1);
c2 = polyval(a, 1) > 0;                     fprintf('Jury: P(1) = %.5f > 0           -> %d\n', polyval(a,1), c2);
c3 = (-1)^n*polyval(a, -1) > 0;             fprintf('Jury: (-1)^n P(-1) = %.5f > 0  -> %d\n', (-1)^n*polyval(a,-1), c3);
ok = c1 && c2 && c3;
w  = a;                                      % fila actual, w(1) = primer coef, w(end) = último
while numel(w) > 3
    L  = numel(w);
    nw = zeros(1, L-1);
    for k = 0:L-2                            % b_k = | w_L  w_{L-1-k} ; w_0  w_{k+1} |
        nw(k+1) = w(L)*w(k+2) - w(L-1-k)*w(1);
    end
    ck = abs(nw(end)) > abs(nw(1));
    fprintf('Jury: |%s_%d| = %.4f > |%s_0| = %.4f  -> %d\n', char('b'+(n-L+1)), L-2, abs(nw(end)), char('b'+(n-L+1)), abs(nw(1)), ck);
    ok = ok && ck;  w = nw;
end
if ok, disp('==> ESTABLE según Jury'); else, disp('==> INESTABLE según Jury'); end

%% 4) RANGO DE Kp ESTABLE (barrido) - con y sin la latencia de la cámara
Kv_ = linspace(0.001, 2.5, 5000);
est_ret = false(size(Kv_));  est_sin = false(size(Kv_));
for i = 1:numel(Kv_)
    P1 = conv([1 -1], Dm) + Kv_(i)*[zeros(1, 4-numel(Nm)) Nm];         % con z^-1
    P2 = conv([1 -1], Dm) + Kv_(i)*[zeros(1, 4-numel(Nm)-1) Nm 0];     % sin z^-1 (z*Nm)
    est_ret(i) = max(abs(roots(P1))) < 1;
    est_sin(i) = max(abs(roots(P2))) < 1;
end
fprintf('\nKp estable (con latencia): 0 < Kp < %.3f\n', max(Kv_(est_ret)));
fprintf('Kp estable (sin latencia): 0 < Kp < %.3f\n', max(Kv_(est_sin)));
%  Modelo simplificado: z^2 - z + Kp = 0 -> raíces complejas con |z|^2 = Kp -> límite Kp = 1

%% 5) PLANO Z: polos, ceros y lugar de raíces
figure('Name','5 - Plano z');
th = linspace(0, 2*pi, 400); plot(cos(th), sin(th), 'k--'); hold on; axis equal; grid on;
Kl = [linspace(0, 0.25, 200) linspace(0.25, 1.2, 400)];
RL = zeros(3, numel(Kl));
for i = 1:numel(Kl)
    RL(:, i) = roots(conv([1 -1], Dm) + Kl(i)*[zeros(1, 4-numel(Nm)) Nm]);
end
plot(real(RL.'), imag(RL.'), '.', 'Color', [.6 .6 .6], 'MarkerSize', 4);
pLA = pole(G); zLA = zero(G);
plot(real(pLA), imag(pLA), 'bx', 'MarkerSize', 10, 'LineWidth', 1.5);
plot(real(zLA), imag(zLA), 'bo', 'MarkerSize', 9);
pLC = roots(Pz); plot(real(pLC), imag(pLC), 'r*', 'MarkerSize', 10);
xlim([-1.2 1.2]); ylim([-1.2 1.2]); xlabel('Re\{z\}'); ylabel('Im\{z\}');
title(sprintf('Lugar de raíces (gris), polos LA (x), cero LA (o), polos LC con Kp = %.2f (*)', Kp));
%  Alternativa con la función del toolbox:  figure; rlocus(G); zgrid (MATLAB)

%% 6) ERROR DE ESTADO ESTACIONARIO (escalón y rampa)
%  Tipo 1 (un polo en z = 1):  Kpos = lim_{z->1} Kp G(z) = inf  -> ess(escalón) = 0
%                              Kv   = lim_{z->1} (z-1) Kp G(z) / T
GmUno = sum(Nm)/sum(Dm);                     % Gm(1) = 1 (ganancia DC del motor)
Kvel  = Kp*GmUno/T;
fprintf('\nKv = %.3f 1/s  ->  ess(rampa 1 mm/s) = 1/Kv = %.3f mm\n', Kvel, 1/Kvel);

CL_y = feedback(Kp*G, 1);                    % Y/R (lo que mide la cámara)
CL_x = minreal(Kp*Gx/(1 + Kp*G), 1e-9);      % X/R (posición real de la mesa)
N = 20; t = (0:N-1)*T;
xs = lsim(CL_x, ones(1, N), t);              % escalón unitario (1 mm)
xr = lsim(CL_x, t, t);                       % rampa unitaria (1 mm/s)
yr = lsim(CL_y, t, t);
fprintf('Rampa: error medido r - y = %.3f mm, error real r - x = %.3f mm\n', t(end)-yr(end), t(end)-xr(end));
figure('Name','6 - Escalón y rampa');
stairs(t, xs, 'b', 'LineWidth', 1.2); hold on; stairs(t, xr, 'r', 'LineWidth', 1.2);
plot(t, t, 'r:'); grid on; xlabel('t [s]'); ylabel('x [mm]');
legend('Escalón x[k]', 'Rampa x[k]', 'r = kT', 'Location', 'northwest');
title(sprintf('Lazo cerrado, Kp = %.2f', Kp));
k2 = find(abs(1 - xs) > 0.02, 1, 'last') + 1;
fprintf('El escalón queda dentro del 2 %% desde k = %d (t = %.1f s)\n', k2-1, (k2-1)*T);

%% 7) SIMULACIÓN "REAL": saturación, cuantización, pasos perdidos, juego y ruido
%  Ecuación en diferencias de la planta (salida de Gm(z) con entrada xc):
%     x[k+1] = -a1 x[k] - a0 x[k-1] + b1 xc[k] + b0 xc[k-1]
Ns     = 90;  ts = (0:Ns-1)*T;
r      = 9*ones(1, Ns);                      % cambio al campo siguiente: 9 mm
ruido  = 0.002;                              % desviación del ruido de medición [mm] (2 um)
perd_k = 30;  perd = -0.05;                  % en k = 30 se pierden 0.05 mm de pasos
juego  = 0.02;                               % juego del reductor [mm]
rng(1);
x = zeros(1, Ns+1); xc = zeros(1, Ns); u = zeros(1, Ns); y = zeros(1, Ns); xm = zeros(1, Ns+1);
for k = 1:Ns
    if k >= 2, y(k) = x(k-1) + ruido*randn; else, y(k) = 0; end   % latencia de 1 periodo
    uk = Kp*(r(k) - y(k));
    uk = max(min(uk, umax), -umax);          % saturación por velocidad
    uk = delta*round(uk/delta);              % el Arduino solo da medios pasos enteros
    u(k) = uk;
    if k >= 2, xc(k) = xc(k-1) + uk; else, xc(k) = uk; end
    if k == perd_k, xc(k) = xc(k) + perd; end                     % pasos perdidos
    if k >= 2, xm(k+1) = -a1*xm(k) - a0*xm(k-1) + b1*xc(k) + b0*xc(k-1);
    else,      xm(k+1) = -a1*xm(k) + b1*xc(k); end
    % juego (holgura) del reductor: la mesa solo se mueve cuando el motor
    % empuja más allá de la holgura; dentro de ella se queda quieta
    if xm(k+1) - x(k) > juego/2,      x(k+1) = xm(k+1) - juego/2;
    elseif xm(k+1) - x(k) < -juego/2, x(k+1) = xm(k+1) + juego/2;
    else,                             x(k+1) = x(k);
    end
end
x = x(1:Ns);
figure('Name','7 - Simulación con no linealidades');
subplot(2,1,1); stairs(ts, x, 'b'); hold on; stairs(ts, y, 'Color', [.5 .5 .5]); plot(ts, r, 'k:');
grid on; ylabel('mm'); legend('x real', 'y medida', 'r', 'Location', 'southeast');
title('Cambio de campo de 9 mm (modelo no lineal)');
subplot(2,1,2); stairs(ts, u*1e3, 'r'); grid on; ylabel('u [um/periodo]'); xlabel('t [s]');
kok = find(abs(9 - x) > 0.005, 1, 'last') + 1;
fprintf('\n9 mm: dentro de +-5 um desde t = %.1f s; error final = %.2f um\n', (kok-1)*T, (9 - x(end))*1e3);

%% 8) BARRIDO DE 25 FOTOS (5 x 5, paso 9 mm, recorrido en serpentina)
paso = 9; nx = 5; ny = 5;
tiempo_mov = paso/vmax + 0.9;               % mover a vmax + cola lineal (~0.9 s)
tiempo_foto = 0.3 + 0.1;                    % asentamiento + captura
fprintf('\nBarrido 5x5: ~%.1f s por campo -> ~%.1f min para 25 fotos\n', tiempo_mov + tiempo_foto, 25*(tiempo_mov + tiempo_foto)/60);
[XX, YY] = meshgrid((0:nx-1)*paso, (0:ny-1)*paso);
XX(2:2:end, :) = fliplr(XX(2:2:end, :));     % serpentina
figure('Name','8 - Barrido');
plot(reshape(XX.',1,[]), reshape(YY.',1,[]), '-o'); axis equal; grid on;
xlabel('X [mm]'); ylabel('Y [mm]'); title('Orden de las 25 fotos');

%% 9) EXPERIMENTOS PARA ENTENDER (cambiar y volver a correr las secciones 3-6)
%  Kp = 0.10 -> dos polos reales (0.11 y 0.89): lento, sin sobrepaso
%  Kp = 0.25 -> polo doble en 0.5: lo más rápido sin sobrepaso (diseño)
%  Kp = 0.50 -> polos complejos |z| = 0.71: rápido con sobrepaso
%  Kp = 0.95 -> |z| = 0.97: oscila mucho
%  Kp = 1.05 -> |z| > 1: INESTABLE (con latencia). Sin latencia aguantaría hasta 2.
%  T  = 0.05 -> Kv = Kp/T sube: menos error ante rampa, pero umax baja a la mitad
for Kprueba = [0.10 0.25 0.50 0.95 1.05]
    pr = roots(conv([1 -1], Dm) + Kprueba*[zeros(1, 4-numel(Nm)) Nm]);
    if max(abs(pr)) < 1, estado = 'estable'; else, estado = 'INESTABLE'; end
    fprintf('Kp = %.2f -> max|z| = %.3f  %s\n', Kprueba, max(abs(pr)), estado);
end

%% 10) EVALUACIÓN 2: DISEÑO Y COMPARACIÓN DE CONTROLADORES (P, PI, PD, PID)
%  C(z) = Kp + Ki*T*z/(z-1) + Kd*(z-1)/z   (diferencia hacia atrás)
%  Con G(z) ~ 1/(z(z-1)) la suma de los polos de lazo cerrado queda fija
%  (1 para P/PD, 2 para PI/PID)  ->  radio espectral mínimo = suma/n.
%  Diseño óptimo: todos los polos juntos.
%     P  : (z-1/2)^2            -> Kp = 1/4
%     PD : (z-1/3)^3            -> Kp = 8/27, Kd = 1/27      <- ELEGIDO
%     PI : (z-2/3)^3            -> Kp = 8/27, Ki*T = 1/27
%     PID: (z-1/2)^4            -> Kp = 3/8, Ki*T = 1/16, Kd = 1/16
z = tf('z', T);
dis = {'P',   0.25,  0,          0;
       'PD',  8/27,  0,          1/27;
       'PI',  8/27,  (1/27)/T,   0;
       'PID', 3/8,   (1/16)/T,   1/16};
Nk = 60; tk = (0:Nk-1)*T;
figure('Name','10 - Comparación de controladores');
fprintf('\n%-4s %8s %7s %7s %8s %9s %8s %8s\n','C','max|z|','Mp[%]','ts[s]','IAE','e_rampa','PM[deg]','GM[dB]');
for i = 1:size(dis,1)
    Kp_ = dis{i,2}; Ki_ = dis{i,3}; Kd_ = dis{i,4};
    C = Kp_ + Kd_*(z-1)/z;
    if Ki_ > 0, C = C + Ki_*T*z/(z-1); end
    L  = minreal(C*G, 1e-9);
    Ty = feedback(L, 1);                          % Y/R (medido)
    Tx = minreal(C*Gx/(1 + C*G), 1e-9);           % X/R (posición real)
    pc = pole(Ty);
    xs = lsim(Tx, ones(1,Nk), tk);  yr = lsim(Ty, tk, tk);
    e  = 1 - xs;  Mp = max(0, (max(xs)-1)*100);
    kts = find(abs(e) > 0.02, 1, 'last');  ts_ = kts*T;
    IAE = sum(abs(e))*T;
    [GMv, PMv] = margin(L);
    fprintf('%-4s %8.3f %7.1f %7.2f %8.3f %9.3f %8.1f %8.2f\n', dis{i,1}, max(abs(pc)), Mp, ts_, IAE, tk(end)-yr(end), PMv, 20*log10(GMv));
    subplot(1,2,1); stairs(tk, xs); hold on;
    subplot(1,2,2); stairs(tk, tk(:) - yr(:)); hold on;
end
subplot(1,2,1); grid on; xlabel('t [s]'); ylabel('x [mm]'); title('Escalón unitario'); legend(dis(:,1));
subplot(1,2,2); grid on; xlabel('t [s]'); ylabel('r - y [mm]'); title('Error ante rampa 1 mm/s'); legend(dis(:,1));
%  Resultado: el PD tiene el menor max|z| (1/3), sin sobrepaso, menor ts e IAE.
%  PI y PID anulan el error de rampa (tipo 2) pero tienen sobrepaso (inevitable:
%  con Kv = inf la suma del error ante escalón es 0, así que el error cambia de signo).

%% 11) ECUACIÓN DE IMPLEMENTACIÓN DEL PD (lo que corre en la computadora)
%   u[k] = (Kp+Kd) e[k] - Kd e[k-1] = 0.3333 e[k] - 0.0370 e[k-1]
%   n[k] = round( sat(u[k], ±0.195 mm) / delta )   -> medios pasos al Arduino
Kp_pd = 8/27; Kd_pd = 1/27;
fprintf('\nPD: u[k] = %.4f e[k] - %.4f e[k-1]\n', Kp_pd + Kd_pd, Kd_pd);

import cv2
import serial
import time
import os
import numpy as np # Requerido para correlación matemática

# 1. Configuración de Arduino
arduino = serial.Serial('COM7', 9600, timeout=1)
time.sleep(2)

# 2. CONFIGURACIÓN CANON EOS: Inicialización directa en el índice 1(Recordar que puede ir de 0 a 4)
camara = cv2.VideoCapture(1, cv2.CAP_DSHOW)

carpeta_fotos = "fotos_microscopio"
os.makedirs(carpeta_fotos, exist_ok=True)

filas = 10
columnas = 10
frame_anterior = None # Variable para guardar la foto del paso previo[cite: 9]

def generar_dashboard(anterior, actual):
    """Genera la vista de 4 paneles horizontales comparando el movimiento[cite: 9]"""
    w, h = 400, 300
    ant_r = cv2.resize(anterior, (w, h))
    act_r = cv2.resize(actual, (w, h))
    
    # Pre-procesamiento en escala de grises
    gray_ant = cv2.cvtColor(ant_r, cv2.COLOR_BGR2GRAY)
    gray_act = cv2.cvtColor(act_r, cv2.COLOR_BGR2GRAY)
    
    # Correlación de fase matemática
    (dx, dy), resp = cv2.phaseCorrelate(np.float32(gray_ant), np.float32(gray_act))
    
    # --- 1. Panel Anterior ---
    panel1 = ant_r.copy()
    cv2.putText(panel1, "1. Anterior", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    # --- 2. Panel Actual ---
    panel2 = act_r.copy()
    cv2.putText(panel2, f"2. Actual d=({dx:.1f}, {dy:.1f}) px", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    cx, cy = w//2, h//2
    cv2.arrowedLine(panel2, (cx, cy), (int(cx - dx), int(cy - dy)), (0, 255, 0), 2, tipLength=0.3)
    
    # --- 3. Panel Diferencia ---
    diff = cv2.absdiff(gray_ant, gray_act)
    _, mask = cv2.threshold(diff, 30, 255, cv2.THRESH_BINARY)
    porcentaje = (np.sum(mask > 0) / mask.size) * 100
    estado = "DISTINTA" if porcentaje > 5 else "IGUAL"
    
    panel3 = act_r.copy()
    panel3[mask > 0] = [0, 0, 255]
    cv2.putText(panel3, f"3. Diferencia {porcentaje:.1f}% -> {estado}", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
    
    # --- 4. Panel Correlacion ---
    panel4 = np.zeros((h, w, 3), dtype=np.uint8)
    panel4[:] = [255, 0, 0]
    cv2.drawMarker(panel4, (cx, cy), (255, 255, 255), cv2.MARKER_CROSS, 20, 1)
    cv2.circle(panel4, (int(cx - dx), int(cy - dy)), 5, (255, 255, 255), 2)
    cv2.putText(panel4, f"4. Correlacion resp={resp:.2f}", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    
    return cv2.hconcat([panel1, panel2, panel3, panel4])

print("--- INICIANDO RECORRIDO DE LA MUESTRA ---")

for y in range(filas):
    for x in range(columnas):
        foto_valida = False
        
        while not foto_valida:
            ret, frame = camara.read()
            if not ret: continue
            
            if frame_anterior is None:
                frame_anterior = frame.copy()
                
            # Evaluar enfoque para la toma de decisiones[cite: 3]
            gris = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            valor_enfoque = cv2.Laplacian(gris, cv2.CV_64F).var()
            
            # Generar el dashboard de 4 paneles[cite: 9]
            dashboard = generar_dashboard(frame_anterior, frame)
            
            cv2.putText(dashboard, f"Enfoque: {valor_enfoque:.0f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            cv2.putText(dashboard, f"Cuadro: ({x},{y})", (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            cv2.imshow('Analisis de Desplazamiento', dashboard)
            cv2.waitKey(100)
            
            # Si el enfoque es adecuado, se captura la imagen individual[cite: 2, 3]
            if valor_enfoque > 100:
                nombre_archivo = f"Foto({x},{y}).jpg"
                ruta_completa = os.path.join(carpeta_fotos, nombre_archivo)
                cv2.imwrite(ruta_completa, frame)
                
                frame_anterior = frame.copy() 
                foto_valida = True
        
        # Enviar instrucción al Arduino y esperar[cite: 3]
        arduino.write(f"{x},{y}\n".encode())
        movimiento_completado = False
        while not movimiento_completado:
            if arduino.in_waiting > 0:
                if arduino.readline().decode().strip() == "LISTO":
                    movimiento_completado = True

camara.release()
cv2.destroyAllWindows()
arduino.close()

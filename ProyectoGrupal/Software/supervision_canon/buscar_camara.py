import cv2

print("Buscando cámaras conectadas...")

for i in range(5):
    # Intentamos abrir cada posible conexión
    cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
    
    if cap.isOpened():
        ret, frame = cap.read()
        if ret:
            print(f"-> [ÉXITO] Señal de video detectada en el índice: {i}")
            # Mostramos una ventana rápida para que confirmes si es la Canon
            cv2.imshow(f"Prueba de Indice {i}", frame)
            cv2.waitKey(3000) # Muestra la imagen por 3 segundos
            cv2.destroyAllWindows()
        else:
            print(f"-> [BLOQUEADO] El índice {i} existe pero no envía video (¿EOS Utility abierto?)")
        cap.release()
    else:
        print(f"-> [VACÍO] No hay cámara en el índice: {i}")
import cv2
import os
import numpy as np

carpeta_fotos = "fotos_microscopio"
filas = 10
columnas = 10

print("Iniciando el ensamblaje de la imagen de alta resolucion...")

filas_imagenes = []

# Recorrer la matriz para reconstruir la muestra completa[cite: 7]
for y in range(filas):
    fila_actual = []
    for x in range(columnas):
        nombre_archivo = f"Foto({x},{y}).jpg"
        ruta_completa = os.path.join(carpeta_fotos, nombre_archivo)
        
        # Leer la imagen de la posición actual
        img = cv2.imread(ruta_completa)
        
        if img is None:
            print(f"Error: No se encontró la imagen {ruta_completa}.")
            continue
            
        fila_actual.append(img)
    
    # Unir todas las fotos de esta fila "lado a lado" (horizontalmente)[cite: 7]
    if fila_actual:
        fila_unida = cv2.hconcat(fila_actual)
        filas_imagenes.append(fila_unida)

# Unir todas las filas generadas de arriba hacia abajo (verticalmente)
if filas_imagenes:
    imagen_final = cv2.vconcat(filas_imagenes)
    
    # Guardar la imagen panorámica de mayor resolución[cite: 7]
    ruta_resultado = "Muestra_Completa.jpg"
    cv2.imwrite(ruta_resultado, imagen_final)
    print(f"¡Ensamblaje exitoso! Imagen guardada como: {ruta_resultado}")
    
    # Mostrar una versión reducida en pantalla (para que quepa en tu monitor)
    alto, ancho = imagen_final.shape[:2]
    imagen_redimensionada = cv2.resize(imagen_final, (ancho // 5, alto // 5))
    
    cv2.imshow("Muestra Ensamblada", imagen_redimensionada)
    print("Presiona cualquier tecla en la ventana de la imagen para salir.")
    cv2.waitKey(0)
    cv2.destroyAllWindows()
else:
    print("No se encontraron imágenes en la carpeta para ensamblar.")

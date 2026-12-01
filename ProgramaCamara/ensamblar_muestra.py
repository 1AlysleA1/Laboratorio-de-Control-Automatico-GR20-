mport argparse
import os
import sys
import cv2
import numpy as np

# =====================================================================
#  CONFIGURACIÓN GENERAL Y RUTAS DE TRABAJO
# =====================================================================
CARPETA_BASE = "fotos_microscopio"
FILAS = 10
COLUMNAS = 10
TECLA_ESC = 27


def obtener_carpeta_imagenes_usuario():
    """
    Resuelve la carpeta principal de Imágenes del usuario en Windows
    (habitualmente C:\\Users\\<usuario>\\Pictures) y crea una subcarpeta
    dedicada para los mosaicos ensamblados del microscopio.
    """
    carpeta_pictures = os.path.join(os.path.expanduser("~"), "Pictures")
    if not os.path.isdir(carpeta_pictures):
        carpeta_pictures = os.path.join(os.path.expanduser("~"), "Imágenes")

    carpeta_salida = os.path.join(carpeta_pictures, "Muestras_Microscopio")
    os.makedirs(carpeta_salida, exist_ok=True)
    return carpeta_salida


# =====================================================================
#  GESTIÓN DE CARPETAS Y SELECCIÓN DE MUESTRAS
# =====================================================================
def listar_carpetas_muestras(carpeta_base):
    """
    Devuelve la lista de subcarpetas de muestras ordenadas cronológicamente
    según su fecha de modificación y nombre.
    """
    if not os.path.isdir(carpeta_base):
        return []

    subcarpetas = [
        os.path.join(carpeta_base, nombre)
        for nombre in os.listdir(carpeta_base)
        if os.path.isdir(os.path.join(carpeta_base, nombre))
    ]
    subcarpetas.sort(key=lambda ruta: (os.path.getmtime(ruta), os.path.basename(ruta)))
    return subcarpetas


def seleccionar_carpeta_muestra(ruta_argumento=None, excluir_rutas=None):
    """
    Permite seleccionar qué subcarpeta de muestra ensamblar.
    Si se pasa una ruta por argumento en la primera ejecución, la utiliza;
    en caso contrario, lista las muestras disponibles y toma la más reciente
    si se presiona Enter.
    """
    excluidos = set(os.path.abspath(r) for r in (excluir_rutas or []))

    if ruta_argumento:
        ruta_abs = os.path.abspath(ruta_argumento)
        if os.path.isdir(ruta_abs):
            return ruta_abs
        print(f"[ERROR] La carpeta indicada no existe: {ruta_argumento}")
        sys.exit(1)

    subcarpetas = [
        ruta for ruta in listar_carpetas_muestras(CARPETA_BASE)
        if os.path.abspath(ruta) not in excluidos
    ]

    if not subcarpetas:
        if os.path.isdir(CARPETA_BASE) and os.path.abspath(CARPETA_BASE) not in excluidos:
            return os.path.abspath(CARPETA_BASE)
        return None

    if len(subcarpetas) == 1:
        print(f"[OK] Carpeta de muestra detectada: {subcarpetas[0]}")
        return subcarpetas[0]

    print("\n--- CARPETAS DE MUESTRAS DISPONIBLES ---")
    for indice, ruta in enumerate(subcarpetas, start=1):
        print(f"  [{indice}] {os.path.basename(ruta)}")
    print(f"  [U] Usar la más reciente ({os.path.basename(subcarpetas[-1])})")

    eleccion = input("\nSeleccione el número de muestra (Enter = más reciente): ").strip()
    if eleccion == "" or eleccion.lower() == "u":
        return subcarpetas[-1]

    if eleccion.isdigit():
        idx = int(eleccion) - 1
        if 0 <= idx < len(subcarpetas):
            return subcarpetas[idx]

    print("[AVISO] Selección no válida. Se usará la muestra más reciente.")
    return subcarpetas[-1]


# =====================================================================
#  RECONSTRUCCIÓN Y ENSAMBLAJE DE MATRIZ 10x10
# =====================================================================
def detectar_tamano_celda(carpeta_fotos, filas=FILAS, columnas=COLUMNAS):
    """
    Busca la primera imagen válida de la matriz para determinar el alto,
    ancho y número de canales de las celdas.
    """
    for y in range(filas):
        for x in range(columnas):
            ruta = os.path.join(carpeta_fotos, f"Foto({x},{y}).jpg")
            img = cv2.imread(ruta)
            if img is not None:
                alto, ancho = img.shape[:2]
                canales = img.shape[2] if img.ndim == 3 else 1
                return alto, ancho, canales
    return None


def construir_mosaico(carpeta_fotos, filas=FILAS, columnas=COLUMNAS):
    """
    Lee los cuadros Foto(x,y).jpg en orden de filas (y) y columnas (x),
    completa eventuales faltantes con cuadros negros del mismo tamaño y
    concatena horizontal y verticalmente para formar la imagen completa.
    """
    tamano = detectar_tamano_celda(carpeta_fotos, filas, columnas)
    if tamano is None:
        print(f"[ERROR] No se encontraron imágenes válidas en: {carpeta_fotos}")
        return None, 0

    alto_celda, ancho_celda, canales = tamano
    print(f"[INFO] Carpeta de origen: {carpeta_fotos}")
    print(f"[INFO] Resolución por cuadro: {ancho_celda}x{alto_celda}")

    filas_imagenes = []
    faltantes = 0

    # Recorrer filas de arriba hacia abajo (y) y columnas de izquierda a derecha (x)
    for y in range(filas):
        fila_actual = []
        for x in range(columnas):
            nombre_archivo = f"Foto({x},{y}).jpg"
            ruta_completa = os.path.join(carpeta_fotos, nombre_archivo)
            img = cv2.imread(ruta_completa)

            if img is None:
                print(f"[AVISO] Falta {nombre_archivo}; se inserta cuadro vacío de reemplazo.")
                faltantes += 1
                if canales == 1:
                    img = np.zeros((alto_celda, ancho_celda), dtype=np.uint8)
                else:
                    img = np.zeros((alto_celda, ancho_celda, canales), dtype=np.uint8)
            elif img.shape[0] != alto_celda or img.shape[1] != ancho_celda:
                img = cv2.resize(img, (ancho_celda, alto_celda), interpolation=cv2.INTER_AREA)

            fila_actual.append(img)

        # Unir horizontalmente todos los cuadros de la fila actual
        fila_unida = cv2.hconcat(fila_actual)
        filas_imagenes.append(fila_unida)

    # Unir verticalmente todas las filas para obtener la imagen panorámica final
    imagen_final = cv2.vconcat(filas_imagenes)
    return imagen_final, faltantes


def guardar_en_imagenes(imagen_final, nombre_muestra):
    """
    Guarda el mosaico final dentro de la carpeta Imágenes (Pictures) del usuario
    y muestra en consola la ruta exacta donde quedó almacenado.
    """
    carpeta_imagenes = obtener_carpeta_imagenes_usuario()
    nombre_salida = f"{nombre_muestra}_Completa.jpg"
    ruta_guardado = os.path.join(carpeta_imagenes, nombre_salida)

    exito = cv2.imwrite(ruta_guardado, imagen_final)
    if exito:
        print(f"[OK] Imagen guardada en Imágenes: {ruta_guardado}")
        return ruta_guardado

    print(f"[ERROR] No se pudo guardar la imagen en: {ruta_guardado}")
    return None


# =====================================================================
#  VISUALIZACIÓN INTERACTIVA Y CONTROLES DE TECLADO
# =====================================================================
def mostrar_vista_previa(imagen_final, nombre_muestra):
    """
    Muestra una vista previa escalada de la muestra ensamblada y espera
    una acción del usuario:
      - [ESC]: Salir del ensamblaje o pasar a elegir otra muestra.
      - [O] / [N]: Seleccionar otra muestra directamente.
      - Cualquier otra tecla: Cerrar la ventana actual.
    """
    alto_total, ancho_total = imagen_final.shape[:2]
    escala = min(1.0, 1280 / max(ancho_total, 1), 720 / max(alto_total, 1))
    nuevo_w = max(1, int(ancho_total * escala))
    nuevo_h = max(1, int(alto_total * escala))

    vista = cv2.resize(imagen_final, (nuevo_w, nuevo_h), interpolation=cv2.INTER_AREA)
    cv2.putText(
        vista,
        "[ESC] Salir / Elegir otra muestra | [O] Otra muestra | [ENTER/Tecla] Cerrar",
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 255),
        2,
    )

    titulo_ventana = f"Muestra Ensamblada - {nombre_muestra}"
    cv2.imshow(titulo_ventana, vista)

    while True:
        tecla = cv2.waitKey(50) & 0xFF
        if tecla != 255:
            cv2.destroyWindow(titulo_ventana)
            return tecla
        if cv2.getWindowProperty(titulo_ventana, cv2.WND_PROP_VISIBLE) < 1:
            return TECLA_ESC


def consultar_siguiente_accion(muestras_procesadas):
    """
    Tras presionar ESC o cerrar una muestra, pregunta si se desea seleccionar
    otra muestra para ensamblar o salir definitivamente del programa.
    """
    subcarpetas_restantes = [
        r for r in listar_carpetas_muestras(CARPETA_BASE)
        if os.path.abspath(r) not in muestras_procesadas
    ]

    if not subcarpetas_restantes:
        print("\n[INFO] No hay más carpetas de muestras pendientes por ensamblar.")
        return False

    print("\nPresione [S] o [ENTER] para seleccionar otra muestra, o [ESC] para salir.")
    while True:
        opcion = input("¿Desea ensamblar otra muestra? (Enter/S = sí, ESC/N = salir): ").strip().lower()
        if opcion in ("", "s", "si", "y", "yes"):
            return True
        if opcion in ("n", "no", "x", "salir", "\x1b"):
            return False
        print("[AVISO] Opción no reconocida. Escriba 's' para continuar o 'n' para salir.")


# =====================================================================
#  FLUJO PRINCIPAL DEL PROGRAMA
# =====================================================================
def main():
    parser = argparse.ArgumentParser(
        description="Ensambla matrices 10x10 generadas por control.py y las guarda en Imágenes."
    )
    parser.add_argument(
        "carpeta",
        nargs="?",
        default=None,
        help="Ruta opcional a una subcarpeta específica dentro de fotos_microscopio.",
    )
    args = parser.parse_args()

    muestras_procesadas = set()
    ruta_inicial = args.carpeta

    while True:
        carpeta_seleccionada = seleccionar_carpeta_muestra(
            ruta_argumento=ruta_inicial,
            excluir_rutas=muestras_procesadas,
        )
        ruta_inicial = None  # Solo se aplica en la primera iteración si fue provisto

        if carpeta_seleccionada is None:
            print("[INFO] No hay carpetas de muestras disponibles para ensamblar.")
            break

        nombre_muestra = os.path.basename(carpeta_seleccionada.rstrip("\\/")) or "Muestra"
        print(f"\n=== INICIANDO ENSAMBLAJE: {nombre_muestra} ===")

        imagen_final, faltantes = construir_mosaico(carpeta_seleccionada, FILAS, COLUMNAS)
        if imagen_final is not None:
            total_celdas = FILAS * COLUMNAS
            print(f"[OK] Mosaico generado ({total_celdas - faltantes}/{total_celdas} cuadros reales).")
            guardar_en_imagenes(imagen_final, nombre_muestra)

            tecla = mostrar_vista_previa(imagen_final, nombre_muestra)
            muestras_procesadas.add(os.path.abspath(carpeta_seleccionada))

            if tecla == TECLA_ESC:
                print("\n[ESC] Ensamblaje interrumpido / ventana cerrada con ESC.")
                if not consultar_siguiente_accion(muestras_procesadas):
                    break
            elif tecla in (ord("o"), ord("O"), ord("n"), ord("N")):
                continue
            else:
                if not consultar_siguiente_accion(muestras_procesadas):
                    break
        else:
            muestras_procesadas.add(os.path.abspath(carpeta_seleccionada))
            if not consultar_siguiente_accion(muestras_procesadas):
                break

    cv2.destroyAllWindows()
    print("Proceso de ensamblaje finalizado.")


if __name__ == "__main__":
    main()

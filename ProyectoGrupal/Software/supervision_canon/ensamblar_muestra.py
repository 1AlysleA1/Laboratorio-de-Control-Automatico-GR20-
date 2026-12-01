"""
Arma el mosaico de una muestra escaneada con control_microscopio_canon.py.

A diferencia de pegar las fotos lado a lado, mide con correlación de fase
cuánto se corre la imagen entre fotos vecinas (las fotos se traslapan) y
coloca cada foto en su lugar; en los traslapes promedia.

"""
import argparse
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

# Factor de reducción interno para calcular desplazamientos rápido y sin ruido
ESCALA_ALINEACION = 0.5
# Margen máximo de corrección fina (en píxeles) respecto al paso nominal
TOLERANCIA_BUSQUEDA_PX = 45


def obtener_carpeta_imagenes_usuario():
    """
    Resuelve la carpeta principal de Imágenes del usuario en Windows
    y crea una subcarpeta dedicada para los mosaicos ensamblados.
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
#  CALIBRACIÓN DE ORIENTACIÓN Y ALINEAMIENTO REAL DE LA MATRIZ
# =====================================================================
def medir_desplazamiento_par(img_ref, img_mov):
    """
    Calcula cuánto hay que mover 'img_mov' (dx, dy en píxeles de imagen completa)
    para que coincida exactamente sobre 'img_ref' usando correlación de fase.
    """
    h, w = img_ref.shape[:2]
    nw, nh = int(w * ESCALA_ALINEACION), int(h * ESCALA_ALINEACION)

    g1 = cv2.cvtColor(cv2.resize(img_ref, (nw, nh)), cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(cv2.resize(img_mov, (nw, nh)), cv2.COLOR_BGR2GRAY)

    # Suavizado ligero para evitar falsos picos por ruido del sensor
    g1 = cv2.GaussianBlur(g1, (5, 5), 0).astype(np.float32)
    g2 = cv2.GaussianBlur(g2, (5, 5), 0).astype(np.float32)

    ventana = cv2.createHanningWindow((nw, nh), cv2.CV_32F)
    (sx, sy), resp = cv2.phaseCorrelate(g1, g2, ventana)

    # En phaseCorrelate, (sx, sy) es el desplazamiento de g2 respecto a g1;
    # para alinear g2 sobre el lienzo de g1, movemos g2 en (-sx, -sy).
    dx = -float(sx) / ESCALA_ALINEACION
    dy = -float(sy) / ESCALA_ALINEACION
    return dx, dy, float(resp)


def estimar_pasos_nominales(imagenes, filas=FILAS, columnas=COLUMNAS):
    """
    Analiza múltiples pares vecinos horizontales y verticales en el centro de la
    muestra (donde hay más textura) para deducir la dirección y paso real en píxeles
    de cada avance en X y cada avance en Y, sin importar si la cámara está invertida.
    """
    pasos_x = []
    pasos_y = []

    for y in range(filas):
        for x in range(columnas - 1):
            if (x, y) in imagenes and (x + 1, y) in imagenes:
                dx, dy, resp = medir_desplazamiento_par(imagenes[(x, y)], imagenes[(x + 1, y)])
                if resp > 0.15 and np.hypot(dx, dy) > 5.0:
                    pasos_x.append((dx, dy, resp))

    for y in range(filas - 1):
        for x in range(columnas):
            if (x, y) in imagenes and (x, y + 1) in imagenes:
                dx, dy, resp = medir_desplazamiento_par(imagenes[(x, y)], imagenes[(x, y + 1)])
                if resp > 0.15 and np.hypot(dx, dy) > 5.0:
                    pasos_y.append((dx, dy, resp))

    def mediana_robusta(lista_pasos, defecto):
        if not lista_pasos:
            return defecto
        lista_pasos.sort(key=lambda item: item[2], reverse=True)
        top = lista_pasos[:max(5, len(lista_pasos) // 2)]
        mx = float(np.median([p[0] for p in top]))
        my = float(np.median([p[1] for p in top]))
        return (mx, my)

    any_img = next(iter(imagenes.values()))
    h_def, w_def = any_img.shape[:2]
    step_x = mediana_robusta(pasos_x, (w_def * 0.25, 0.0))
    step_y = mediana_robusta(pasos_y, (0.0, h_def * 0.25))
    return step_x, step_y


def crear_mascara_suave(alto, ancho, img=None):
    """
    Crea una máscara de pesos pronunciada hacia el centro de cada cuadro
    y ponderada por la nitidez real de la imagen para evitar el efecto
    'doble exposición' (borrosidad) al mezclar zonas traslapadas.
    """
    wy = np.sin(np.linspace(0.02, np.pi - 0.02, alto)) ** 6
    wx = np.sin(np.linspace(0.02, np.pi - 0.02, ancho)) ** 6
    mascara = np.outer(wy, wx).astype(np.float32)

    if img is not None:
        gris = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        nitidez = max(1.0, float(cv2.Laplacian(gris, cv2.CV_64F).var()))
        # Prioriza fuertemente las capturas más nítidas en los traslapes
        mascara *= (nitidez ** 1.5)

    return mascara[:, :, np.newaxis]


def mejorar_nitidez_y_contraste(imagen):
    """
    Aplica realce adaptativo de micro-contraste (CLAHE en espacio LAB)
    y enfoque fino (Unsharp Mask) para que las estructuras de la muestra
    se distingan con máxima claridad sin alterar los colores.
    """
    # 1. Realce de micro-contraste en luminancia (canal L)
    lab = cv2.cvtColor(imagen, cv2.COLOR_BGR2LAB)
    l_chan, a_chan, b_chan = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.8, tileGridSize=(8, 8))
    l_mejorado = clahe.apply(l_chan)
    img_contrastada = cv2.cvtColor(cv2.merge([l_mejorado, a_chan, b_chan]), cv2.COLOR_LAB2BGR)

    # 2. Enfoque fino (Unsharp Mask) para resaltar bordes y texturas
    desenfoque = cv2.GaussianBlur(img_contrastada, (0, 0), sigmaX=1.4)
    img_nitida = cv2.addWeighted(img_contrastada, 1.45, desenfoque, -0.45, 0)
    return img_nitida


def construir_mosaico(carpeta_fotos, filas=FILAS, columnas=COLUMNAS):
    """
    Carga las fotos Foto(x,y).jpg, calcula la orientación y el traslape real de
    la cámara, alinea cada cuadro contra sus vecinos (x-1, y) y (x, y-1), y
    ensambla un mosaico continuo y ordenado sin repeticiones ni saltos.
    """
    imagenes = {}
    alto_celda, ancho_celda = None, None
    faltantes = 0

    for y in range(filas):
        for x in range(columnas):
            nombre_archivo = f"Foto({x},{y}).jpg"
            ruta = os.path.join(carpeta_fotos, nombre_archivo)
            img = cv2.imread(ruta)
            if img is None:
                print(f"[AVISO] Falta {nombre_archivo}.")
                faltantes += 1
                continue

            if alto_celda is None:
                alto_celda, ancho_celda = img.shape[:2]
            elif img.shape[:2] != (alto_celda, ancho_celda):
                img = cv2.resize(img, (ancho_celda, alto_celda), interpolation=cv2.INTER_AREA)

            imagenes[(x, y)] = img

    if not imagenes:
        print(f"[ERROR] No se encontraron imágenes válidas en: {carpeta_fotos}")
        return None, faltantes

    print(f"[INFO] Carpeta de origen: {carpeta_fotos}")
    print(f"[INFO] Resolución por cuadro: {ancho_celda}x{alto_celda}")
    print("[INFO] Calculando orientación real de cámara y traslape entre cuadros...")

    step_x, step_y = estimar_pasos_nominales(imagenes, filas, columnas)
    print(f"[INFO] Paso detectado por cuadro -> dX=({step_x[0]:.1f}, {step_x[1]:.1f}) px | dY=({step_y[0]:.1f}, {step_y[1]:.1f}) px")

    # 1. Calcular posiciones globales (px, py) de cada cuadro respecto a (0,0)
    posiciones = {}
    for y in range(filas):
        for x in range(columnas):
            if x == 0 and y == 0:
                posiciones[(0, 0)] = (0.0, 0.0)
                continue

            estimaciones = []
            # Predicción nominal pura (respaldo si el cuadro es fondo blanco sin textura)
            pos_nominal = (x * step_x[0] + y * step_y[0], x * step_x[1] + y * step_y[1])

            # Refinar contra vecino izquierdo (x - 1, y)
            if (x - 1, y) in posiciones:
                px_izq, py_izq = posiciones[(x - 1, y)]
                pred_x = px_izq + step_x[0]
                pred_y = py_izq + step_x[1]

                if (x - 1, y) in imagenes and (x, y) in imagenes:
                    dx, dy, resp = medir_desplazamiento_par(imagenes[(x - 1, y)], imagenes[(x, y)])
                    err = np.hypot(dx - step_x[0], dy - step_x[1])
                    if resp > 0.22 and err <= TOLERANCIA_BUSQUEDA_PX:
                        estimaciones.append((px_izq + dx, py_izq + dy, resp))
                    else:
                        estimaciones.append((pred_x, pred_y, 0.10))
                else:
                    estimaciones.append((pred_x, pred_y, 0.10))

            # Refinar contra vecino superior (x, y - 1)
            if (x, y - 1) in posiciones:
                px_sup, py_sup = posiciones[(x, y - 1)]
                pred_x = px_sup + step_y[0]
                pred_y = py_sup + step_y[1]

                if (x, y - 1) in imagenes and (x, y) in imagenes:
                    dx, dy, resp = medir_desplazamiento_par(imagenes[(x, y - 1)], imagenes[(x, y)])
                    err = np.hypot(dx - step_y[0], dy - step_y[1])
                    if resp > 0.22 and err <= TOLERANCIA_BUSQUEDA_PX:
                        estimaciones.append((px_sup + dx, py_sup + dy, resp))
                    else:
                        estimaciones.append((pred_x, pred_y, 0.10))
                else:
                    estimaciones.append((pred_x, pred_y, 0.10))

            if estimaciones:
                peso_total = sum(e[2] for e in estimaciones)
                pos_x = sum(e[0] * e[2] for e in estimaciones) / peso_total
                pos_y = sum(e[1] * e[2] for e in estimaciones) / peso_total
                # Suavizar ligeramente con la grilla nominal para evitar deriva acumulada
                posiciones[(x, y)] = (pos_x * 0.85 + pos_nominal[0] * 0.15,
                                      pos_y * 0.85 + pos_nominal[1] * 0.15)
            else:
                posiciones[(x, y)] = pos_nominal

    # 2. Determinar dimensiones exactas del lienzo final
    min_x = min(pos[0] for pos in posiciones.values())
    min_y = min(pos[1] for pos in posiciones.values())
    max_x = max(pos[0] + ancho_celda for pos in posiciones.values())
    max_y = max(pos[1] + alto_celda for pos in posiciones.values())

    lienzo_w = int(np.ceil(max_x - min_x)) + 2
    lienzo_h = int(np.ceil(max_y - min_y)) + 2

    print(f"[INFO] Tamaño del mosaico reconstruido: {lienzo_w}x{lienzo_h} px")

    acumulador = np.zeros((lienzo_h, lienzo_w, 3), dtype=np.float32)
    pesos = np.zeros((lienzo_h, lienzo_w, 1), dtype=np.float32)

    # 3. Fusionar todas las fotografías priorizando la captura más nítida en cada zona
    for (x, y), img in imagenes.items():
        px, py = posiciones[(x, y)]
        x0 = int(round(px - min_x))
        y0 = int(round(py - min_y))
        x1 = x0 + ancho_celda
        y1 = y0 + alto_celda

        mascara_celda = crear_mascara_suave(alto_celda, ancho_celda, img)
        acumulador[y0:y1, x0:x1] += img.astype(np.float32) * mascara_celda
        pesos[y0:y1, x0:x1] += mascara_celda

    # Normalizar por los pesos acumulados y aplicar realce final de nitidez
    pesos_seguros = np.maximum(pesos, 1e-5)
    imagen_cruda = np.clip(acumulador / pesos_seguros, 0, 255).astype(np.uint8)
    imagen_final = mejorar_nitidez_y_contraste(imagen_cruda)

    return imagen_final, faltantes


def guardar_en_imagenes(imagen_final, nombre_muestra):
    carpeta_imagenes = obtener_carpeta_imagenes_usuario()
    nombre_salida = f"{nombre_muestra}_Completa.jpg"
    ruta_guardado = os.path.join(carpeta_imagenes, nombre_salida)

    # Guardar con calidad máxima (98%) para evitar artefactos de compresión JPEG
    exito = cv2.imwrite(ruta_guardado, imagen_final, [cv2.IMWRITE_JPEG_QUALITY, 98])
    if exito:
        print(f"[OK] Imagen guardada en Imágenes: {ruta_guardado}")
        return ruta_guardado

    print(f"[ERROR] No se pudo guardar la imagen en: {ruta_guardado}")
    return None


# =====================================================================
#  VISUALIZACIÓN INTERACTIVA Y CONTROLES DE TECLADO
# =====================================================================
def mostrar_vista_previa(imagen_final, nombre_muestra):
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
        description="Ensambla y alinea matrices 10x10 generadas por control_microscopio_canon.py."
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
        ruta_inicial = None

        if carpeta_seleccionada is None:
            print("[INFO] No hay carpetas de muestras disponibles para ensamblar.")
            break

        nombre_muestra = os.path.basename(carpeta_seleccionada.rstrip("\\/")) or "Muestra"
        print(f"\n=== INICIANDO ENSAMBLAJE ALINEADO: {nombre_muestra} ===")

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
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

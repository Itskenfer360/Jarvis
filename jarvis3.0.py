"""Asistente de voz Jarvis con registro de telemetría en CSV y análisis gráfico.

Proyecto de Fundamentos de Informática (SE06).
Escucha mediante palabra clave ('jarvis'), ejecuta comandos por voz, registra
métricas de uso en un fichero CSV y genera gráficas estadísticas con Matplotlib.
"""

import datetime
import os
import time
import unicodedata
import webbrowser

import matplotlib.pyplot as plt
import pyttsx3
import speech_recognition as sr

# =====================
# CONFIGURACIÓN GLOBAL
# =====================
WAKE_WORD = "jarvis"
RUTA_CSV = "registro_jarvis.csv"
RUTA_GRAFICA = "grafica_jarvis.png"
URL_REPO = "https://github.com/Itskenfer360/Jarvis"
URL_CODIGO = "https://github.com/Itskenfer360/Jarvis/blob/main/jarvis3.0.py"

SITIOS_WEB = {
    "google": ("Google", "https://www.google.com"),
    "youtube": ("YouTube", "https://www.youtube.com"),
}

# Inicialización global de voz y reconocedor
ENGINE = pyttsx3.init()
ENGINE.setProperty("rate", 170)
RECONOCEDOR = sr.Recognizer()


# =====================
# UTILIDADES DE VOZ Y TEXTO
# =====================
def normalizar(texto: str) -> str:
    """Convierte el texto a minúsculas y elimina tildes para evitar fallos."""
    texto = texto.lower().strip()
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn")


def hablar(texto: str) -> None:
    """Imprime un mensaje por consola y lo reproduce mediante síntesis de voz."""
    print(f"Jarvis: {texto}")
    ENGINE.say(texto)
    ENGINE.runAndWait()


def calibrar_microfono(duracion: float = 1.0) -> None:
    """Calibra el ruido ambiente del micrófono una sola vez al iniciar."""
    with sr.Microphone() as source:
        print("Calibrando ruido ambiente...")
        RECONOCEDOR.adjust_for_ambient_noise(source, duration=duracion)


def escuchar(timeout: int = 6, phrase_time_limit: int = 7) -> str:
    """Escucha por el micrófono y devuelve el texto reconocido y normalizado."""
    with sr.Microphone() as source:
        try:
            audio = RECONOCEDOR.listen(
                source, timeout=timeout, phrase_time_limit=phrase_time_limit
            )
            texto = RECONOCEDOR.recognize_google(audio, language="es-ES")
            print(f"Tú: {texto}")
            return normalizar(texto)
        except sr.WaitTimeoutError:
            return ""
        except sr.UnknownValueError:
            return ""
        except sr.RequestError:
            hablar("No tengo conexión con el servicio de reconocimiento.")
            return ""


# =====================
# GESTIÓN DE CSV Y ANÁLISIS DE DATOS
# =====================
def registrar_evento_csv(
    comando: str, tiempo_s: float, exito: bool, ruta: str = RUTA_CSV
) -> None:
    """Guarda una interacción de voz como una nueva línea en el fichero CSV."""
    archivo_existe = os.path.exists(ruta)
    fecha_hora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    # Se limpian comas para no romper el formato CSV
    comando_limpio = comando.replace(",", " ")
    estado = "OK" if exito else "ERROR"

    with open(ruta, "a", encoding="utf-8") as archivo:
        if not archivo_existe:
            archivo.write("fecha_hora,comando,tiempo_respuesta_s,estado\n")
        archivo.write(f"{fecha_hora},{comando_limpio},{tiempo_s:.4f},{estado}\n")


def leer_registro_csv(ruta: str = RUTA_CSV) -> list:
    """Lee el CSV de interacciones y devuelve una lista de tuplas válidas.

    Controla errores si el fichero no existe o contiene líneas mal formadas.
    """
    registros = []
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            lineas = archivo.readlines()
    except FileNotFoundError:
        print(f"[Aviso] No se encontró el fichero '{ruta}'.")
        return registros

    # Saltamos la cabecera (índice 0) y validamos cada línea de datos
    for num_linea, linea in enumerate(lineas[1:], start=2):
        partes = linea.strip().split(",")
        if len(partes) != 4:
            print(f"[Aviso] Línea {num_linea} mal formada (columnas incorrectas).")
            continue

        fecha_hora, comando, tiempo_str, estado = partes
        try:
            tiempo_s = float(tiempo_str)
            if tiempo_s < 0:
                raise ValueError("Tiempo negativo no válido.")
            registros.append((fecha_hora, comando, tiempo_s, estado))
        except ValueError:
            print(f"[Aviso] Línea {num_linea} ignorada: tiempo '{tiempo_str}' inválido.")

    return registros


def calcular_estadisticas(registros: list) -> dict:
    """Calcula métricas de rendimiento y frecuencia a partir de los registros."""
    total = len(registros)
    try:
        tiempos = [reg[2] for reg in registros]
        exitos = sum(1 for reg in registros if reg[3] == "OK")
        tiempo_medio = sum(tiempos) / total
        tasa_exito = (exitos / total) * 100
    except ZeroDivisionError:
        return {
            "total": 0,
            "tiempo_medio": 0.0,
            "tasa_exito": 0.0,
            "frecuencias": {},
        }

    frecuencias = {}
    for _, comando, _, _ in registros:
        frecuencias[comando] = frecuencias.get(comando, 0) + 1

    return {
        "total": total,
        "tiempo_medio": tiempo_medio,
        "tasa_exito": tasa_exito,
        "frecuencias": frecuencias,
    }


def generar_grafica(registros: list, ruta_salida: str = RUTA_GRAFICA) -> bool:
    """Genera y guarda una gráfica con la evolución de los tiempos de respuesta."""
    stats = calcular_estadisticas(registros)
    if stats["total"] == 0:
        hablar("No hay datos suficientes en el registro para generar la gráfica.")
        return False

    interacciones = list(range(1, stats["total"] + 1))
    tiempos = [reg[2] for reg in registros]
    media = stats["tiempo_medio"]

    plt.figure(figsize=(9, 5))
    plt.plot(
        interacciones,
        tiempos,
        marker="o",
        linestyle="-",
        color="#1f77b4",
        label="Tiempo de respuesta por comando",
    )
    plt.axhline(
        media,
        color="#d62728",
        linestyle="--",
        label=f"Media ({media:.3f} s)",
    )

    plt.title("Rendimiento del Asistente de Voz Jarvis")
    plt.xlabel("Número de interacción (unidades)")
    plt.ylabel("Tiempo de respuesta (s)")
    plt.xticks(interacciones)
    plt.grid(True, linestyle=":", alpha=0.6)
    plt.legend()
    plt.tight_layout()

    # Guardar antes de mostrar para evitar exportar una imagen en blanco
    plt.savefig(ruta_salida, dpi=300)
    plt.show()
    return True


# =====================
# PROCESAMIENTO DE COMANDOS
# =====================
def procesar_comando(cmd: str) -> tuple:
    """Ejecuta la acción asociada al comando de voz.

    Devuelve una tupla (seguir_activo, comando_reconocido).
    """
    if "hora" in cmd:
        hora_actual = datetime.datetime.now().strftime("%H:%M")
        hablar(f"Son las {hora_actual}.")
        return True, True

    if "abre" in cmd:
        for clave, (nombre, url) in SITIOS_WEB.items():
            if clave in cmd:
                hablar(f"Abriendo {nombre}.")
                webbrowser.open(url)
                return True, True

    if "como estas" in cmd:
        hablar("Funcionando correctamente y listo para ayudarte.")
        return True, True

    if "abre el repositorio" in cmd:
        hablar("Abriendo mi repositorio en GitHub.")
        webbrowser.open(URL_REPO)
        return True, True

    if "muestrame tu codigo" in cmd or "ver tu codigo" in cmd:
        hablar("Te muestro mi código fuente en GitHub.")
        webbrowser.open(URL_CODIGO)
        return True, True

    if "estadisticas" in cmd or "grafica" in cmd or "analiza" in cmd:
        registros = leer_registro_csv()
        stats = calcular_estadisticas(registros)
        if stats["total"] == 0:
            hablar("Todavía no hay registros válidos para analizar.")
            return True, False

        hablar(
            f"He analizado {stats['total']} comandos, con una tasa de éxito del "
            f"{stats['tasa_exito']:.1f} por ciento y un tiempo medio de "
            f"{stats['tiempo_medio']:.2f} segundos. Mostrando gráfica."
        )
        generar_grafica(registros)
        return True, True

    if "apaga" in cmd or "salir" in cmd:
        hablar("Apagando sistema. Hasta luego.")
        return False, True

    hablar("No entiendo el comando.")
    return True, False


# =====================
# BUCLE PRINCIPAL
# =====================
def main() -> None:
    """Punto de entrada del asistente: calibra el micrófono y escucha en bucle."""
    calibrar_microfono()
    hablar("Sistema Jarvis iniciado. Di mi nombre cuando me necesites.")

    activo = True
    while activo:
        texto = escuchar()
        if not texto:
            continue

        # Activación en dos pasos mediante palabra clave
        if texto == WAKE_WORD or texto.startswith(WAKE_WORD):
            hablar("Te escucho.")
            comando = escuchar()

            if not comando:
                hablar("No he escuchado ningún comando.")
                continue

            inicio = time.perf_counter()
            activo, exito = procesar_comando(comando)
            duracion = time.perf_counter() - inicio

            registrar_evento_csv(comando, duracion, exito)


if __name__ == "__main__":
    main()

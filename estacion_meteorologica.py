"""Estacion meteorologica basada en la API publica de Open-Meteo."""

import requests
import matplotlib.pyplot as plt


# Constantes de configuracion y datos de partida
URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
URL_PREVISION = "https://api.open-meteo.com/v1/forecast"

CIUDADES_INICIALES = [
    "Santiago de Compostela",
    "Madrid",
    "Barcelona",
    "Sevilla",
    "Bilbao",
]

DIAS_PREVISION = 7
MAX_CIUDADES = 8

DESCRIPCION_TIEMPO = {
    0: "Despejado",
    1: "Mayormente despejado",
    2: "Parcialmente nuboso",
    3: "Nublado",
    45: "Niebla",
    51: "Llovizna",
    61: "Lluvia débil",
    63: "Lluvia moderada",
    65: "Lluvia fuerte",
    80: "Chubascos",
    95: "Tormenta",
}


def normalizar_ciudades(texto):
    """Limpia y deduplica nombres de ciudades separados por comas.

    Parametros:
        texto (str): Cadena introducida por el usuario.

    Retorna:
        list[str]: Lista de nombres en minusculas, sin vacios ni repetidos.
    """
    limpias = []
    for parte in texto.split(","):
        nombre = parte.strip().lower()
        if nombre and nombre not in limpias:
            limpias.append(nombre)
    return limpias
def buscar_ciudad(nombre):
    """Busca una ciudad en el servicio de geocodificacion de Open-Meteo.

    Parametros:
        nombre (str): Nombre de la ciudad a localizar.

    Retorna:
        dict | None: Primer diccionario de resultados o None si falla/no existe.
    """
    parametros = {
        "name": nombre,
        "count": 1,
        "language": "es",
    }
    try:
        respuesta = requests.get(URL_GEOCODING, params=parametros, timeout=10)
    except requests.exceptions.RequestException:
        return None

    if respuesta.status_code != 200:
        return None

    datos = respuesta.json()
    resultados = datos.get("results")
    if not resultados:
        return None

    return resultados[0]


def descargar_prevision(latitud, longitud):
    """Descarga la prevision diaria de varios dias para unas coordenadas.

    Parametros:
        latitud (float): Latitud de la ubicacion.
        longitud (float): Longitud de la ubicacion.

    Retorna:
        dict | None: Diccionario JSON de la respuesta o None si falla.
    """
    parametros = {
        "latitude": latitud,
        "longitude": longitud,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
        "forecast_days": DIAS_PREVISION,
    }
    try:
        respuesta = requests.get(URL_PREVISION, params=parametros, timeout=10)
    except requests.exceptions.RequestException:
        return None

    if respuesta.status_code != 200:
        return None

    return respuesta.json()
def formatear_fecha(fecha_iso):
    """Convierte una fecha 'AAAA-MM-DD' a 'DD/MM/AAAA' sin usar datetime.

    Parametros:
        fecha_iso (str): Fecha en formato ISO.

    Retorna:
        str: Fecha formateada como dia/mes/anio.
    """
    partes = fecha_iso.split("-")
    return partes[2] + "/" + partes[1] + "/" + partes[0]


def construir_ficha(ciudad, prevision):
    """Construye una ficha estructurada a partir de los datos de geocoding y prevision.

    Parametros:
        ciudad (dict): Diccionario devuelto por buscar_ciudad.
        prevision (dict): Diccionario devuelto por descargar_prevision.

    Retorna:
        dict: Ficha con metadatos de la ciudad y lista de dias.
    """
    latitud = round(ciudad["latitude"], 2)
    longitud = round(ciudad["longitude"], 2)

    diario = prevision["daily"]
    fechas = diario["time"]
    codigos = diario["weather_code"]
    maximos = diario["temperature_2m_max"]
    minimos = diario["temperature_2m_min"]
    lluvias = diario["precipitation_sum"]

    dias = []
    for i in range(len(fechas)):
        codigo = codigos[i]
        registro_dia = {
            "fecha": formatear_fecha(fechas[i]),
            "tmax": maximos[i],
            "tmin": minimos[i],
            "lluvia": lluvias[i],
            "tiempo": DESCRIPCION_TIEMPO.get(codigo, "Sin descripción"),
        }
        dias.append(registro_dia)

    return {
        "nombre": ciudad["name"],
        "pais": ciudad.get("country", "Desconocido"),
        "region": ciudad.get("admin1", ""),
        "coordenadas": (latitud, longitud),
        "dias": dias,
    }

def temperatura_media(ficha):
    """Calcula la temperatura media semanal de una ficha redondeada a 1 decimal.

    Parametros:
        ficha (dict): Ficha de la ciudad.

    Retorna:
        float: Temperatura media semanal.
    """
    suma_medias = 0.0
    dias = ficha["dias"]
    for dia in dias:
        media_dia = (dia["tmax"] + dia["tmin"]) / 2
        suma_medias += media_dia
    return round(suma_medias / len(dias), 1)


def extremos_semana(ficha):
    """Devuelve la temperatura minima y maxima de toda la semana.

    Parametros:
        ficha (dict): Ficha de la ciudad.

    Retorna:
        tuple[float, float]: Tupla (minima, maxima).
    """
    dias = ficha["dias"]
    minima = dias[0]["tmin"]
    maxima = dias[0]["tmax"]

    for dia in dias:
        if dia["tmin"] < minima:
            minima = dia["tmin"]
        if dia["tmax"] > maxima:
            maxima = dia["tmax"]

    return (minima, maxima)


def lluvia_total(ficha):
    """Suma la lluvia acumulada en la semana redondeada a 1 decimal.

    Parametros:
        ficha (dict): Ficha de la ciudad.

    Retorna:
        float: Total de lluvia en milimetros.
    """
    total = 0.0
    for dia in ficha["dias"]:
        total += dia["lluvia"]
    return round(total, 1)


def dia_mas_lluvioso(ficha):
    """Obtiene la fecha y la cantidad de lluvia del dia mas lluvioso.

    Parametros:
        ficha (dict): Ficha de la ciudad.

    Retorna:
        tuple[str, float]: Tupla (fecha, lluvia).
    """
    dias = ficha["dias"]
    mejor_fecha = dias[0]["fecha"]
    mayor_lluvia = dias[0]["lluvia"]

    for dia in dias:
        if dia["lluvia"] > mayor_lluvia:
            mayor_lluvia = dia["lluvia"]
            mejor_fecha = dia["fecha"]

    return (mejor_fecha, mayor_lluvia)
def agrupar_por_tiempo(ficha):
    """Agrupa las fechas de una ficha segun la descripcion del tiempo.

    Parametros:
        ficha (dict): Ficha de la ciudad.

    Retorna:
        dict[str, list[str]]: Diccionario descripcion -> lista de fechas.
    """
    grupos = {}
    for dia in ficha["dias"]:
        descripcion = dia["tiempo"]
        if descripcion not in grupos:
            grupos[descripcion] = []
        grupos[descripcion].append(dia["fecha"])
    return grupos


def ranking(ciudades):
    """Ordena una lista de fichas de mayor a menor temperatura media sin mutarla.

    Parametros:
        ciudades (list[dict]): Lista de fichas.

    Retorna:
        list[dict]: Nueva lista ordenada.
    """
    return sorted(ciudades, key=temperatura_media, reverse=True)


def buscar_dias(ficha, texto):
    """Busca dias cuya descripcion contenga un texto (sin distinguir mayusculas).

    Parametros:
        ficha (dict): Ficha de la ciudad.
        texto (str): Fragmento a buscar.

    Retorna:
        tuple[bool, list[dict]]: (hay_resultados, lista_de_dias).
    """
    patron = texto.strip().lower()
    coincidencias = []

    if patron:
        for dia in ficha["dias"]:
            if patron in dia["tiempo"].lower():
                coincidencias.append(dia)

    return (len(coincidencias) > 0, coincidencias)



if __name__ == "__main__":
    entrada_extra = input("Ciudades adicionales separadas por comas (o vacio): ")
    extras = normalizar_ciudades(entrada_extra)

    nombres_a_consultar = []
    for ciudad_inicial in CIUDADES_INICIALES:
        if ciudad_inicial.lower() not in nombres_a_consultar:
            nombres_a_consultar.append(ciudad_inicial)

    for ciudad_extra in extras:
        ya_existe = False
        for existente in nombres_a_consultar:
            if existente.lower() == ciudad_extra:
                ya_existe = True
                break
        if not ya_existe:
            nombres_a_consultar.append(ciudad_extra)

    nombres_a_consultar = nombres_a_consultar[:MAX_CIUDADES]

    # Obtencion de datos de cada ciudad (una sola consulta por ciudad)
    ciudades = []
    no_encontradas = []

    for nombre_ciudad in nombres_a_consultar:
        datos_ciudad = buscar_ciudad(nombre_ciudad)
        if datos_ciudad is None:
            no_encontradas.append(nombre_ciudad)
            continue

        datos_prevision = descargar_prevision(
            datos_ciudad["latitude"],
            datos_ciudad["longitude"],
        )
        if datos_prevision is None or "daily" not in datos_prevision:
            no_encontradas.append(nombre_ciudad)
            continue

        ficha = construir_ficha(datos_ciudad, datos_prevision)
        ciudades.append(ficha)

    print("Fichas obtenidas:", len(ciudades), "| No encontradas:", no_encontradas)

    
    

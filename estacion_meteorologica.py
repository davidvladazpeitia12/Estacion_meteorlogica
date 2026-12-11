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


if __name__ == "__main__":
    entrada_extra = input("Ciudades adicionales separadas por comas (o vacio): ")
    extras = normalizar_ciudades(entrada_extra)

    # Combinamos ciudades iniciales y adicionales evitando duplicados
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
    print("Ciudades a consultar:", nombres_a_consultar)

# Aviónica — código del libro

Código de *Aviónica*: Sensores, buses, sistemas y certificación, con laboratorios y tutor de IA, de M López Palma y Javier Gago. Licencia MIT (archivo [LICENSE](LICENSE)).

## Qué hay
- **avionica/**: el paquete Python del libro.
- **calculos/**: las cifras del libro: cada `capNN.py` calcula los números que el texto imprime (el libro no pone a mano ninguna cifra calculada).
- **datos/**: los datos de ejemplo (sintéticos salvo que el archivo diga otra cosa).
- **ejercicios/**: el código de las soluciones de los ejercicios.
- **figuras/**: los programas que dibujan las figuras.
- **ia/**: el kit de IA de cada capítulo: instrucciones, tarjetas y catálogos de errores típicos (`ia/errores/`, borrador pendiente de revisión de los autores).
- **laboratorios/**: los laboratorios de cada capítulo.
- **proyecto24/**: el proyecto final del libro.
- **resultados/**: las salidas de referencia de los programas.
- **tests/**: las pruebas automáticas (`pytest`).

## Empezar
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest -q tests
```
Cada capítulo del libro dice qué programa de este repositorio usa y con qué orden se ejecuta. Las erratas y las actualizaciones se publican aquí.

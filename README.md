# Arma al pingüino

[Prueba la carrera con tu foto](https://obeskay.github.io/arma-al-pinguino/)

Elige una imagen de hasta 20 MB o juega con el pingüino. Cambia el número de piezas y activa los giros para romper la regla que recibieron los programas. Toca el resultado para inspeccionarlo.

## Qué compite

Cada modelo escribió una función de Python para reconstruir una foto cuadrada sin conocer la imagen original. Aquí se ejecutan esos programas en tu navegador con Pyodide y NumPy. No se hacen llamadas a modelos ni se necesita una clave. La página descarga el motor y la tipografía de jsDelivr. Tus fotos no salen de tu dispositivo.

| Programa | Modelo que lo escribió | Adaptación web |
| --- | --- | --- |
| [ChatGPT](solvers/chatgpt.py) | GPT-6.3 Astra | Interrumpe un reinicio que repetiría el mismo estado. |
| [Claude](solvers/claude.py) | Opus 5.6 | Sin cambios de algoritmo. |
| [DeepSeek](solvers/deepseek.py) | V4.1 Flash 1214 | Se quitaron dos importaciones de SciPy sin uso. |

El [encargo original](prompt.txt) pide ordenar piezas sin rotación. Si se voltea la mitad, esas piezas no pueden quedar derechas. El marcador cuenta posición y orientación exactas, incluso donde varios cuadros parecen idénticos. Si un programa se atora, conserva su tablero mezclado y los demás pueden ganar.

Todos reciben la misma mezcla de cuadros RGB de 96 × 96. Corren por turnos, rotando el orden inicial. Se mide únicamente la llamada a cada función tras calentar el motor. La repetición adapta la duración a la pantalla. Gana el mayor número de aciertos y el tiempo desempata. El resultado de una ronda depende de la foto, la mezcla y tu equipo. No mide la velocidad de los servicios de IA. En el reel se usó Python nativo. Aquí el límite es de 100 piezas para acotar el uso de memoria en teléfonos.

## Ejecución local

Desde la carpeta del proyecto ejecuta `python3 -m http.server 8000 --bind 127.0.0.1` y abre http://127.0.0.1:8000/. Se requiere conexión para cargar las dependencias externas.

Para probar el motor con Node 22 o superior ejecuta `npm install --ignore-scripts --no-save pyodide@0.29.3` y después `node tests/worker.mjs`. La prueba comprueba una imagen de gradiente, una entrada plana y la recuperación del motor.

## Licencia

El código se distribuye bajo [MIT](LICENSE). La imagen pinguino.png y la identidad de Taquero Programador quedan fuera de esa licencia. Para reutilizar la aplicación con tu propia identidad sustituye la imagen y las marcas.

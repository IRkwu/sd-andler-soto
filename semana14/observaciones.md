# Semana 14, observaciones del laboratorio (Guía N°6)

Equipo andler-soto  Dominio Geolocalización Fecha 27-11-2026

Integrantes Elias Soto - Alvaro Andler

## Paso 2. Filtrado por tópico con el dominio propio

Claves de ruteo de nuestro dominio, con la forma `<dominio>.<operacion>.<objeto>`

| Suscriptor | Claves de enlace (CLAVES) | Cola (temporal o durable) |
|---|---|---|
| auditoria | `#` | durable, `auditoria` |
| posiciones | `*.posicion.*` | temporal |
| moto1 | `geolocalizacion.*.moto1` | temporal |

Antes de publicar, anoten qué suscriptor creen que recibe cada evento (sí o no). Después anoten lo que vieron.

| Clave publicada | auditoria (predicción / visto) | posiciones (predicción / visto) | moto1 (predicción / visto) |
|---|---|---|---|
| geolocalizacion.posicion.moto1 | Sí / Sí | Sí / Sí | Sí / Sí |
| geolocalizacion.posicion.moto2 | Sí / Sí | Sí / Sí | No / No |
| geolocalizacion.donde.moto1 | Sí / Sí | No / No | Sí / Sí |
| geolocalizacion.donde.moto2 | Sí / Sí | No / No | No / No |

Evento publicado cuando nadie estaba suscrito. ¿Qué mostró `evento.py` y por qué?
El publicador informó que nadie estaba suscrito a la clave geolocalizacion.posicion.moto1, por lo que el broker descartó el evento. Esto ocurrió porque no existían colas enlazadas al exchange que coincidieran con la clave de enrutamiento. Se registraron 0 eventos entregados y 1 descartado.
>



## Paso 3. Falla provocada, suscriptores apagados

Publicamos 3 eventos con los dos suscriptores detenidos.

| Suscriptor | Tipo de cola | Eventos recibidos al volver |
|---|---|---|
| auditoria | durable | 3 |
| posiciones | temporal | 0 |

Expliquen la diferencia usando las palabras transiente y persistente (Tanenbaum, cap. 4).

> La comunicación persistente permite conservar los mensajes mientras el suscriptor está desconectado. Esto se comprobó con auditoria, que recuperó los tres eventos al volver a conectarse. En cambio, en la comunicación transiente, la cola temporal se elimina cuando el suscriptor se desconecta. Por esta razón, posiciones no recuperó ninguno de los eventos publicados durante su ausencia.


## Paso 4. Flujo continuo, línea base

| Escenario | Recibidas | Perdidas | Latencia media (ms) | Latencia p95 (ms) | Jitter final (ms) |
|---|---|---|---|---|---|
| base | 600 | 0 | 0.9 | 1.2 | 0.2 |


## Paso 5. Falla provocada en el flujo, monitor pausado 5 segundos

| Escenario | FRESCURA_MS | Recibidas | Perdidas | Latencia media (ms) | Latencia p95 (ms) | Latencia máx (ms) | Jitter máx (ms) |
|---|---|---|---|---|---|---|---|
| pausa | 0 | 600 | 0 | 459.0 | 3758.9 | 5200.4 | 325.1 |
| pausa_frescura | 500 | 506 | 94 | 15.9 | 1.2 | 5211.4 | 602.2 |

¿Por qué la latencia máxima casi no cambia entre los dos escenarios, aunque la media y el p95 bajan mucho?

> La latencia máxima es similar porque en ambos escenarios el monitor permanece congelado durante aproximadamente cinco segundos. Al aplicar un límite de frescura de 500 ms, se descartan las lecturas antiguas, reduciendo considerablemente la latencia media y el p95. Sin embargo, la latencia máxima registrada sigue reflejando el retraso provocado por la pausa.

## Preguntas de cierre

1. En nuestro dominio, ¿qué datos se comportan como mensajes (cada uno importa) y cuáles como flujo (solo importa el más reciente)? Den un ejemplo de cada uno.

> Los registros históricos de ubicación de los vehículos se comportan como mensajes, ya que cada registro puede ser importante para reconstruir un recorrido. En cambio, las actualizaciones de posición en tiempo real se comportan como un flujo, debido a que interesa conocer principalmente la ubicación más reciente del vehículo.

2. Si mañana se agrega un nuevo consumidor de nuestros eventos, ¿qué hay que cambiar en el publicador? Justifiquen con el desacoplamiento de pub/sub.

> No es necesario modificar el publicador, debido a que el mecanismo pub/sub permite desacoplar al publicador de los suscriptores. El nuevo consumidor solamente debe crear su cola y enlazarla al exchange mediante las claves correspondientes a los eventos que necesita recibir.

3. ¿Qué parte de este laboratorio van a usar en la presentación del 4 de diciembre?

> Utilizaremos RabbitMQ para demostrar la publicación y suscripción de eventos de geolocalización mediante tópicos, mostrando el filtrado de mensajes y el comportamiento de las colas temporales y durables frente a la caída de un suscriptor.

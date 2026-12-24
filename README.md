# Avisame

**Te escribe por Telegram cuando pasa algo que te importa.** Un producto que buscás aparece o baja de verdad, un juego de Steam llega a tu precio, o se acerca un final o un feriado largo. No necesita servidor, no se paga y anda con tu computadora apagada.

*English: a personal alert bot for Argentina. It watches online stores, Steam prices and dates, and messages you on Telegram only when something changes. Runs on GitHub Actions, with no server and no dependencies.*

```
🛒 Productos
• Auriculares Bluetooth Sony: $30.000 en Jumbo
  Bajó 25 %. En los últimos 20 días costaba $40.000. La tienda anuncia 70 %.

🎮 Juegos
• Hollow Knight: Silksong está a USD 5,24
  Está 25 % más barato: antes USD 6,99.

📅 Fechas
• Carnaval
  Faltan 7 días: 4 días seguidos, del sábado 6 de febrero al martes 9 de febrero.
```

## Por qué existe

El precio tachado de las tiendas no siempre dice la verdad: encontré auriculares de $49.999 con un "precio de lista" de $4.132.149. Avisame no mira ese número. Anota lo que cuesta cada producto en cada revisión y compara contra eso.

## Qué hace

- **Descuentos reales.** Compara con el precio habitual de los últimos 60 días. Si lo suben una semana para después "rebajarlo", no cae.
- **No molesta.** Avisa una sola vez por cada cosa, no escribe de madrugada y no confunde un molde *para* freidora con una freidora.
- **Sigue si algo se cae.** Cada tienda falla por separado. Si una lleva un día sin responder, te lo dice.
- **Tu lista es privada.** Vive en tu propio repositorio, y el registro no muestra qué buscás.

Tiendas: Carrefour, Jumbo, OnCity, Naldo, Easy y Farmacity. Frávega también, pero solo si lo corrés en tu computadora: rechaza los pedidos que salen de GitHub.

## Probarlo sin Telegram

Necesitás [Python](https://www.python.org/downloads/) 3.11 o más nuevo. No hay que instalar nada más.

**En Windows:** doble clic en `Probar.bat`. La primera vez crea `avisos.toml`, que es tu lista: abrila con el Bloc de notas, cambiala y volvé a probar.

**En cualquier sistema:**

```
python -m avisame plantilla/avisos.toml --mostrar
```

## Dejarlo andando

1. **Creá tu bot.** En Telegram, escribile `/newbot` a [@BotFather](https://t.me/BotFather). Te va a dar una clave. Después mandale "hola" a tu bot nuevo.
2. **Creá un repositorio privado** en GitHub y copiá adentro lo que hay en [`plantilla`](plantilla): `avisos.toml` y `.github/workflows/avisar.yml`.
3. **Guardá la clave** en *Settings → Secrets and variables → Actions*, con el nombre `TELEGRAM_CLAVE`.
4. **Buscá tu número.** En *Actions → Avisar → Run workflow*, corrélo una vez. Va a fallar a propósito y mostrar tu número: guardalo igual que la clave, como `TELEGRAM_CHAT`.
5. **Corrélo de nuevo.** Te tiene que llegar el primer resumen.

Desde ahí revisa seis veces por día, y también cada vez que cambiás tu lista. Usa cerca del 10 % de los minutos gratis que da GitHub por mes.

> La clave del bot es como una contraseña: va solo en *Secrets*, nunca en un archivo.

## La lista

```toml
[[productos]]
busco = "freidora de aire"
hasta = 150000
desde = 50000            # saca moldes y repuestos
sin = ["usada"]

[[juegos]]
nombre = "Elden Ring"    # sin «hasta», avisa ante cualquier descuento

[[fechas]]
que = "Final de Redes"
cuando = "20/02/2027"
```

La [plantilla](plantilla/avisos.toml) explica todas las opciones. Si algo está mal escrito, el mensaje dice qué línea mirar.

## Límites

- Los avisos pueden demorarse: GitHub no garantiza la hora exacta.
- Las tiendas no ofrecen estas consultas para terceros y pueden cambiarlas o cerrarlas.
- El precio de Steam es el que publica la tienda en dólares, sin sumar impuestos locales.
- Los primeros días tiene poco historial para saber cuál es el precio habitual.
- Mira hasta 200 resultados por búsqueda y tienda, desde el más barato.

## Cómo está hecho

Python sin dependencias. Cada revisión lee la lista, consulta las APIs, compara con lo que recuerda y manda lo nuevo. La memoria es un archivo JSON en una rama aparte de tu repositorio, siempre con un solo commit. Las decisiones están en [docs/diseno.md](docs/diseno.md).

```
pip install -e .[dev]
pytest
```

## Licencia

[MIT](LICENSE)

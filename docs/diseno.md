# Diseño de Avisame

**Para qué:** recibir un mensaje de Telegram cuando aparece o baja de precio algo que buscás, cuando un juego de Steam se abarata o cuando se acerca una fecha. Sin servidor, sin pagar y sin tener que acordarse de mirar.

## Opciones que se consideraron

| Opción | En contra |
|---|---|
| **Tarea programada en GitHub (elegida)** | Los mensajes pueden llegar con demora |
| Programa en la propia computadora | No avisa si está apagada |
| Servidor propio | Hay que pagarlo y cuidarlo |

El programa vive en un repositorio público. La lista de cada persona vive en uno privado, que lo usa como acción. Así las búsquedas no quedan a la vista, y no aplica la pausa de 60 días, que es solo para repositorios públicos.

## Reglas

**Productos.** Se buscan en tiendas que usan VTEX, que comparten la misma forma de consultar el catálogo.
- El nombre tiene que contener todas las palabras buscadas, sin importar tildes, plural ni género.
- Si lo buscado aparece recién después de «para», es un accesorio y no cuenta: «molde para freidora» no es una freidora. Para buscar accesorios, se escribe «para» en la búsqueda.
- La primera vez manda un resumen. Después avisa solo por lo nuevo y por lo que baja.
- **Descuento real:** compara contra el precio habitual, que es la mediana de los últimos 60 días vistos por el programa. El precio tachado de la tienda no se usa para decidir.
- No repite una baja, salvo que el precio baje otro 5 %.
- Precio 0 significa que no hay stock.

**Juegos.** Avisa si el precio de Steam llega al tope puesto o, sin tope, ante cualquier descuento.

**Fechas.** Avisa 7 días y 1 día antes. Si una corrida se perdió, avisa en la siguiente con los días que realmente faltan. Los feriados pegados a un fin de semana se avisan juntos.

**Fallas.** Cada tienda y cada API falla por separado. Avisa una sola vez, cuando lleva un día entero sin responder.

**Envío.** La memoria se guarda después de enviar. Si Telegram falla, se reintenta en la próxima corrida: puede haber un aviso repetido, pero no uno perdido.

## Afuera por ahora

Página web, usuarios, IA, clima, dólar, Mercado Libre (rechaza la búsqueda sin clave) y Facebook Marketplace (sus reglas prohíben recolectar datos con programas).

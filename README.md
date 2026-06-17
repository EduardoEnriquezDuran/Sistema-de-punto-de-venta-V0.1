# Sistema de Punto de Venta (POS)

Programa de escritorio en Python con interfaz gráfica para realizar ventas
escaneando código de barras, pensado para un negocio formal: control de
inventario, clientes, caja, reportes y usuarios.

## Funciones incluidas

- **Ventas**: escaneo de código de barras (compatible con cualquier lector
  USB o Bluetooth tipo "teclado"), carrito editable, búsqueda manual de
  productos, descuentos por porcentaje o monto fijo, cálculo automático de
  IVA, pago en efectivo/tarjeta/transferencia con cálculo de cambio, y
  generación de recibo en PDF.
- **Inventario**: alta, edición y baja de productos, control de stock,
  alertas visuales de stock bajo, entradas de mercancía, importación y
  exportación masiva en CSV.
- **Clientes**: alta, edición y consulta del historial de compras de cada
  cliente.
- **Caja**: apertura de turno con fondo inicial, cierre con conteo de
  efectivo real contra lo esperado por el sistema (corte de caja), e
  historial de cortes anteriores.
- **Reportes**: ventas por rango de fechas, ingresos, IVA cobrado,
  descuentos otorgados, ventas por forma de pago, productos más vendidos,
  detalle y cancelación de ventas, exportación a CSV.
- **Usuarios**: cuentas de cajero y administrador, cada venta queda
  registrada con el usuario que la realizó.
- **Configuración**: nombre, dirección, teléfono y RFC del negocio (se
  imprimen en el recibo), símbolo de moneda, tasa de IVA, y respaldo de la
  base de datos con un clic.
- **Tooltips**: al dejar el puntero sobre cualquier botón aparece una breve
  descripción de lo que hace.

## Requisitos

- Python 3.9 o superior (recomendado 3.10+).
- En Windows y macOS, `tkinter` ya viene incluido con Python.
- En Linux, si no tienes tkinter instala: `sudo apt install python3-tk`

## Instalación

1. Descarga o copia toda esta carpeta a tu computadora.
2. Abre una terminal dentro de la carpeta del proyecto.
3. Instala la única dependencia externa (para generar los recibos en PDF):

   ```
   pip install -r requirements.txt
   ```

## Cómo abrirlo en Windows (sin usar la terminal)

Dentro de la carpeta encontrarás dos archivos `.bat`. Solo dales doble clic:

- **`Iniciar_Programa.bat`** → ábrelo cualquier día para usar el sistema.
  La primera vez instala automáticamente lo necesario (tarda unos
  segundos); las siguientes veces abre directo.
- **`Crear_Ejecutable.bat`** → ejecútalo **una sola vez**. Genera un
  archivo `SistemaVentas.exe` dentro de una carpeta llamada `dist`. Copia
  ese `.exe` a tu Escritorio (o donde quieras) y desde ahí ábrelo con
  doble clic, como cualquier otro programa — ya no necesitas este `.bat`
  ni acordarte de Python para nada.

Ambas opciones requieren tener **Python** instalado una sola vez en la
computadora (gratis, desde https://www.python.org/downloads/ — al
instalarlo marca la casilla "Add python.exe to PATH"). Después de generar
el `.exe` con la segunda opción, esa computadora ya no depende de Python
para abrir el programa normalmente.

Importante: el archivo `pos_database.db` (donde se guarda toda tu
información) y la carpeta `recibos` se crean junto al `.exe` o junto a
`main.py`. Si mueves el `.exe` a otra carpeta o computadora, asegúrate de
copiar también `pos_database.db` si quieres conservar tu historial.

## Cómo ejecutarlo en Mac o Linux (desde terminal)

```
python main.py
```

La primera vez se crea automáticamente la base de datos
(`pos_database.db`) y un usuario administrador:

- **Usuario:** `admin`
- **Contraseña:** `admin123`

**Importante:** cambia esta contraseña en cuanto entres por primera vez,
desde el módulo de Usuarios (botón "Editar").

## Primeros pasos recomendados

1. Inicia sesión con el usuario administrador.
2. Ve a **Configuración** y captura el nombre, dirección, teléfono y RFC de
   tu negocio, además de la tasa de IVA correcta.
3. Ve a **Inventario** y registra tus productos (puedes escanear el código
   de barras directamente en el campo "Código de barras" del formulario, o
   importar varios productos a la vez con un archivo CSV).
4. Ve a **Usuarios** y crea una cuenta para cada cajero que vaya a usar el
   sistema.
5. Antes de empezar a vender en el día, ve a **Caja** y abre la caja
   capturando el efectivo con el que se inicia el turno.
6. Ve a **Ventas** y comienza a escanear productos. El cursor siempre debe
   estar en el campo de escaneo para que el lector de código de barras
   funcione (esto pasa automáticamente).
7. Al final del turno, ve a **Caja** y cierra la caja contando el efectivo
   real; el sistema te dirá si hay un sobrante o un faltante.

## Sobre el lector de código de barras

Casi todos los lectores de código de barras USB o Bluetooth funcionan como
un teclado: no necesitan ningún programa ni driver especial. Conecta el
lector, ponlo a "escanear", y al leer un código simplemente escribe los
números y presiona Enter automáticamente — el programa está hecho para
recibir eso directamente en la pantalla de Ventas.

## Respaldo de información

Todos los datos (productos, ventas, clientes, usuarios) se guardan en un
solo archivo: `pos_database.db`, en la misma carpeta del programa. Se
recomienda hacer respaldos periódicos desde **Configuración → Respaldar
base de datos**, y guardar la copia en un USB, disco externo o la nube.

## Recibos en PDF

Cada venta genera automáticamente un recibo en PDF dentro de la carpeta
`recibos/`, con el nombre `venta_<numero>.pdf`. Al cobrar, el sistema te
pregunta si quieres abrirlo para imprimirlo o enviarlo al cliente.

## Notas

- Si necesitas restablecer la contraseña de un usuario, hazlo como
  administrador desde el módulo de Usuarios.
- Si llegas a perder el acceso de administrador, puedes borrar el archivo
  `pos_database.db` para reiniciar el sistema desde cero (esto borra toda
  la información, así que solo hazlo si no tienes otra opción).

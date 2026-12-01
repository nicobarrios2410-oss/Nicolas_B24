# Biblioteca Personal con MongoDB

Aplicación de línea de comandos en Python para administrar una biblioteca personal. Esta versión reemplaza la base de datos relacional (SQLite / MariaDB) por **MongoDB**, una base de datos no relacional orientada a documentos, usando el cliente oficial **pymongo**.

Cada libro se guarda como un **documento JSON** dentro de la colección `libros`, en lugar de una fila en una tabla.

## Funcionalidades

1. Agregar libro (título, autor, género y estado de lectura)
2. Actualizar cualquier campo de un libro
3. Eliminar un libro
4. Ver el listado completo
5. Buscar por título, autor o género
6. Salir

## Estructura del proyecto

```
biblioteca_mongo/
├── main.py            # Menú principal
├── libros.py          # Operaciones (CRUD, búsqueda y validaciones)
├── db.py              # Conexión a MongoDB
├── requirements.txt   # Dependencias
└── README.md
```

## 1. Instalar MongoDB

Elige **una** de las dos opciones.

### Opción A: MongoDB local (Windows)

1. Descarga **MongoDB Community Server** desde <https://www.mongodb.com/try/download/community> (formato MSI).
2. Ejecuta el instalador y deja marcada la opción **"Install MongoDB as a Service"**, para que arranque automáticamente.
3. (Opcional) Deja marcado **MongoDB Compass**, una interfaz gráfica para ver tus documentos.
4. Verifica que el servicio esté activo: abre *Servicios* de Windows y busca **MongoDB Server**, o ejecuta en PowerShell:

   ```powershell
   Get-Service MongoDB
   ```

   Debe aparecer como `Running`. Si está detenido: `net start MongoDB` (PowerShell como administrador).

Con la instalación local no necesitas configurar nada más: la app usa por defecto `mongodb://localhost:27017`.

### Opción B: MongoDB Atlas (en la nube, gratis)

1. Crea una cuenta en <https://www.mongodb.com/atlas> y crea un clúster gratuito (**M0**).
2. En **Database Access**, crea un usuario con contraseña (por ejemplo `biblioteca_user`).
3. En **Network Access**, agrega tu IP actual (o `0.0.0.0/0` solo para pruebas).
4. En **Database → Connect → Drivers**, copia la cadena de conexión. Se ve así:

   ```
   mongodb+srv://biblioteca_user:<password>@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
   ```

   Reemplaza `<password>` por la contraseña real. Si tiene caracteres especiales (`@`, `:`, `/`), debes codificarlos en la URL (por ejemplo `@` → `%40`).

## 2. Configurar la cadena de conexión

La app lee la variable de entorno `MONGO_URI`. Si no existe, usa MongoDB local.

| Variable    | Descripción                          | Valor por defecto           |
|-------------|--------------------------------------|-----------------------------|
| `MONGO_URI` | Cadena de conexión                   | `mongodb://localhost:27017` |
| `MONGO_DB`  | Nombre de la base de datos           | `biblioteca`                |

**PowerShell (solo para la sesión actual):**

```powershell
$env:MONGO_URI = "mongodb+srv://biblioteca_user:TU_PASSWORD@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
```

**Linux / macOS:**

```bash
export MONGO_URI="mongodb+srv://biblioteca_user:TU_PASSWORD@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
```

> No escribas tu contraseña directamente en el código ni la subas a GitHub.

MongoDB crea la base de datos y la colección automáticamente al insertar el primer libro; no hace falta crear tablas ni esquemas.

## 3. Instalar dependencias y ejecutar

Desde la carpeta del proyecto (terminal de VS Code):

```powershell
python -m venv venv
venv\Scripts\activate          # En Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python main.py
```

## 4. Estructura del documento

Cada libro se almacena así:

```json
{
  "_id": "ObjectId('665f1c2e9b1e8a3d4c7a1b20')",
  "titulo": "Cien años de soledad",
  "autor": "Gabriel García Márquez",
  "genero": "Novela",
  "estado": "Leyendo",
  "fecha_registro": "2026-11-30T20:30:00"
}
```

| Campo            | Tipo     | Obligatorio | Notas                                           |
|------------------|----------|-------------|-------------------------------------------------|
| `_id`            | ObjectId | Automático  | Lo genera MongoDB                               |
| `titulo`         | texto    | Sí          | No puede estar vacío                            |
| `autor`          | texto    | Sí          | No puede estar vacío                            |
| `genero`         | texto    | Sí          | No puede estar vacío                            |
| `estado`         | texto    | Sí          | `Pendiente`, `Leyendo` o `Leído`                |
| `fecha_registro` | fecha    | Automático  | Se asigna al agregar el libro                   |

## 5. Ejemplos de entradas válidas

**Agregar un libro:**

```
Elige una opción: 1
Título: El principito
Autor: Antoine de Saint-Exupéry
Género: Fábula
Estado de lectura (Pendiente/Leyendo/Leído): leído
Libro agregado correctamente (id: 665f1c2e9b1e8a3d4c7a1b20).
```

El estado no distingue mayúsculas ni tildes (`leido`, `LEÍDO` y `Leído` son equivalentes).

**Buscar libros:**

```
Elige una opción: 5
Buscar por: 1) Título  2) Autor  3) Género
Opción: 2
Texto a buscar: garcía
  1. Cien años de soledad | Gabriel García Márquez | Novela | Leyendo
1 resultado(s).
```

La búsqueda es parcial y no distingue mayúsculas (usa el operador `$regex` con la opción `i`).

**Actualizar:** se muestra la lista numerada, eliges el número y para cada campo puedes escribir el valor nuevo o presionar Enter para conservar el actual.

**Eliminar:** eliges el número del libro y confirmas con `s`.

## 6. Manejo de errores

| Situación                  | Comportamiento                                                                                      |
|----------------------------|-----------------------------------------------------------------------------------------------------|
| Error de conexión          | Mensaje claro (servidor apagado, IP no permitida en Atlas, URI inválida) y la app termina sin traza |
| Documento mal estructurado | Al guardar se valida (campos faltantes, vacíos o estado inválido) y se muestran los errores. Si en la base hay documentos incompletos creados por otras herramientas, el listado los muestra con un aviso |
| Búsqueda sin resultados    | Mensaje: *No se encontraron libros con ...*                                                         |
| Fallo durante una operación| Se captura `PyMongoError` y se informa el problema sin cerrar el programa                           |

## 7. Relacional vs. no relacional (resumen)

| Concepto en SQL        | Equivalente en MongoDB       |
|------------------------|------------------------------|
| Base de datos          | Base de datos                |
| Tabla                  | Colección                    |
| Fila / registro        | Documento (JSON/BSON)        |
| Columna                | Campo                        |
| Clave primaria         | `_id`                        |
| `SELECT ... WHERE`     | `find(filtro)`               |
| `INSERT`               | `insert_one()`               |
| `UPDATE`               | `update_one()` con `$set`    |
| `DELETE`               | `delete_one()`               |

A diferencia de una tabla, la colección no impone un esquema fijo: dos documentos pueden tener campos distintos. Por eso la aplicación valida la estructura antes de guardar.

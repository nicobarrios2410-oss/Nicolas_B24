# Biblioteca personal con KeyDB

Aplicación de línea de comandos para gestionar una biblioteca personal usando
**KeyDB** (almacenamiento en memoria compatible con Redis) y `redis-py`.

## 1. Instalar y ejecutar KeyDB

### Opción A: Docker (recomendada)
```bash
docker compose up -d
docker exec -it keydb-biblioteca keydb-cli ping   # debe responder PONG
```

### Opción B: Ubuntu / Debian
```bash
echo "deb https://download.keydb.dev/open-source-dist $(lsb_release -sc) main" | sudo tee /etc/apt/sources.list.d/keydb.list
sudo wget -O /etc/apt/trusted.gpg.d/keydb.gpg https://download.keydb.dev/open-source-dist/keyring.gpg
sudo apt update && sudo apt install keydb
sudo systemctl start keydb-server
```

### Opción C: Windows
Usar WSL2 con Ubuntu y seguir la Opción A o B (o Docker Desktop).

> Como KeyDB es compatible con el protocolo Redis, `redis-py` funciona sin cambios.

## 2. Configurar el proyecto

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Edita `.env` si tu servidor usa otro host, puerto o contraseña:

```
KEYDB_HOST=localhost
KEYDB_PORT=6379
KEYDB_DB=0
KEYDB_PASSWORD=
```

## 3. Ejecutar

```bash
python biblioteca.py
```

## 4. Modelo de datos

| Clave             | Tipo   | Contenido                                  |
|-------------------|--------|--------------------------------------------|
| `libro:<id>`      | STRING | Libro serializado con `json.dumps()`       |
| `libros:contador` | STRING | Contador numérico para generar IDs (`INCR`)|

Ejemplo:
```
libro:1 -> {"id": 1, "titulo": "Cien años de soledad", "autor": "Gabriel García Márquez", "genero": "Novela", "estado": "Leído"}
```

## 5. Operaciones y comandos utilizados

| Operación     | Comando(s) KeyDB                | Detalle                                          |
|---------------|---------------------------------|--------------------------------------------------|
| Agregar       | `INCR` + `SET`                  | ID único y atómico                               |
| Actualizar    | `GET` + `SET ... XX`            | `XX` solo escribe si la clave existe             |
| Eliminar      | `DEL`                           | Devuelve cuántas claves se borraron              |
| Listar        | `SCAN MATCH libro:*` + `MGET`   | `SCAN` no bloquea el servidor (a diferencia de `KEYS`) |
| Buscar        | `SCAN` + `MGET` + filtro en Python | Búsqueda sin distinguir mayúsculas, por subcadena |

## 6. Manejo de errores

- Conexión fallida / timeout: mensaje claro y salida controlada.
- Contraseña incorrecta: `AuthenticationError`.
- Clave no encontrada: se informa "No existe un libro con ese ID".
- Pérdida de conexión durante el uso: el menú sigue activo.
- Valores JSON corruptos: se ignoran al listar.

## 7. Verificar datos desde la terminal

```bash
keydb-cli
> SCAN 0 MATCH libro:*
> GET libro:1
```

## 8. Persistencia

KeyDB guarda en memoria. Con el `docker-compose.yml` incluido se activa
`--appendonly yes`, por lo que los datos sobreviven a reinicios.

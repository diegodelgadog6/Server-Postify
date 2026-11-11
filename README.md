# Server-Postify

API REST de [Postify](https://github.com/diegodelgadog6/ui-postify), una red social de publicaciones con imágenes. Maneja usuarios, publicaciones, likes y comentarios, y guarda las imágenes en Cloudinary.

**Demo de la app:** https://postify.diegodelgadogontes.com/profile/e4f72569-8304-4167-882c-c06d6b34da91

## Tecnologías

Python · FastAPI (async) · SQLModel · PostgreSQL (`asyncpg`) · Cloudinary · Scalar para la documentación de la API

## Modelo de datos

| Tabla | Descripción |
| --- | --- |
| `users` | Usuarios con `username` y `email` únicos |
| `posts` | Publicaciones con descripción, ligadas a un usuario |
| `images` | Imágenes de cada publicación (URL y `public_id` de Cloudinary) |
| `likes` | Un like por usuario y publicación |
| `comments` | Comentarios de los usuarios en las publicaciones |

Las tablas se crean automáticamente al arrancar el servidor. Al borrar una publicación se borran también sus imágenes, likes y comentarios.

## Endpoints

**Usuarios**

| Método | Ruta | Descripción |
| --- | --- | --- |
| `GET` | `/users/` | Lista los usuarios |
| `POST` | `/users/` | Crea un usuario |
| `PATCH` | `/users/{user_id}` | Actualiza un usuario |
| `DELETE` | `/users/{user_id}` | Elimina un usuario |
| `GET` | `/users/{user_id}/posts` | Publicaciones de un usuario |

**Publicaciones**

| Método | Ruta | Descripción |
| --- | --- | --- |
| `GET` | `/posts/` | Lista las publicaciones con su número de likes y comentarios |
| `POST` | `/posts/` | Crea una publicación (`multipart/form-data` con `user_id`, `description` y `files`) |
| `GET` | `/posts/{post_id}` | Detalle con imágenes, likes y comentarios |
| `PATCH` | `/posts/{post_id}` | Actualiza una publicación |
| `DELETE` | `/posts/{post_id}` | Elimina una publicación |
| `POST` | `/posts/{post_id}/likes` | Da like |
| `POST` | `/posts/{post_id}/comments` | Comenta |

La documentación interactiva está en `/scalar` (Scalar) y `/docs` (Swagger).

## Puesta en marcha

Requiere Python 3 (se desarrolló con la versión 3.13), PostgreSQL y una cuenta de Cloudinary.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Completa el archivo `.env`:

```bash
DATABASE_URL=postgresql://usuario:contraseña@localhost/postify
CLOUDINARY_CLOUD_NAME=
CLOUDINARY_API_KEY=
CLOUDINARY_API_SECRET=
FRONTEND_URL=http://localhost:5173   # orígenes permitidos por CORS, separados por comas
```

Arranca el servidor:

```bash
uvicorn main:app --reload
```

La API queda en http://localhost:8000.

## Autor

**Diego Alejandro Delgado Gontes** · [GitHub](https://github.com/diegodelgadog6) · [Portafolio](https://diegodelgadogontes.com)

# Configuración de Neon PostgreSQL

## 1. Crear la base

1. Abre https://neon.com y crea una cuenta gratuita.
2. Selecciona **Create a project**.
3. Asigna un nombre al proyecto, por ejemplo `talentmatch`.
4. Mantén PostgreSQL como motor.
5. Crea o selecciona la base `neondb`.

## 2. Obtener la cadena

1. Abre el proyecto.
2. Selecciona **Connect**.
3. Copia la cadena PostgreSQL.
4. Usa preferentemente el host con `-pooler`.

La cadena tendrá este formato:

```text
postgresql+psycopg://USUARIO:PASSWORD@HOST-POOLER.neon.tech/neondb?sslmode=require
```

## 3. Configurar localmente

Crea o edita `backend/.env`:

```env
DATABASE_URL=postgresql+psycopg://USUARIO:PASSWORD@HOST-POOLER.neon.tech/neondb?sslmode=require
JWT_SECRET=cambia-esta-clave-por-una-larga
JWT_ALGORITHM=HS256
ACCESS_TOKEN_MINUTES=30
REFRESH_TOKEN_DAYS=7
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
ADMIN_EMAIL=admin@talentmatch.local
ADMIN_PASSWORD=CambiaEstaClaveAdministrativa
```

No publiques `.env` en GitHub.

## 4. Instalar el controlador

```powershell
cd C:\xampp\htdocs\TalentMatch 2.0\backend
python -m pip install -r requirements.txt
```

## 5. Crear las tablas

```powershell
python -m alembic -c alembic.ini upgrade head
```

## 6. Ejecutar el sistema

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Luego inicia el frontend:

```powershell
cd C:\xampp\htdocs\TalentMatch 2.0\frontend
npm.cmd run dev -- --host 127.0.0.1
```

## 7. Verificar

- API: http://127.0.0.1:8000/docs
- Salud: http://127.0.0.1:8000/api/health

La cuenta administrador se crea al iniciar la API si no existe.

## 8. Render

En Render configura:

- `DATABASE_URL`: la cadena pooled completa de Neon.
- `CORS_ORIGINS`: la URL pública del frontend desplegado en Render.
- `JWT_SECRET`: una clave aleatoria larga.
- `ADMIN_PASSWORD`: una contraseña nueva.

El Dockerfile ejecutará automáticamente las migraciones antes de iniciar FastAPI.

## Seguridad

- Nunca subas `.env`.
- Cambia `ADMIN_PASSWORD`.
- Cambia `JWT_SECRET`.
- Usa solo el host pooler de Neon para la aplicación.
- No uses SQLite al desplegar si necesitas datos persistentes.

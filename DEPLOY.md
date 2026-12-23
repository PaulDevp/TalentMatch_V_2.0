# Despliegue

GitHub se utiliza como repositorio de código. GitHub Pages no forma parte de esta configuración.

La preparación actual utiliza:

- Backend FastAPI en Render como Web Service Docker.
- Base de datos PostgreSQL persistente en Neon.
- Frontend React/Vite como Static Site o Web Service Docker en Render.
- SQLite temporal solo para pruebas locales o servicios sin datos persistentes.

No publiques contraseñas, claves JWT, cadenas de conexión ni archivos privados en el repositorio.

## 1. Subir el proyecto

Sube la carpeta a GitHub y usa `main` como rama principal.

## 2. Render

1. Crea una cuenta gratuita en Render.
2. Selecciona **New > Blueprint**.
3. Conecta el repositorio `PaulDevp/TalentMatch_V_2.0`.
4. Render leerá `render.yaml`.
5. Configura `DATABASE_URL` con la cadena pooled completa de Neon.
6. Configura `CORS_ORIGINS` con la URL pública del frontend.
7. Configura `VITE_API_URL` con la URL pública del backend, sin `/api`.

Ejemplo:

```text
VITE_API_URL=https://talentmatch-api.onrender.com
CORS_ORIGINS=https://talentmatch-web.onrender.com
```

## 3. Frontend

Opción recomendada: Static Site.

- Root Directory: `frontend`
- Build Command: `npm ci && npm run build`
- Publish Directory: `dist`
- Variable: `VITE_API_URL`

El valor debe ser la URL pública del backend sin `/api`, por ejemplo:

```text
VITE_API_URL=https://talentmatch-api.onrender.com
```

## 4. Credenciales

En Vercel, configura las variables privadas del backend:

- `JWT_SECRET`
- `ADMIN_PASSWORD`

El correo administrador se configura como `ADMIN_EMAIL` (por defecto, `admin@talentmatch.local`). `ADMIN_PASSWORD` crea la cuenta inicial; no restablece la contraseña si la cuenta ya existe.

Para restablecer la contraseña de una cuenta administradora existente sin publicarla en el chat ni en Git:

1. Asegúrate de que `backend/.env` tenga el `DATABASE_URL` de Neon y el `ADMIN_EMAIL` correcto.
2. Desde PowerShell ejecuta:

   ```powershell
   cd backend
   python -m app.reset_admin_password
   ```

3. Escribe y confirma la nueva contraseña cuando se solicite. El comando actualiza la cuenta ADMIN existente y revoca sus tokens de actualización; los tokens de acceso ya emitidos pueden seguir vigentes hasta 30 minutos. No requiere desplegar otra versión.

El comando rechaza SQLite para evitar cambiar por error una base local en vez de Neon. No compartas ni guardes la nueva contraseña en el repositorio.

## 5. Construcción local

Frontend:

```powershell
cd frontend
npm ci
npm run build
```

Backend:

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

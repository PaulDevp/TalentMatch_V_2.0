# Despliegue gratuito

## opción sin tarjeta recomendada

Para evitar la solicitud de tarjeta:

- Frontend: GitHub Pages.
- Backend: Hugging Face Spaces con Docker.
- Base inicial: SQLite. Los datos pueden no persistir al reiniciar el Space.

No publiques contraseñas, claves JWT ni archivos privados en el repositorio.

## opción recomendada

Esta preparación usa Render:

- Backend FastAPI como Web Service Docker.
- Frontend React/Vite como Static Site.
- SQLite temporal para la prueba inicial.

SQLite puede perder datos al reiniciar o reemplazar el servicio gratuito. Para uso real se requiere MySQL/PostgreSQL persistente.

## 1. Subir el proyecto

Sube la carpeta a GitHub.

## opción sin tarjeta: GitHub Pages + Hugging Face

Esta ruta evita Render y no requiere ingresar una tarjeta para empezar:

### Backend gratuito

1. Crea una cuenta en https://huggingface.co.
2. Crea un nuevo **Space**.
3. Selecciona **Docker**.
4. En el repositorio del Space, copia el contenido de `backend/app` y `backend/requirements.txt`.
5. Usa `Dockerfile.huggingface` como `Dockerfile`.
6. Configura las variables del Space:
   - `JWT_SECRET`: una cadena larga y aleatoria.
   - `CORS_ORIGINS`: la URL de GitHub Pages.
   - `ADMIN_EMAIL`: `admin@talentmatch.local`.
   - `ADMIN_PASSWORD`: una contraseña nueva.
7. Guarda y espera el estado **Running**.

La URL tendrá el formato:

```text
https://TU-USUARIO-TU-NOMBRE.hf.space
```

### Frontend gratuito

1. Abre el repositorio en GitHub.
2. Ve a **Settings > Pages**.
3. En **Build and deployment**, selecciona **GitHub Actions**.
4. Añade el secreto `VITE_API_URL` en **Settings > Secrets and variables > Actions**.
5. El valor será la URL del Space, sin `/api`.
6. Haz push a `main`; el workflow `.github/workflows/deploy-pages.yml` desplegará el sitio.

URL esperada:

```text
https://PaulDev.github.io/TalentMatch_V_2.0/
```

Hugging Face puede solicitar verificación de cuenta o teléfono, pero no es necesario ingresar una tarjeta para comenzar con su nivel gratuito. SQLite es temporal en estas plataformas gratuitas.

## 2. Render

1. Crea una cuenta gratuita en Render.
2. Selecciona **New > Blueprint**.
3. Conecta el repositorio.
4. Render leerá `render.yaml`.
5. Configura `CORS_ORIGINS` con la URL pública del frontend.
6. Configura `VITE_API_URL` con la URL pública del backend, sin `/api`.

Ejemplo:

```text
VITE_API_URL=https://talentmatch-api.onrender.com
CORS_ORIGINS=https://talentmatch-web.onrender.com
```

## 3. Credenciales

Render puede generar:

- `JWT_SECRET`
- `ADMIN_PASSWORD`

El correo administrador se configura como `admin@talentmatch.local`.

## 4. Construcción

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

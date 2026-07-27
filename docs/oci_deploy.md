# Despliegue en Oracle Cloud Infrastructure (OCI)

Esta guía explica paso a paso cómo subir y ejecutar el Agente de Documentos
Internos de Bimbambuy en una instancia de **OCI Compute** usando el nivel
gratuito ("Always Free"). No necesitas conocimientos previos de OCI.

> Alternativa: si tu equipo prefiere **OCI Container Instances** en vez de
> una VM completa, el mismo `Dockerfile` funciona ahí también (paso 6-B).

---

## 0. Requisitos previos

- Una cuenta de Oracle Cloud (https://www.oracle.com/cloud/free/).
- El repositorio ya subido a GitHub (ver sección "Publicar en GitHub" del
  README principal).
- Una llave SSH en tu computador. Si no tienes una:
  ```bash
  ssh-keygen -t rsa -b 4096 -f ~/.ssh/bimbambuy_oci
  ```

---

## 1. Crear la instancia de cómputo (VM)

1. Entra a la **Consola de OCI** → menú ☰ → **Compute** → **Instances**.
2. Clic en **Create Instance**.
3. Nombre: `bimbambuy-agent-vm`.
4. **Image and shape**:
   - Imagen: `Canonical Ubuntu 22.04`.
   - Forma (shape): `VM.Standard.E2.1.Micro` (Always Free) o una `Ampere A1`
     (Always Free, 4 OCPU / 24 GB RAM) si necesitas más memoria para Gemma.
5. **Networking**: deja la VCN por defecto, o crea una nueva con
   "Assign a public IPv4 address" **habilitado**.
6. **Add SSH keys**: sube el contenido de `~/.ssh/bimbambuy_oci.pub`.
7. Clic en **Create**. Espera a que el estado pase a **Running** y anota la
   **IP pública**.

---

## 2. Abrir el puerto 8501 en el Security List / NSG

Por defecto OCI solo permite el puerto 22 (SSH). Debemos abrir el 8501
(Streamlit):

1. Ve a la instancia creada → pestaña **Subnet** → clic en la subred.
2. Entra al **Security List** asociado (o al **Network Security Group**).
3. **Add Ingress Rule**:
   - Source CIDR: `0.0.0.0/0` (o la IP de tu oficina, más seguro).
   - IP Protocol: TCP.
   - Destination Port Range: `8501`.
4. Guarda.

---

## 3. Conectarte por SSH

```bash
ssh -i ~/.ssh/bimbambuy_oci ubuntu@<IP_PUBLICA_DE_LA_INSTANCIA>
```

También abre el firewall interno del sistema operativo Ubuntu, por si acaso:

```bash
sudo ufw allow 8501/tcp
sudo ufw allow 11434/tcp
```

---

## 4. Instalar Docker y Docker Compose en la instancia

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
sudo usermod -aG docker $USER
# cierra sesión SSH y vuelve a entrar para que el grupo "docker" surta efecto
```

---

## 5. Clonar el repositorio desde GitHub

```bash
git clone https://github.com/<tu-usuario>/bimbambuy-agent.git
cd bimbambuy-agent
```

---

## 6-A. Desplegar con Docker Compose (recomendado)

```bash
docker compose up -d --build
```

Esto levanta dos contenedores:
- `bimbambuy-ollama`: sirve el modelo Gemma.
- `bimbambuy-app`: la aplicación Streamlit del agente.

Descarga el modelo Gemma dentro del contenedor de Ollama (solo la primera vez):

```bash
docker exec -it bimbambuy-ollama ollama pull gemma2:2b
```

Verifica que todo esté corriendo:

```bash
docker compose ps
docker compose logs -f app
```

Abre en el navegador:

```
http://<IP_PUBLICA_DE_LA_INSTANCIA>:8501
```

---

## 6-B. Alternativa: OCI Container Instances (sin administrar una VM)

1. Sube tu imagen a **OCI Container Registry (OCIR)**:
   ```bash
   docker build -t <region>.ocir.io/<tu-tenancy>/bimbambuy-agent:latest .
   docker push <region>.ocir.io/<tu-tenancy>/bimbambuy-agent:latest
   ```
2. En la consola de OCI: **Developer Services → Container Instances → Create**.
3. Selecciona la imagen que acabas de subir desde OCIR.
4. Define el puerto `8501` como puerto expuesto.
5. Crea la instancia y espera el estado `Active`.
6. Usa la IP pública asignada para acceder a la app.

> Nota: en este modo necesitas correr Ollama en un contenedor aparte (o usar
> un servicio de inferencia externo) porque cada Container Instance corre
> una sola imagen.

---

## 7. Evidencia del despliegue

Después de confirmar que la aplicación carga en `http://<IP>:8501`, toma una
captura de pantalla y guárdala en `docs/screenshot_oci_deploy.png`. Súbela al
repositorio y enlázala desde el README principal, por ejemplo:

```markdown
![Agente corriendo en OCI](docs/screenshot_oci_deploy.png)
```

Si prefieres, también puedes dejar el enlace público de la IP (mientras la
instancia siga activa) directamente en el README.

---

## 8. Apagar la instancia (para no gastar cuota / cuidar costos)

```bash
docker compose down
```

Y desde la consola de OCI puedes detener (`Stop`) la instancia cuando no la
estés usando, sin perder la configuración.

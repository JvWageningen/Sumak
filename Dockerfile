FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY server.py accounts.py rice.py imports.py photos.py discover.py market.py kitchen.py seeds.json ./
COPY static static
RUN chmod 644 server.py accounts.py rice.py imports.py photos.py discover.py market.py kitchen.py seeds.json static/* static/examples/* && chmod 755 static static/examples
USER 10001
ENV DATA=/data PYTHONDONTWRITEBYTECODE=1
CMD ["gunicorn","--no-control-socket","--bind","127.0.0.1:18791","--threads","6","--timeout","1260","server:app"]

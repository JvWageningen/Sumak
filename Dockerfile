FROM python:3.12.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY server.py accounts.py rice.py imports.py photos.py discover.py market.py kitchen.py nutrition.py dietary.py pantry.py seeds.json ./
COPY static static
RUN chmod 644 server.py accounts.py rice.py imports.py photos.py discover.py market.py kitchen.py nutrition.py dietary.py pantry.py seeds.json static/* static/examples/* && chmod 755 static static/examples
USER 10001
ENV DATA=/data PYTHONDONTWRITEBYTECODE=1
EXPOSE 18791
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,urllib.error; exec('try:\n urllib.request.urlopen(\"http://127.0.0.1:18791/\",timeout=4)\nexcept urllib.error.HTTPError:\n pass')"
CMD ["gunicorn","--no-control-socket","--bind","127.0.0.1:18791","--threads","6","--timeout","1260","server:app"]

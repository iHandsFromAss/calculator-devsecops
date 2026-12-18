FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py .
ARG VERSION=dev
ENV APP_VERSION=$VERSION BIND_HOST=0.0.0.0 PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s CMD python -c "import http.client as h; c=h.HTTPConnection('127.0.0.1',8080,timeout=2); c.request('GET','/health'); exit(c.getresponse().status!=200)"
CMD ["python", "app.py"]

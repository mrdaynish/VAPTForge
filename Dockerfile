FROM python:3.12-slim
LABEL org.opencontainers.image.authors="Mohammad Danish" org.opencontainers.image.licenses="MIT"
WORKDIR /app
COPY LICENSE frontend/THIRD-PARTY.txt ./
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m forge && mkdir private && chown forge private
COPY vaptforge/ vaptforge/
ENV FORGE_CONTAINER=1 PYTHONDONTWRITEBYTECODE=1
USER forge
EXPOSE 8765
CMD ["python","-m","vaptforge","serve"]

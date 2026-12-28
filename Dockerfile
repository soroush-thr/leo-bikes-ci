# The service with its model inside. model/ comes from `python steps.py train`; on GitHub from the job "gate".
ARG REGISTRY=docker.io/library
FROM ${REGISTRY}/python:3.12-slim
ARG PIP_INDEX_URL=https://pypi.org/simple
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd --create-home leo
WORKDIR /app
COPY requirements/service.txt requirements/
RUN pip install --no-cache-dir --timeout 300 --retries 10 -r requirements/service.txt
COPY bike_model.py smoke.py ./
COPY service/ service/
COPY model/ model/
USER leo
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=40s --start-period=60s --start-interval=1s CMD ["python", "smoke.py"]
CMD ["uvicorn", "service.api:app", "--host", "0.0.0.0", "--port", "8000"]
# last, because it is different every time: everything above can come from the cache
ARG COMMIT=unknown
ENV COMMIT=${COMMIT}

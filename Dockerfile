FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential make \
    && rm -rf /var/lib/apt/lists/*

COPY core_c ./core_c
RUN make -C core_c

COPY api_python ./api_python
RUN pip install --no-cache-dir -r api_python/requirements.txt

EXPOSE 8000

CMD ["uvicorn", "api_python.main:app", "--host", "0.0.0.0", "--port", "8000"]


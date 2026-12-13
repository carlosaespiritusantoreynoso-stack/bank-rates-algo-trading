# Containerised version of the system.
#   docker build -t bank-rates .
#   docker run --rm -v $(pwd)/data_local:/data -e BANKS_DATA_DIR=/data bank-rates \
#          python run_pipeline.py --mode download --step all
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV BANKS_DATA_DIR=/data
CMD ["python", "run_pipeline.py", "--mode", "download", "--step", "all"]

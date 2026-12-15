FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV HF_HOME=/home/user/.cache/huggingface
ENV OMP_NUM_THREADS=2
ENV MKL_NUM_THREADS=2

COPY server/requirements.txt requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

RUN useradd -m -u 1000 user

COPY --chown=user:user server/ server/

USER user

ENV HOME=/home/user

EXPOSE 7860

CMD ["uvicorn", "server.main:app", "--host", "0.0.0.0", "--port", "7860", "--workers", "1"]

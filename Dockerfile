# For more information, please refer to https://aka.ms/vscode-docker-python
FROM tiangolo/uvicorn-gunicorn:python3.10-slim

ADD requirements.txt .
RUN pip install -r requirements.txt
# ADD ./gunicorn_conf.py .

COPY ./app ./app/

# WORKDIR /app/

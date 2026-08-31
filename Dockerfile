FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml README.md ./
COPY src ./src
COPY knowledge ./knowledge
COPY .well-known ./.well-known

RUN pip install --no-cache-dir -e .

ENV PRAVEEN_AGENT_HOST=0.0.0.0
ENV PRAVEEN_AGENT_PORT=8080
EXPOSE 8080

CMD ["uvicorn", "praveen_agent.server:app", "--host", "0.0.0.0", "--port", "8080"]

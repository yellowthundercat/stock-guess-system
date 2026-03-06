# stock-guess-system — run on any machine with Docker
FROM python:3.10-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project (attribute_finder, config, utils, simple)
COPY attribute_finder/ attribute_finder/
COPY config/ config/
COPY utils/ utils/
COPY simple/ simple/

# Default: run fetch (same as make fetch). Override with docker run ... python simple/generate_report_vn.py for report.
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

CMD ["python", "simple/main.py"]

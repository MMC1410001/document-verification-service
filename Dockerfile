# Use an official Python image
FROM python:3.10


# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    poppler-utils \
    tesseract-ocr \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the app
COPY . .

# Expose Streamlit (8501) and FastAPI (8000) ports
EXPOSE 8011
EXPOSE 8509

# Run both servers using a shell script
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port 8011 & streamlit run frontend/app.py --server.port 8509 --server.address 0.0.0.0"]

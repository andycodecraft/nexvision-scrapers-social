FROM selenium/standalone-chrome:117.0

USER root

WORKDIR /work

ENV PYTHONUNBUFFERED=1

# Install required packages
RUN apt-get update && apt-get install -y \
    python3-pip \
    python3-dev \
    python3-lxml \
    libxml2-dev \
    libxslt1-dev \
    libmariadb-dev \
    libffi-dev \
    gcc \
    build-essential \
    curl \
    vim \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip and install Python dependencies
COPY ./requirements.txt /work/requirements.txt
RUN python3 -m pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy entrypoint script
COPY ./entrypoint.sh /work/
RUN chmod +x /work/entrypoint.sh

# Set entrypoint or command
# ENTRYPOINT ["/work/entrypoint.sh"]
CMD ["/work/entrypoint.sh"]

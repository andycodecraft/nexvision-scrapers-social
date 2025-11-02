FROM selenium/standalone-chrome:latest

WORKDIR /work
ENV PYTHONUNBUFFERED 1

USER root

# install python3 with pip
RUN apt-get update -y && sudo apt-get upgrade -y && \
  apt-get install -y wget build-essential checkinstall libreadline-gplv2-dev libncursesw5-dev libssl-dev libsqlite3-dev tk-dev libgdbm-dev libc6-dev libbz2-dev libffi-dev zlib1g-dev && \
  cd /usr/src && \
  sudo wget https://www.python.org/ftp/python/3.8.10/Python-3.8.10.tgz && \
  sudo tar xzf Python-3.8.10.tgz && \
  cd Python-3.8.10 && \
  sudo ./configure --enable-optimizations && \
  sudo make altinstall
RUN apt-get install -y python3-pip

# os setup
RUN apt-get update && apt-get -y install \
  python3-dev \
  python3-lxml \
  libxml2-dev \
  libxslt1-dev \
  libmysqlclient-dev \
  vim \
  && rm -rf /var/lib/apt/lists/*

# App setup
ADD ./requirements.txt /work/requirements.txt
RUN python3 -m pip install --upgrade pip
RUN pip install -r requirements.txt

COPY ./entrypoint.sh /work/
# ENTRYPOINT ["/work/entrypoint.sh"]
CMD ["/work/entrypoint.sh"]

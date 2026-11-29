FROM python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
RUN apt-get update && apt-get install -y --no-install-recommends less=668-1 && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir --no-deps \
    pytest==9.0.2 iniconfig==2.3.0 packaging==26.0 pluggy==1.6.0 \
    pygments==2.20.0 flit_core==3.11.0
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
COPY repo/ /app/
COPY base-manifest.json /opt/base-manifest.json
COPY verify_base.py /opt/verify_base.py
RUN python /opt/verify_base.py && python -m pip install --no-deps --no-build-isolation -e /app
LABEL org.opencontainers.image.source="https://github.com/pallets/click" org.opencontainers.image.revision="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1" org.opencontainers.image.licenses="BSD-3-Clause"

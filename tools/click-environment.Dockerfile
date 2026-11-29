FROM python@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b
RUN apt-get update && apt-get install -y --no-install-recommends less=668-1 && rm -rf /var/lib/apt/lists/*
RUN python -m pip install --no-cache-dir --no-deps \
    pytest==9.0.2 iniconfig==2.3.0 packaging==26.0 pluggy==1.6.0 \
    pygments==2.20.0 flit_core==3.11.0
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PIP_DISABLE_PIP_VERSION_CHECK=1

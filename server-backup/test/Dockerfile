FROM postgres:16
# systemd for systemd-analyze, which reads the timer and the services.
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends systemd python3 curl age >/dev/null && rm -rf /var/lib/apt/lists/*

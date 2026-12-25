FROM postgres:16
# systemd for systemd-analyze, which reads the timer.
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends systemd >/dev/null && rm -rf /var/lib/apt/lists/*

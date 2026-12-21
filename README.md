# tpulse-py

[![PyPI version](https://img.shields.io/pypi/v/tpulse)](https://pypi.org/project/tpulse/)
[![Build status](https://github.com/meanother/tpulse-py/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/meanother/tpulse-py/actions/workflows/build.yml)
[![Code coverage](https://img.shields.io/codecov/c/github/meanother/tpulse-py/main)](https://app.codecov.io/gh/meanother/tpulse-py)
[![Code quality](https://qlty.sh/gh/meanother/projects/tpulse-py/maintainability)](https://qlty.sh/gh/meanother/projects/tpulse-py)

[Русский](https://github.com/meanother/tpulse-py/blob/main/README.ru.md)

Synchronous Python client for Pulse, T-Bank’s social network for investors.
Tested on Python 3.7–3.14.

## PyPI downloads

[![Last 7 days](https://static.pepy.tech/personalized-badge/tpulse?period=week&units=none&left_text=7%20days)][pepy]
[![Last 30 days](https://static.pepy.tech/personalized-badge/tpulse?period=month&units=none&left_text=30%20days)][pepy]
[![All time](https://static.pepy.tech/personalized-badge/tpulse?period=total&units=none&left_text=All%20time)][pepy]

[Downloads by day and version on Pepy.tech][pepy]

[pepy]: https://pepy.tech/projects/tpulse

## Installation

| Source | Command |
| --- | --- |
| GitHub, latest code in a uv project | `uv add git+https://github.com/meanother/tpulse-py.git` |
| PyPI, uv project | `uv add tpulse` |
| PyPI, virtual environment | `uv pip install tpulse` |
| PyPI, pip | `python -m pip install tpulse` |

## Ubuntu Server

If TLS verification fails, install the [Russian Trusted Root CA](https://www.gosuslugi.ru/crt)
system-wide and point HTTPX to Ubuntu’s CA bundle.

```sh
sudo apt-get update && sudo apt-get install -y ca-certificates curl
curl -fsS https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt -o ru-root.crt &&
echo '936a43fea6e8e525bcc0f81acd9c3d21b4fc4b9b68acea7906d698005afc6504  ru-root.crt' | sha256sum -c - &&
sudo install -m 0644 ru-root.crt /usr/local/share/ca-certificates/ &&
sudo update-ca-certificates
export SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt
```

For systemd, add `Environment=SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt`
under `[Service]`, run `sudo systemctl daemon-reload` and restart the service.

## Usage

```python
from tpulse import TinkoffPulse

with TinkoffPulse() as pulse:
    user = pulse.get_user_info("tomcapital")
    if user:
        posts = pulse.get_posts_by_user_id(user["id"], limit=10)

    page = pulse.get_posts_by_ticker("SBER")
    if page and page["hasNext"]:
        next_page = pulse.get_posts_by_ticker("SBER", cursor=page["nextCursor"])
```

Both feeds default to 30 posts. Omit `cursor` for the latest posts.
Methods return the payload dict or `None` on an API error. HTTP and network
errors raise `httpx.HTTPError`. The default timeout is 3 seconds.

## Tests

```sh
uv run --python 3.14 --group test pytest                # offline
uv run --python 3.14 --group test pytest tests/live.py  # public API
```

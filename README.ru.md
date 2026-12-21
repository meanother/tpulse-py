# tpulse-py

[![Версия на PyPI](https://img.shields.io/pypi/v/tpulse)](https://pypi.org/project/tpulse/)
[![Статус сборки](https://github.com/meanother/tpulse-py/actions/workflows/build.yml/badge.svg?branch=main)](https://github.com/meanother/tpulse-py/actions/workflows/build.yml)
[![Покрытие кода](https://img.shields.io/codecov/c/github/meanother/tpulse-py/main)](https://app.codecov.io/gh/meanother/tpulse-py)
[![Качество кода](https://qlty.sh/gh/meanother/projects/tpulse-py/maintainability)](https://qlty.sh/gh/meanother/projects/tpulse-py)

[English](https://github.com/meanother/tpulse-py/blob/main/README.md)

Синхронный Python-клиент для «Пульса», социальной сети Т-Банка для инвесторов.
Проверен на Python 3.7–3.14.

## Скачивания с PyPI

[![За 7 дней](https://static.pepy.tech/personalized-badge/tpulse?period=week&units=none&left_text=7%20%D0%B4%D0%BD%D0%B5%D0%B9)][pepy]
[![За 30 дней](https://static.pepy.tech/personalized-badge/tpulse?period=month&units=none&left_text=30%20%D0%B4%D0%BD%D0%B5%D0%B9)][pepy]
[![За всё время](https://static.pepy.tech/personalized-badge/tpulse?period=total&units=none&left_text=%D0%92%D1%81%D0%B5%D0%B3%D0%BE)][pepy]

[Статистика по дням и версиям на Pepy.tech][pepy]

[pepy]: https://pepy.tech/projects/tpulse

## Установка

| Источник | Команда |
| --- | --- |
| GitHub, актуальный код в проекте uv | `uv add git+https://github.com/meanother/tpulse-py.git` |
| PyPI, проект uv | `uv add tpulse` |
| PyPI, виртуальное окружение | `uv pip install tpulse` |
| PyPI, pip | `python -m pip install tpulse` |

## Ubuntu Server

Если проверка TLS завершается ошибкой, установите [корневой сертификат Минцифры](https://www.gosuslugi.ru/crt)
в системное хранилище и укажите HTTPX путь к сертификатам Ubuntu.

```sh
sudo apt-get update && sudo apt-get install -y ca-certificates curl
curl -fsS https://gu-st.ru/content/lending/russian_trusted_root_ca_pem.crt -o ru-root.crt &&
echo '936a43fea6e8e525bcc0f81acd9c3d21b4fc4b9b68acea7906d698005afc6504  ru-root.crt' | sha256sum -c - &&
sudo install -m 0644 ru-root.crt /usr/local/share/ca-certificates/ &&
sudo update-ca-certificates
export SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt
```

Для службы systemd добавьте `Environment=SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt`
в секцию `[Service]`, выполните `sudo systemctl daemon-reload` и перезапустите службу.

## Использование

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

По умолчанию обе ленты возвращают до 30 публикаций. Для получения последних
публикаций пропустите `cursor`. Методы возвращают словарь `payload` или `None`
при ошибке API. При сетевых и HTTP-ошибках возникает исключение `httpx.HTTPError`.
Тайм-аут по умолчанию — 3 секунды.

## Тесты

```sh
uv run --python 3.14 --group test pytest                # без запросов к API
uv run --python 3.14 --group test pytest tests/live.py  # публичный API
```

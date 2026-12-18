# API-калькулятор

[![Calculator](https://github.com/iHandsFromAss/calculator-devsecops/actions/workflows/ci.yml/badge.svg)](https://github.com/iHandsFromAss/calculator-devsecops/actions/workflows/ci.yml)

Сервис на Python 3.14 и Waitress. Выполняет одну операцию над двумя числами за запрос. Состояние между запросами не хранит.

## Запуск в Docker

Из корня репозитория выполните команды в двух терминалах. В первом запустите сервер.

```sh
docker build --pull --build-arg VERSION=local -t calculator:local .
docker run --rm --name calc --read-only --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:8080:8080 calculator:local
```

Во втором проверьте версию и выполните расчёт (Bash или PowerShell 7).

```sh
curl -s http://127.0.0.1:8080/health
curl -s -H "Content-Type: application/json" -d '{"operation":"add","a":0.1,"b":0.2}' http://127.0.0.1:8080/calculate
```

Ожидаемые ответы

```json
{"status": "ok", "version": "local"}
```
```json
{"result": "0.3"}
```

Для остановки выполните `docker stop calc`.

## Формат POST /calculate

Передайте ровно три поля. В `operation` укажите имя операции, в `a` и `b` — числа JSON без кавычек.

| operation | Выражение | Результат при a = 7 и b = 2 |
|---|---|---|
| add | a + b | "9" |
| subtract | a − b | "5" |
| multiply | a × b | "14" |
| divide | a / b | "3.5" |

Вход ограничен 4096 байтами. Для каждого числа допускается до 28 цифр коэффициента Decimal, порядок от −100 до 100 включительно. Деление округляется до 28 значащих цифр. Ответ содержит строку, чтобы клиент мог сохранить десятичную точность.

| HTTP | Причина |
|---|---|
| 400 | Неверный JSON, повтор ключа, недопустимое поле, число или операция |
| 404 / 405 | Неизвестный путь / неверный метод |
| 413 / 415 | Превышение размера / тип данных отличается от application/json |
| 422 | Деление на ноль, ответ `{"error":"division_by_zero"}` |

Ошибки на уровне HTTP-сервера, включая превышение размера тела, могут возвращаться обычным текстом.

## Проверки

В виртуальном окружении Python 3.14 выполните

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
bandit app.py
pip-audit -r requirements.txt --strict
```

Для проверки запущенного контейнера выполните `python tests/smoke.py local`. Скрипт сверяет версию и результаты 500 запросов в восьми потоках. При запуске без Docker используйте `python app.py` и версию `dev`.

## Выпуск версии

При каждом push [GitHub Actions](.github/workflows/ci.yml) формирует тег `1.0.<номер запуска>-<первые 8 символов SHA>`. Тесты и два сканера проверяют текущий коммит. При ошибке сборка блокируется. Отчёты сохраняются в артефакте `security-<версия>`.

После успешных проверок runner собирает образ со свежей основой `python:3.14-slim`, запускает контейнер и сверяет версию через GET /health. Контейнер работает до завершения задания. Чтобы запустить готовый образ у себя, скачайте артефакт `calculator-<версия>` из нужного запуска Actions, распакуйте ZIP и выполните `docker load -i calculator.tar.gz`. В команде запуска выше замените `calculator:local` на тег из вывода docker load.

[Результаты испытаний и анализ безопасности](reports/analysis.md)

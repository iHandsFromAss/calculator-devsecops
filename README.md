# Калькулятор с HTTP API

[![Calculator](https://github.com/iHandsFromAss/calculator-devsecops/actions/workflows/ci.yml/badge.svg)](https://github.com/iHandsFromAss/calculator-devsecops/actions/workflows/ci.yml)

Калькулятор принимает два числа и название операции. Например, на запрос `{"operation":"divide","a":7,"b":2}` он ответит `{"result":"3.5"}`. История вычислений не хранится.

## Как запустить

Из папки с Dockerfile соберите образ и запустите контейнер.

```sh
docker build --pull --build-arg VERSION=local -t calculator:local .
docker run --rm --name calc --read-only --cap-drop ALL --security-opt no-new-privileges -p 127.0.0.1:8080:8080 calculator:local
```

Оставьте терминал открытым. В соседнем окне Bash или PowerShell 7.3+ проверьте, какая версия запустилась, и сложите 0,1 и 0,2.

```sh
curl -s http://127.0.0.1:8080/health
curl -s -H "Content-Type: application/json" -d '{"operation":"add","a":0.1,"b":0.2}' http://127.0.0.1:8080/calculate
```

Первый запрос вернёт `{"status":"ok","version":"local"}`, второй — `{"result":"0.3"}`. Остановить контейнер можно командой `docker stop calc`.

## Что принимает POST /calculate

В теле запроса нужны ровно три поля. В `a` и `b` передаются числа без кавычек, в `operation` — одно из четырёх имён.

| operation | Выражение | Ответ при a = 7 и b = 2 |
|---|---|---|
| add | a + b | "9" |
| subtract | a − b | "5" |
| multiply | a × b | "14" |
| divide | a / b | "3.5" |

Калькулятор читает числа как Decimal и возвращает результат строкой. Так клиент сам выбирает, с какой точностью его обрабатывать. При делении остаётся до 28 значащих цифр.

Тело запроса ограничено 4096 байтами. Для каждого числа допускается до 28 цифр в коэффициенте Decimal и десятичный порядок от −100 до 100. Например, 1e100 допустимо, а 1e101 вызовет ошибку.

| Код | Что проверить |
|---|---|
| 400 | Правильно ли записан JSON, нет ли повторных ключей, лишних полей или недопустимых значений |
| 404 | Адрес запроса |
| 405 | Метод. Для /health нужен GET, для /calculate — POST |
| 413 | Размер тела |
| 415 | Заголовок Content-Type должен содержать application/json |
| 422 | При делении на ноль ответ будет `{"error":"division_by_zero"}` |

Если запрос отклонил сам HTTP-сервер, ошибка может прийти обычным текстом.

## Как проверить изменения

В виртуальном окружении Python 3.14 выполните

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
bandit app.py
pip-audit -r requirements.txt --strict
```

Для проверки по сети запустите `python tests/smoke.py local`, пока работает контейнер из примера. Скрипт проверит версию и выполнит 500 умножений в восьми клиентских потоках. Без Docker сервер запускается командой `python app.py`. Тогда в соседнем терминале укажите `python tests/smoke.py dev`.

## Где взять готовый образ

Каждый push запускает [сборку на GitHub](.github/workflows/ci.yml). Например, в теге `1.0.3-8c32e548` число 3 означает третий запуск, а 8c32e548 — начало идентификатора коммита.

Если тесты или сканеры вернут ошибку, сборка образа не начнётся. Отчёты можно найти в разделе Artifacts нужного запуска под именем `security-<версия>`.

После проверок GitHub Actions собирает образ, запускает контейнер и проверяет его по HTTP. Когда задание заканчивается, контейнер останавливается. Чтобы повторить запуск у себя, скачайте `calculator-<версия>` из Artifacts, распакуйте ZIP и выполните `docker load -i calculator.tar.gz`. Подставьте тег из вывода команды вместо `calculator:local` в команду docker run.

[Разбор результатов и ошибок первых двух запусков](reports/analysis.md)

Для ручного запуска откройте [Calculator](https://github.com/iHandsFromAss/calculator-devsecops/actions/workflows/ci.yml), нажмите Run workflow, выберите main и подтвердите запуск. Для этого нужны права записи в репозиторий. Новый коммит создавать не требуется.
